"""Drought Logistic Regression — Year excluded, F13 retained.

Reconstructed from the supplied LR pipeline and documented second experiment; exact standalone historical source was not provided.
Training and evaluation only. Reports are printed; no output files are written.
Historical feature filtering is kept before cross-validation.
"""

from pathlib import Path

TRAINING_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = TRAINING_ROOT / "datasets" / "drought_dataset"

import pandas as pd
import numpy as np

from sklearn.model_selection import StratifiedKFold, cross_validate, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score
)

# =========================================================
# 1) DOSYAYI OKU
# =========================================================
FILE_PATH = DATA_DIR / "final_dataset_english_columns.xlsx"

df = pd.read_excel(FILE_PATH)

print("Veri boyutu:", df.shape)
print("Sütun sayısı:", len(df.columns))


# =========================================================
# 2) TARGET VE ÇIKARILACAK SÜTUNLAR
# =========================================================
TARGET_COL = "F12_Critical_Fill_Risk_1_0"

# Leakage + kimlik sütunları
DROP_COLS = [
    TARGET_COL,                       # target
    "Dam_Fill_Ratio_Percent",         # leakage
    "F11_Dam_Fill_Deviation_Index",   # leakage

    "Region",                         # kimlik
    "Basin_Name",                     # kimlik
    "Covered_Provinces",              # kimlik
    "Basin_Name_Normalized",           # kimlik
    "Year",
]



# =========================================================
# 3) TARGET TEMİZLİĞİ
# =========================================================
# Target'ı numeric yap
df[TARGET_COL] = pd.to_numeric(df[TARGET_COL], errors="coerce")

# Target boş olan satırları çıkar
df = df.dropna(subset=[TARGET_COL]).copy()

# integer target
df[TARGET_COL] = df[TARGET_COL].astype(int)

print("\nTarget dağılımı:")
print(df[TARGET_COL].value_counts(dropna=False))


# =========================================================
# 4) FEATURE MATRİSİ
# =========================================================
# Önce aday feature seti
X_full = df.drop(columns=DROP_COLS, errors="ignore").copy()
y = df[TARGET_COL].copy()

# Sadece numeric sütunları al
X = X_full.select_dtypes(include=[np.number]).copy()

print("\nModele girecek numeric feature sayısı:", X.shape[1])
print("Modele girmeyen sütunlar:")
excluded = [c for c in X_full.columns if c not in X.columns]
print(excluded)


# =========================================================
# 5) ÇOK EKSİK SÜTUNLARI İSTEĞE BAĞLI ELE
# =========================================================
# Çok eksik sütunları elemek küçük veride bazen faydalı olur.
# Burada %40'tan fazla eksik olanları çıkarıyoruz.
missing_ratio = X.isna().mean().sort_values(ascending=False)
high_missing_cols = missing_ratio[missing_ratio > 0.40].index.tolist()

print("\n%40'tan fazla eksik sütun sayısı:", len(high_missing_cols))
print(high_missing_cols)

# İstersen yorum satırına alabilirsin
X = X.drop(columns=high_missing_cols, errors="ignore")

print("\nEksik sütunlar çıkarıldıktan sonra feature sayısı:", X.shape[1])


# =========================================================
# 6) PIPELINE
# =========================================================
# Median imputation + scaling + logistic regression
pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
    ("model", LogisticRegression(
        penalty="l2",
        C=1.0,
        class_weight="balanced",
        solver="liblinear",
        max_iter=2000,
        random_state=42
    ))
])


# =========================================================
# 7) STRATIFIED 5-FOLD CV
# =========================================================
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

scoring = {
    "accuracy": "accuracy",
    "precision": "precision",
    "recall": "recall",
    "f1": "f1",
    "roc_auc": "roc_auc"
}

cv_results = cross_validate(
    pipeline,
    X,
    y,
    cv=cv,
    scoring=scoring,
    return_train_score=False,
    n_jobs=-1
)

print("\n===== 5-Fold CV Sonuçları =====")
for metric_name in scoring.keys():
    scores = cv_results[f"test_{metric_name}"]
    print(f"{metric_name.upper():<10} -> Mean: {scores.mean():.4f} | Std: {scores.std():.4f} | Scores: {np.round(scores, 4)}")


# =========================================================
# 8) OOF TAHMİNLERLE DETAYLI RAPOR
# =========================================================
# Out-of-fold tahminler
y_pred = cross_val_predict(
    pipeline,
    X,
    y,
    cv=cv,
    method="predict",
    n_jobs=-1
)

y_proba = cross_val_predict(
    pipeline,
    X,
    y,
    cv=cv,
    method="predict_proba",
    n_jobs=-1
)[:, 1]

print("\n===== OOF Classification Report =====")
print(classification_report(y, y_pred, digits=4))

print("===== Confusion Matrix =====")
print(confusion_matrix(y, y_pred))

print("\nOOF ROC-AUC:", round(roc_auc_score(y, y_proba), 4))


# =========================================================
# 9) TÜM VERİ ÜZERİNDE FİNAL MODELİ EĞİT
# =========================================================
pipeline.fit(X, y)

# Eğitilmiş logistic regression nesnesi
model = pipeline.named_steps["model"]

# Katsayı tablosu
coef_df = pd.DataFrame({
    "Feature": X.columns,
    "Coefficient": model.coef_[0],
    "Abs_Coefficient": np.abs(model.coef_[0])
}).sort_values("Abs_Coefficient", ascending=False)

print("\n===== En Etkili 20 Feature =====")
print(coef_df.head(20))
