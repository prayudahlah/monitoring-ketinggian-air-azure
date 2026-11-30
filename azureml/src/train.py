"""Azure ML training job for the hydrology gold dataset.

Reads the gold features Delta table, resolves the evaluation protocol,
trains one LightGBM model per station and horizon, and only promotes a slot
to champion when it passes technical validation and beats the current
champion on the same evaluation fingerprint. Persistence stays a reported
baseline, never a promotion gate. The final test window is never used for
selection and can only be evaluated once per protocol and snapshot.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from datetime import UTC, datetime
from pathlib import Path

import lightgbm as lgb
import mlflow
import mlflow.lightgbm
import numpy as np
import pandas as pd
from deltalake import DeltaTable
from fingerprint import evaluation_fingerprint
from gate import (
    KEEP,
    PROMOTE,
    RESCORE,
    SKIP,
    Champion,
    Decision,
    decide,
    unscorable,
)
from metrics import METRICS_VERSION, event_metrics, regression_metrics
from mlflow.tracking import MlflowClient
from model_store import (
    append_history,
    assert_final_test_available,
    commit_staging,
    load_metadata,
    slot_dir,
    slot_lock,
    stage_model,
    write_final_test_report,
    write_metadata,
)
from protocol import Protocol, Window, load_manifest, resolve_protocol
from schema import (
    FEATURE_COLS,
    HORIZONS,
    PREPROCESSING_VERSION,
    STATIONS,
    TARGET_COLS,
)
from slot_data import MIN_SLOT_TRAIN_ROWS, chronological_split, slot_frame

PROMOTED_STAGE = "Production"
DEFAULT_MIN_ROWS = 2_000

LGB_PARAMS = {
    "objective": "regression_l1",
    "metric": "mae",
    "learning_rate": 0.03,
    "num_leaves": 63,
    "min_child_samples": 50,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_lambda": 1.0,
    "n_estimators": 3000,
    "importance_type": "gain",
    "random_state": 42,
    "n_jobs": -1,
    "verbosity": -1,
}


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    return value if value not in (None, "") else default


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", default=_env("TRAIN_PROTOCOL", "v1"))
    parser.add_argument(
        "--manifest",
        default=str(Path(__file__).with_name("holdout.yml")),
        help="path to the protocol manifest",
    )
    parser.add_argument(
        "--gold-features",
        default=_env("GOLD_FEATURES_PATH") or _env("GOLD_FEATURES"),
        help="Delta table path for gold features (input mount)",
    )
    parser.add_argument("--export-dir", default=_env("MODEL_EXPORT_DIR"))
    parser.add_argument(
        "--evaluate-final-test",
        action="store_true",
        help="evaluate the frozen champion once on the final test window",
    )
    parser.add_argument(
        "--final-test-only",
        action="store_true",
        help="skip training and only evaluate the frozen champion",
    )
    parser.add_argument(
        "--force-final-test",
        action="store_true",
        help="allow a second final test evaluation (use with care)",
    )
    args = parser.parse_args()
    if args.final_test_only and not args.evaluate_final_test:
        parser.error("--final-test-only requires --evaluate-final-test")
    if not args.gold_features:
        parser.error("--gold-features or GOLD_FEATURES is required")
    return args


def _load_frame(gold_path: str) -> pd.DataFrame:
    table = DeltaTable(gold_path)
    columns = list(
        dict.fromkeys(
            [
                "station_id",
                "time_utc",
                "is_trainable",
                "is_partial",
                "stage_now",
                "dataset_version",
                "discharge_grain",
                *FEATURE_COLS,
                *TARGET_COLS,
            ]
        )
    )
    frame = table.to_pandas(columns=columns)
    frame["time_utc"] = pd.to_datetime(frame["time_utc"], utc=True)
    frame["station_id"] = frame["station_id"].astype(str)
    # is_trainable requires every feature and every target to be present, so
    # the last trainable row already has y_h1, y_h6, and y_h24. maturity_days
    # therefore only covers source revision lag, not target availability.
    frame = frame[frame["is_trainable"]].copy()
    if _env("TRAIN_INCLUDE_PARTIAL", "false").lower() not in {"1", "true", "yes"}:
        frame = frame[~frame["is_partial"].astype(bool)].copy()
    return frame.reset_index(drop=True)


def _window_frame(frame: pd.DataFrame, window: Window) -> pd.DataFrame:
    start = pd.Timestamp(window.start, tz="UTC")
    end = pd.Timestamp(window.end, tz="UTC") + pd.Timedelta(days=1)
    return frame[(frame["time_utc"] >= start) & (frame["time_utc"] < end)].copy()


def _split(frame: pd.DataFrame, protocol: Protocol) -> dict[str, pd.DataFrame | None]:
    final_test = (
        _window_frame(frame, protocol.final_test) if protocol.final_test else None
    )
    return {
        "train": _window_frame(frame, protocol.train),
        "selection": _window_frame(frame, protocol.selection),
        "final_test": final_test,
    }


def _evaluate(
    model,
    frame: pd.DataFrame,
    target: str,
    threshold: float,
) -> dict[str, float]:
    prediction = model.predict(frame[list(FEATURE_COLS)]) + frame["stage_now"].to_numpy()
    observed = frame[target].to_numpy()
    metrics = regression_metrics(observed, prediction)
    metrics.update(event_metrics(observed, prediction, threshold))
    return metrics


def _persistence_metrics(
    frame: pd.DataFrame, target: str, threshold: float
) -> dict[str, float]:
    observed = frame[target].to_numpy()
    persistence = frame["stage_now"].to_numpy()
    metrics = regression_metrics(observed, persistence)
    metrics.update(event_metrics(observed, persistence, threshold))
    return metrics


def _log_metrics(prefix: str, values: dict, horizon: int) -> None:
    for name in ("mae", "rmse", "bias", "nse", "kge", "pod", "far", "csi"):
        value = values.get(name)
        if value is None or not math.isfinite(float(value)):
            continue
        mlflow.log_metric(f"{prefix}_h{horizon}_{name}", float(value))


def _registered_version(
    client: MlflowClient, model_name: str, run_id: str
) -> str | None:
    try:
        versions = client.search_model_versions(f"name='{model_name}'")
    except Exception as exc:
        raise RuntimeError(
            f"cannot read registry versions for {model_name}: {exc}"
        ) from exc
    mine = [version for version in versions if version.run_id == run_id]
    if not mine:
        return None
    return max(mine, key=lambda version: int(version.version)).version


def _champion_from_metadata(meta: dict | None) -> Champion | None:
    if not meta:
        return None
    rescored = meta.get("champion_rescore") or {}
    rescored_fp = rescored.get("fingerprint")
    if isinstance(rescored_fp, dict):
        rescored_fp = rescored_fp.get("fingerprint")
    if rescored_fp:
        metrics = rescored.get("metrics") or {}
        version = meta.get("registry_version")
        return Champion(
            version=str(version) if version else None,
            mae=metrics.get("mae"),
            fingerprint=rescored_fp,
            protocol_version=meta.get("protocol_version"),
        )
    metrics = meta.get("selection_metrics") or {}
    fingerprint = meta.get("fingerprint") or {}
    version = meta.get("registry_version")
    return Champion(
        version=str(version) if version else None,
        mae=metrics.get("mae"),
        fingerprint=fingerprint.get("fingerprint"),
        protocol_version=meta.get("protocol_version"),
    )


def _load_artifact(export_dir: str, model_name: str):
    path = slot_dir(export_dir, model_name)
    if not (path / "MLmodel").exists():
        return None
    try:
        return mlflow.lightgbm.load_model(str(path))
    except Exception:  # noqa: BLE001
        return None


def _validate_artifact(model, frame: pd.DataFrame) -> tuple[bool, str]:
    if frame.empty:
        return False, "empty_selection"
    booster = getattr(model, "booster_", None)
    if booster is not None and booster.num_feature() != len(FEATURE_COLS):
        return False, "feature_count_mismatch"
    sample = frame[list(FEATURE_COLS)].head(64)
    try:
        prediction = model.predict(sample)
    except Exception as exc:  # noqa: BLE001
        return False, f"predict_failed:{type(exc).__name__}"
    if len(prediction) != len(sample):
        return False, "shape_mismatch"
    if not np.all(np.isfinite(prediction)):
        return False, "non_finite_prediction"
    return True, "ok"


def _snapshot_id(frame: pd.DataFrame, protocol: Protocol, dataset_version: str) -> str:
    """Content hash of the evaluation snapshot.

    Includes row identity, timestamps, and target values so a corrected
    observation changes the id, not just a row count.
    """
    ordered = frame.sort_values(["station_id", "time_utc"], kind="mergesort")
    digest = hashlib.sha256()
    digest.update(dataset_version.encode())
    digest.update(protocol.manifest_hash.encode())
    digest.update(str(len(ordered)).encode())
    digest.update(ordered["station_id"].astype(str).str.cat(sep="|").encode())
    stamps = pd.to_datetime(ordered["time_utc"], utc=True).astype("int64").to_numpy()
    digest.update(np.ascontiguousarray(stamps).tobytes())
    for column in (*FEATURE_COLS, *TARGET_COLS):
        values = pd.to_numeric(ordered[column], errors="coerce").to_numpy(dtype=np.float64)
        digest.update(np.ascontiguousarray(values).tobytes())
    return digest.hexdigest()[:16]


def _persist_rescore(
    export_dir: str,
    model_name: str,
    fingerprint: dict,
    metrics: dict,
    run_id: str,
) -> None:
    meta = load_metadata(export_dir, model_name)
    if not meta:
        return
    stored = (fingerprint or {}).get("fingerprint")
    meta["champion_rescore"] = {
        "fingerprint": stored,
        "metrics": metrics,
        "run_id": run_id,
        "at": datetime.now(UTC).isoformat(),
    }
    write_metadata(export_dir, model_name, meta)


def _promote(
    *,
    model,
    export_dir: str,
    model_name: str,
    registry_version: str,
    run_id: str,
    decision: Decision,
    protocol: Protocol,
    fingerprint: dict,
    selection_metrics: dict,
    persistence_metrics: dict,
    model_version: str,
    dataset_version: str,
    snapshot_id: str,
    selection_rows: int,
) -> dict:
    previous = load_metadata(export_dir, model_name) or {}
    outgoing_version = previous.get("registry_version")

    with slot_lock(export_dir, model_name):
        stage_model(model, export_dir, model_name)
        commit_staging(
            export_dir,
            model_name,
            str(outgoing_version) if outgoing_version else None,
        )
        now = datetime.now(UTC).isoformat()
        metadata = {
            "model_name": model_name,
            "status": "champion",
            "lifecycle": "champion",
            "protocol_version": protocol.version,
            "protocol_hash": protocol.manifest_hash,
            "registry_version": registry_version,
            "version": registry_version,
            "stage": PROMOTED_STAGE,
            "run_id": run_id,
            "model_version": model_version,
            "trained_at": now,
            "dataset_version": dataset_version,
            "data_snapshot_id": snapshot_id,
            "preprocessing_version": PREPROCESSING_VERSION,
            "metrics_version": METRICS_VERSION,
            "selection": protocol.selection.as_dict(),
            "selection_rows": selection_rows,
            "selection_metrics": selection_metrics,
            "persistence_metrics": persistence_metrics,
            "fingerprint": fingerprint,
            "decision": decision.reason,
            "promoted_at": now,
        }
        write_metadata(export_dir, model_name, metadata)
        append_history(
            export_dir,
            model_name,
            {
                "event": "promote",
                "reason": decision.reason,
                "from_version": outgoing_version,
                "to_version": registry_version,
                "protocol_version": protocol.version,
                "fingerprint": fingerprint.get("fingerprint"),
                "run_id": run_id,
            },
        )
    return metadata


def _mark_registry_pending(
    export_dir: str,
    model_name: str,
    run_id: str,
    error: Exception,
) -> None:
    metadata = load_metadata(export_dir, model_name) or {}
    metadata["lifecycle"] = "pending_registry"
    metadata["registry_error"] = str(error)[:500]
    write_metadata(export_dir, model_name, metadata)
    append_history(
        export_dir,
        model_name,
        {
            "event": "registry_failed",
            "run_id": run_id,
            "error": str(error)[:500],
        },
    )


def _evaluate_final_test(
    *,
    args: argparse.Namespace,
    protocol: Protocol,
    train_frame: pd.DataFrame,
    final_frame: pd.DataFrame,
    export_dir: str,
    snapshot_id: str,
    summary: dict,
) -> None:
    assert_final_test_available(
        export_dir,
        protocol.version,
        snapshot_id,
        force=args.force_final_test,
    )

    results = {}
    for station in STATIONS:
        station_train = train_frame[train_frame["station_id"] == station]
        for horizon, target in zip(HORIZONS, TARGET_COLS):
            slot = f"{station}_h{horizon}"
            model_name = f"hydrology-{station}-h{horizon}"
            model = _load_artifact(export_dir, model_name)
            rows, duplicates = slot_frame(final_frame, station, target)
            if model is None or rows.empty or duplicates:
                results[slot] = {
                    "status": "unavailable",
                    "rows": len(rows),
                    "duplicates": duplicates,
                }
                continue
            threshold = float(np.nanpercentile(station_train[target], 95))
            metrics = _evaluate(model, rows, target, threshold)
            _log_metrics(f"final_champion_{station}", metrics, horizon)
            fingerprint = evaluation_fingerprint(
                rows,
                FEATURE_COLS,
                target,
                horizon,
                PREPROCESSING_VERSION,
                METRICS_VERSION,
            )
            results[slot] = {
                "status": "evaluated",
                "rows": len(rows),
                "metrics": metrics,
                "fingerprint": fingerprint.get("fingerprint"),
            }
    summary["final_test"] = results
    write_final_test_report(
        export_dir,
        protocol.version,
        snapshot_id,
        {
            "protocol_version": protocol.version,
            "snapshot_id": snapshot_id,
            "evaluated_at": datetime.now(UTC).isoformat(),
            "results": results,
        },
    )


def main() -> int:
    args = _parse_args()
    manifest = load_manifest(args.manifest)
    frame = _load_frame(args.gold_features)
    data_start = frame["time_utc"].min().date()
    data_end = frame["time_utc"].max().date()
    protocol = resolve_protocol(args.protocol, manifest, data_start, data_end)

    splits = _split(frame, protocol)
    train_frame = splits["train"]
    selection_frame = splits["selection"]
    final_frame = splits["final_test"]

    min_rows = int(_env("TRAIN_MIN_ROWS", str(DEFAULT_MIN_ROWS)))
    if train_frame is None or len(train_frame) < min_rows:
        raise RuntimeError(
            f"only {0 if train_frame is None else len(train_frame)} train rows; "
            f"protocol {protocol.version} needs {min_rows}"
        )

    versions = frame["dataset_version"].dropna().unique()
    if len(versions) != 1:
        raise RuntimeError(f"mixed dataset_version values: {list(versions)[:5]}")
    dataset_version = str(versions[0])
    snapshot_id = _snapshot_id(frame, protocol, dataset_version)
    model_version = datetime.now(UTC).strftime("m-%Y%m%dT%H%M%SZ")
    export_dir = args.export_dir

    mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
    auto_run_id = os.getenv("MLFLOW_RUN_ID")
    if not auto_run_id:
        mlflow.set_experiment(_env("MLFLOW_EXPERIMENT", "hydrology-azure"))

    summary = {
        "model_version": model_version,
        "dataset_version": dataset_version,
        "data_snapshot_id": snapshot_id,
        "protocol": protocol.tags(),
        "rows": {name: len(part) for name, part in splits.items() if part is not None},
        "slots": {},
        "final_test": {},
    }

    run_context = (
        mlflow.start_run(run_id=auto_run_id)
        if auto_run_id
        else mlflow.start_run(run_name=model_version)
    )
    with run_context:
        run_id = mlflow.active_run().info.run_id
        client = MlflowClient()
        mlflow.set_tags(
            {
                **protocol.tags(),
                "dataset_version": dataset_version,
                "data_snapshot_id": snapshot_id,
                "preprocessing_version": PREPROCESSING_VERSION,
                "metrics_version": METRICS_VERSION,
            }
        )
        mlflow.log_params({**LGB_PARAMS, "protocol": protocol.version})

        if not args.final_test_only:
            for station in STATIONS:
                for horizon, target in zip(HORIZONS, TARGET_COLS):
                    slot = f"{station}_h{horizon}"
                    model_name = f"hydrology-{station}-h{horizon}"
                    slot_train, train_duplicates = slot_frame(
                        train_frame, station, target
                    )
                    slot_summary: dict = {
                        "train_rows": len(slot_train),
                        "train_duplicates": train_duplicates,
                    }
                    if train_duplicates or len(slot_train) < MIN_SLOT_TRAIN_ROWS:
                        slot_summary.update(
                            {
                                "decision": SKIP,
                                "reason": "insufficient_training_data",
                            }
                        )
                        summary["slots"][slot] = slot_summary
                        continue

                    selection, duplicates = slot_frame(
                        selection_frame, station, target
                    )
                    threshold = float(np.nanpercentile(slot_train[target], 95))
                    inner, holdout = chronological_split(slot_train)

                    eval_set = None
                    callbacks = [lgb.log_evaluation(0)]
                    if holdout is not None:
                        eval_set = [
                            (
                                holdout[list(FEATURE_COLS)],
                                holdout[target] - holdout["stage_now"],
                            )
                        ]
                        callbacks.insert(0, lgb.early_stopping(100, verbose=False))

                    model = lgb.LGBMRegressor(**LGB_PARAMS)
                    model.fit(
                        inner[list(FEATURE_COLS)],
                        inner[target] - inner["stage_now"],
                        eval_set=eval_set,
                        callbacks=callbacks,
                    )

                    slot_summary.update(
                        {
                            "selection_rows": len(selection),
                            "selection_duplicates": duplicates,
                        }
                    )
                    candidate_metrics = None
                    persistence_metrics = None
                    fingerprint = None
                    if not selection.empty:
                        candidate_metrics = _evaluate(model, selection, target, threshold)
                        persistence_metrics = _persistence_metrics(
                            selection, target, threshold
                        )
                        fingerprint = evaluation_fingerprint(
                            selection,
                            FEATURE_COLS,
                            target,
                            horizon,
                            PREPROCESSING_VERSION,
                            METRICS_VERSION,
                        )
                        _log_metrics(
                            f"candidate_{station}_selection",
                            candidate_metrics,
                            horizon,
                        )
                        _log_metrics(
                            f"persistence_{station}_selection",
                            persistence_metrics,
                            horizon,
                        )
                        slot_summary.update(
                            {
                                "candidate_mae": candidate_metrics.get("mae"),
                                "persistence_mae": persistence_metrics.get("mae"),
                                "fingerprint": fingerprint.get("fingerprint"),
                            }
                        )

                    try:
                        mlflow.lightgbm.log_model(
                            model,
                            name=slot,
                            registered_model_name=model_name,
                        )
                    except TypeError:
                        mlflow.lightgbm.log_model(
                            model,
                            artifact_path=slot,
                            registered_model_name=model_name,
                        )
                    registry_version = _registered_version(client, model_name, run_id)

                    decision = Decision(
                        SKIP,
                        "no_export_dir" if not export_dir else "no_selection_data",
                        False,
                    )
                    if candidate_metrics is not None and export_dir:
                        meta = load_metadata(export_dir, model_name)
                        champion = _champion_from_metadata(meta)
                        decision = decide(
                            candidate_metrics["mae"],
                            len(selection),
                            protocol.min_rows_per_slot,
                            champion,
                            fingerprint.get("fingerprint") if fingerprint else None,
                            protocol.version,
                            duplicates,
                        )

                        if decision.action == RESCORE:
                            champion_model = _load_artifact(export_dir, model_name)
                            rescored = None
                            if champion_model is not None:
                                try:
                                    rescored = _evaluate(
                                        champion_model, selection, target, threshold
                                    )
                                except Exception:  # noqa: BLE001
                                    rescored = None
                            if rescored is None:
                                decision = unscorable()
                            else:
                                champion = Champion(
                                    version=champion.version if champion else None,
                                    mae=rescored.get("mae"),
                                    fingerprint=fingerprint.get("fingerprint")
                                    if fingerprint
                                    else None,
                                    protocol_version=protocol.version,
                                )
                                decision = decide(
                                    candidate_metrics["mae"],
                                    len(selection),
                                    protocol.min_rows_per_slot,
                                    champion,
                                    fingerprint.get("fingerprint") if fingerprint else None,
                                    protocol.version,
                                    duplicates,
                                )
                                _persist_rescore(
                                    export_dir,
                                    model_name,
                                    fingerprint or {},
                                    rescored,
                                    run_id,
                                )

                        if decision.action == PROMOTE and not registry_version:
                            decision = Decision(SKIP, "registry_version_missing", False)

                        if decision.action == PROMOTE:
                            valid, reason = _validate_artifact(model, selection)
                            if not valid:
                                decision = Decision(
                                    SKIP,
                                    f"technical_validation_failed:{reason}",
                                    False,
                                )
                            else:
                                metadata = _promote(
                                    model=model,
                                    export_dir=export_dir,
                                    model_name=model_name,
                                    registry_version=registry_version,
                                    run_id=run_id,
                                    decision=decision,
                                    protocol=protocol,
                                    fingerprint=fingerprint or {},
                                    selection_metrics=candidate_metrics,
                                    persistence_metrics=persistence_metrics or {},
                                    model_version=model_version,
                                    dataset_version=dataset_version,
                                    snapshot_id=snapshot_id,
                                    selection_rows=len(selection),
                                )
                                try:
                                    client.transition_model_version_stage(
                                        model_name,
                                        registry_version,
                                        stage=PROMOTED_STAGE,
                                        archive_existing_versions=True,
                                    )
                                except Exception as exc:
                                    _mark_registry_pending(
                                        export_dir, model_name, run_id, exc
                                    )
                                    raise
                                slot_summary["promoted"] = True
                                slot_summary["metadata"] = metadata

                    slot_summary.update(
                        {
                            "decision": decision.action,
                            "reason": decision.reason,
                            "registry_version": registry_version,
                            "champion_version": (
                                (load_metadata(export_dir, model_name) or {}).get(
                                    "registry_version"
                                )
                                if export_dir
                                else None
                            ),
                        }
                    )
                    if decision.action == KEEP:
                        mlflow.set_tag(f"gate_{slot}", "champion_holds")
                    summary["slots"][slot] = slot_summary

        mlflow.log_dict(summary, "summary.json")

        if args.evaluate_final_test:
            if final_frame is None or protocol.final_test is None:
                raise RuntimeError("protocol has no final test window")
            if not export_dir:
                raise RuntimeError("final test evaluation needs an export dir")
            _evaluate_final_test(
                args=args,
                protocol=protocol,
                train_frame=train_frame,
                final_frame=final_frame,
                export_dir=export_dir,
                snapshot_id=snapshot_id,
                summary=summary,
            )
            mlflow.log_dict(summary, "summary.json")

    print(json.dumps(summary, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
