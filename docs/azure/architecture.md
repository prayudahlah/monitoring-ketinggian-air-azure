# Arsitektur Azure

```mermaid
flowchart LR
    USGS[USGS NWIS] --> ING[01_ingest]
    OM[Open-Meteo] --> ING
    TRG[Synapse trigger<br/>tr_daily_1300_wib] --> SYN[Synapse pipeline<br/>pl_daily_hidrologi_syn]
    SYN --> ING
    ING --> BZ[(Bronze ADLS)]
    BZ --> SL[02_silver]
    SL --> SV[(Silver Delta)]
    SV --> GD[03_gold]
    GD --> GO[(Gold Delta)]
    GO --> ML[Azure ML training]
    MS[Azure ML schedule<br/>weekly retrain] --> ML
    ML --> MLF[Managed MLflow]
    MLF --> PR[04_predict]
    PR --> PD[(Predictions Delta)]
    PD --> PUB[05_publish_serving]
    PUB --> ST[(serving_state.json)]
    PUB --> MT[(model_metrics.json)]
    ST --> APP[Container Apps<br/>API + dashboard]
    MT --> APP
    KV[Key Vault] -. secret .-> APP
    ACR[ACR] -. image .-> APP
    ACR -. image .-> ML
    LOG[Log Analytics] -. log .-> SYN
    LOG -. log .-> APP
    ALERT[Azure Monitor alert] -. failure .-> SYN
```

Alur:

1. Trigger Synapse memicu pipeline `pl_daily_hidrologi_syn`.
2. `01_ingest` mengambil USGS dan Open-Meteo, menulis bronze.
3. `02_silver` membersihkan, DQ, quarantine, menulis silver Delta.
4. `03_gold` membentuk hourly, fitur, target, dataset version.
5. Azure ML melatih 9 model LightGBM, mencatat metrik dan model ke MLflow.
   Retrain mingguan dipicu schedule Azure ML setiap Selasa 16.00 WIB.
6. `04_predict` memuat champion dan menulis predictions Delta.
7. `05_publish_serving` menulis `serving_state.json` dan `model_metrics.json`.
8. Container Apps menyajikan API dan dashboard.

Jalur data berjalan di layanan Azure. Tidak ada ADF.

## Identity

- Synapse MI: storage, Key Vault, Azure ML.
- Azure ML MI: storage dan ACR.
- Container Apps: user-assigned `id-hidrologi-acr` untuk AcrPull,
  system-assigned untuk gold, Key Vault, dan Azure ML.
- GitHub Actions: OIDC.
