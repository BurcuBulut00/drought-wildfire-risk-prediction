WILDFIRE_TARGET_COLUMNS = [
    "Fire_Count",
    "Total_Burned_Area_ha",
    "Max_Burned_Area_ha",
    "Mean_Burned_Area_ha",
    "Fire_Occurrence_1_0",
    "Large_Fire_1_0",
    "Burned_Area_Regime",
]


WILDFIRE_IDENTIFIER_COLUMNS = [
    "IL",
    "YEAR",
    "MONTH",
]


WILDFIRE_EXTERNAL_FEATURE_COLUMNS = [
    "Kuraklik_Olasilik_Skoru",
]


WILDFIRE_DB_ONLY_CONTEXT_COLUMNS = [
    "BROADLEA",
    "CONIFER",
    "MIXED",
    "SCLEROPH",
    "TRANSIT",
    "OTHERNATLC",
    "AGRIAREAS",
    "ARTIFSURF",
    "OTHERLC",
    "PERCNA2K",
]
# These columns may exist in DB/context data but are not required model inputs.
# They must not be required, imputed, or fabricated when absent.


WILDFIRE_MODEL_NAME = "LogisticRegression"
WILDFIRE_MODEL_TARGET = "Fire_Occurrence_1_0"
WILDFIRE_MODEL_THRESHOLD = 0.4
WILDFIRE_MODEL_USES_DROUGHT_SCORE = True
WILDFIRE_MODEL_USES_INTERACTION_FEATURES = True
WILDFIRE_EXPECTED_FEATURE_COUNT = 48


# Authoritative order from lr_fire_risk_feature_columns_with_drought.json.
WILDFIRE_BASE_FEATURE_COLUMNS = [
    "T2M_MAX",
    "RH2M",
    "WD10M",
    "Wind_Sin",
    "Wind_Cos",
    "T2M",
    "WS10M",
    "PRECTOTCORR",
    "GWETTOP",
    "GWETROOT",
    "GWETTOP_Anomaly",
    "GWETROOT_Anomaly",
    "Insan_Baski_Skoru",
    "Orman_Yuzdesi",
    "Yakit_Risk_Skoru",
    "Dominant_Agac_Tipi_Karacam Agirlikli",
    "Dominant_Agac_Tipi_Karacam ve Sedir",
    "Dominant_Agac_Tipi_Kizilcam ve Karacam",
    "Dominant_Agac_Tipi_Kizilcam ve Tarim",
    "Dominant_Agac_Tipi_Kizilcam ve Zeytin",
    "Dominant_Agac_Tipi_Saf Kizilcam",
    "Dominant_Agac_Tipi_Saf Kizilcam ve Maki",
    "Max_Pespese_Kurak_Gun",
    "Rakim_m",
    "Egim_derece",
    "Baki_Sin",
    "Baki_Cos",
    "Mevsim",
    "Yangin_Sezonu_Flag",
    "Month_Sin",
    "Month_Cos",
    "Fohn_Indeksi",
    "Angstrom_Index",
    "Angstrom_Risk_Flag",
    "Sicaklik_Anomalisi_Z",
    "SPI_Proxy_Yagis_Anomalisi",
    "Sicak_Kurak_Ay_Sayisi",
    "Lag_1_GWETTOP_Anomaly",
    "Kuraklik_Olasilik_Skoru",
]


WILDFIRE_INTERACTION_FEATURE_COLUMNS = [
    "Low_Humidity_Signal",
    "T2M_MAX_x_LowHumidity",
    "Wind_x_LowHumidity",
    "T2M_MAX_x_WS10M",
    "DroughtScore_x_FireSeason",
    "GWETTOP_Anomaly_x_T2M_MAX",
    "Lag1_GWETTOP_Anomaly_x_T2M_MAX",
    "HumanPressure_x_FireSeason",
    "HotDryMonths_x_DroughtScore",
]


WILDFIRE_FEATURE_COLUMNS = [
    *WILDFIRE_BASE_FEATURE_COLUMNS,
    *WILDFIRE_INTERACTION_FEATURE_COLUMNS,
]
