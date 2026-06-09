FOREST_FIRE_DB_TO_MODEL_COLUMNS = {
    "t2m_max": "T2M_MAX",
    "rh2m": "RH2M",
    "wd10m": "WD10M",
    "wind_sin": "Wind_Sin",
    "wind_cos": "Wind_Cos",
    "t2m": "T2M",
    "ws10m": "WS10M",
    "prectotcorr": "PRECTOTCORR",
    "gwettop": "GWETTOP",
    "gwetroot": "GWETROOT",
    "gwettop_anomaly": "GWETTOP_Anomaly",
    "gwetroot_anomaly": "GWETROOT_Anomaly",
    "lag_1_gwettop_anomaly": "Lag_1_GWETTOP_Anomaly",
    "insan_baski_skoru": "Insan_Baski_Skoru",
    "orman_yuzdesi": "Orman_Yuzdesi",
    "yakit_risk_skoru": "Yakit_Risk_Skoru",
    "dominant_agac_tipi_karacam_agirlikli": (
        "Dominant_Agac_Tipi_Karacam Agirlikli"
    ),
    "dominant_agac_tipi_karacam_ve_sedir": (
        "Dominant_Agac_Tipi_Karacam ve Sedir"
    ),
    "dominant_agac_tipi_kizilcam_ve_karacam": (
        "Dominant_Agac_Tipi_Kizilcam ve Karacam"
    ),
    "dominant_agac_tipi_kizilcam_ve_tarim": (
        "Dominant_Agac_Tipi_Kizilcam ve Tarim"
    ),
    "dominant_agac_tipi_kizilcam_ve_zeytin": (
        "Dominant_Agac_Tipi_Kizilcam ve Zeytin"
    ),
    "dominant_agac_tipi_saf_kizilcam": (
        "Dominant_Agac_Tipi_Saf Kizilcam"
    ),
    "dominant_agac_tipi_saf_kizilcam_ve_maki": (
        "Dominant_Agac_Tipi_Saf Kizilcam ve Maki"
    ),
    "max_pespese_kurak_gun": "Max_Pespese_Kurak_Gun",
    "rakim_m": "Rakim_m",
    "egim_derece": "Egim_derece",
    "baki_sin": "Baki_Sin",
    "baki_cos": "Baki_Cos",
    "mevsim": "Mevsim",
    "yangin_sezonu_flag": "Yangin_Sezonu_Flag",
    "month_sin": "Month_Sin",
    "month_cos": "Month_Cos",
    "fohn_indeksi": "Fohn_Indeksi",
    "angstrom_index": "Angstrom_Index",
    "angstrom_risk_flag": "Angstrom_Risk_Flag",
    "sicaklik_anomalisi_z": "Sicaklik_Anomalisi_Z",
    "spi_proxy_yagis_anomalisi": "SPI_Proxy_Yagis_Anomalisi",
    "sicak_kurak_ay_sayisi": "Sicak_Kurak_Ay_Sayisi",
}


FOREST_FIRE_IGNORED_DB_COLUMNS = {
    "id",
    "il",
    "year",
    "month",
    "created_at",
    "source",
    "duplicate_count",
    "duplicate_resolution",
    # These values must be supplied explicitly as external features later.
    "kuraklik_olasilik_skoru",
    "kuraklik_sentetik_mi",
    # Known DB-only context columns; they are not trained model inputs.
    "broadlea",
    "conifer",
    "mixed",
    "scleroph",
    "transit",
    "othernatlc",
    "agriareas",
    "artifsurf",
    "otherlc",
    "percna2k",
}
