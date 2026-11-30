"""Shared column contract for the training job."""

STATIONS = (
    "11525670",
    "11150500",
    "11454000",
)

FEATURE_COLS = (
    "stage_now",
    "stage_lag_1",
    "stage_lag_2",
    "stage_lag_3",
    "stage_lag_6",
    "stage_lag_12",
    "stage_lag_24",
    "stage_lag_48",
    "stage_lag_72",
    "stage_lag_168",
    "stage_mean_3",
    "stage_mean_6",
    "stage_mean_12",
    "stage_mean_24",
    "stage_mean_72",
    "stage_mean_168",
    "stage_max_3",
    "stage_max_6",
    "stage_max_12",
    "stage_max_24",
    "stage_max_72",
    "stage_max_168",
    "stage_diff_1",
    "stage_diff_3",
    "stage_diff_6",
    "stage_diff_24",
    "discharge_lag_1",
    "discharge_lag_3",
    "discharge_lag_6",
    "discharge_lag_24",
    "discharge_lag_72",
    "precip_sum_1",
    "precip_sum_3",
    "precip_sum_6",
    "precip_sum_24",
    "precip_sum_72",
    "precip_sum_168",
    "precip_sum_24_lag_24",
    "precip_sum_72_lag_24",
    "soil_moist_0_7",
    "soil_moist_7_28",
    "temp_c",
    "et0_mm",
    "rh_pct",
    "hour_sin",
    "hour_cos",
    "doy_sin",
    "doy_cos",
)

TARGET_COLS = ("y_h1", "y_h6", "y_h24")
HORIZONS = (1, 6, 24)

PREPROCESSING_VERSION = "gold-v1"
