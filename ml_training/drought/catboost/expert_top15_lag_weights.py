"""Drought CatBoost expert model — top 15 + lag features + class weights.

Source: tez_chatboost.ipynb, original cell 8 (same core configuration as cell 7).
Preserves the historical basin-level imputation, lag-feature construction,
top-15 selection, 10-fold CV and final full-data fit.

Methodological caveat: imputation and supervised feature selection are done
before CV, and the evaluated fold is used for early stopping. Numeric target
values are also imputed if missing. This is the historical experiment, not a
leakage-corrected independent evaluation.

No plots, model export, or local model-training log files are written.
"""

# Install from terminal: pip install catboost

from pathlib import Path

TRAINING_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = TRAINING_ROOT / "datasets" / "drought_dataset"

import pandas as pd
import numpy as np
from catboost import CatBoostClassifier
from sklearn.model_selection import StratifiedKFold
# Confusion matrix modüllerini buraya ekledik
from sklearn.metrics import accuracy_score, f1_score, recall_score, precision_score, roc_auc_score, confusion_matrix
import torch

# 1. VERİYİ OKU VE SIRALA (Lag hesaplaması için Havza ve Yıl sırası şart)
path = DATA_DIR / "final_dataset_english_columns.xlsx"
df = pd.read_excel(path)
df = df.sort_values(by=['Basin_Name', 'Year']).reset_index(drop=True)

# ==============================================================================
# ADIM 1: AKILLI VERİ DOLDURMA (BASIN-LEVEL IMPUTATION)
# ==============================================================================
numeric_cols = df.select_dtypes(include=[np.number]).columns
df[numeric_cols] = df.groupby('Basin_Name')[numeric_cols].transform(lambda x: x.fillna(x.mean()))
df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].mean())

# ==============================================================================
# ADIM 2: ZAMAN GECİKMESİ ÖZELLİKLERİ (LAG FEATURES t-1)
# ==============================================================================
df['Lag1_Water_Supply_Deviation'] = df.groupby('Basin_Name')['F6_Water_Supply_Deviation_Index'].shift(1)
df['Lag1_Total_Water_Potential'] = df.groupby('Basin_Name')['F3_Total_Water_Potential_km3'].shift(1)

df['Lag1_Water_Supply_Deviation'] = df['Lag1_Water_Supply_Deviation'].fillna(df['F6_Water_Supply_Deviation_Index'])
df['Lag1_Total_Water_Potential'] = df['Lag1_Total_Water_Potential'].fillna(df['F3_Total_Water_Potential_km3'])

# ==============================================================================
# ADIM 3: VERİ HAZIRLIĞI VE GEREKSİZLERİ ÇIKARMA
# ==============================================================================
target = 'F12_Critical_Fill_Risk_1_0'

drop_cols = [
    'Region', 'Basin_Name', 'Covered_Provinces', 'Basin_Name_Normalized',
    'Dam_Fill_Ratio_Percent', 'F11_Dam_Fill_Deviation_Index', 'Year', target
]

redundant_cols = [
    'Surface_Runoff_km3', 'Annual_Mean_Flow', 'Annual_Total_Volume',
    'Irrigation_Ratio', 'F9_Basin_Demand_Intensity'
]

X_full = df.drop(columns=drop_cols + redundant_cols)
y = df[target]

# ==============================================================================
# ADIM 4: İKİ AŞAMALI ÖZELLİK SEÇİMİ (TOP 15 FEATURES)
# ==============================================================================
print("Aşama 1: En iyi 15 özellik seçiliyor...")
baseline_model = CatBoostClassifier(iterations=150, depth=3, verbose=0, random_seed=42, allow_writing_files=False)
baseline_model.fit(X_full, y)

fi_baseline = baseline_model.get_feature_importance()
top_15_indices = np.argsort(fi_baseline)[-15:]
top_15_features = X_full.columns[top_15_indices]

X = X_full[top_15_features]
print(f"Seçilen Özellikler: {list(top_15_features)}\n")

# ==============================================================================
# ADIM 5: 10-FOLD CROSS VALIDATION VE AĞIRLIKLANDIRILMIŞ EĞİTİM
# ==============================================================================
metrics = {'Accuracy': [], 'AUC': [], 'F1': [], 'Recall': [], 'Precision': []}

# Confusion matrix için tüm tahminleri ve gerçek değerleri biriktireceğimiz listeler
all_y_true = []
all_y_pred = []

skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)

params = {
    'iterations': 600,
    'learning_rate': 0.02,
    'depth': 3,
    'l2_leaf_reg': 15,
    'random_strength': 2,
    'bagging_temperature': 1,
    'class_weights': [1, 1.2],
    'loss_function': 'Logloss',
    'random_seed': 42,
    'verbose': 0,
    'allow_writing_files': False,
    'task_type': 'GPU' if torch.cuda.is_available() else 'CPU'
}

print("Aşama 2: 10-Fold Eğitim Başlıyor...")
for fold, (train_idx, test_idx) in enumerate(skf.split(X, y)):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    model = CatBoostClassifier(**params)
    model.fit(X_train, y_train, eval_set=(X_test, y_test), early_stopping_rounds=50)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    # Metrikleri kaydet
    metrics['Accuracy'].append(accuracy_score(y_test, y_pred))
    metrics['AUC'].append(roc_auc_score(y_test, y_proba))
    metrics['F1'].append(f1_score(y_test, y_pred))
    metrics['Recall'].append(recall_score(y_test, y_pred))
    metrics['Precision'].append(precision_score(y_test, y_pred))

    # Kümülatif Confusion Matrix için tahminleri biriktir
    all_y_true.extend(y_test)
    all_y_pred.extend(y_pred)

# ==============================================================================
# ADIM 6: NİHAİ SONUÇLAR, ÖNEM GRAFİĞİ VE CONFUSION MATRIX
# ==============================================================================
print("\n" + "="*45)
print(" UZMAN MODEL PERFORMANSI (Top 15 + Lag + Weights)")
print("="*45)
for m_name, m_list in metrics.items():
    print(f"{m_name:12}: {np.mean(m_list):.4f} (+/- {np.std(m_list):.4f})")
print("="*45)
 
print("\nConfusion matrix:")
print(confusion_matrix(all_y_true, all_y_pred))
importance = model.get_feature_importance()
top_indices = np.argsort(importance)[::-1]
for idx in top_indices:
    print(f"{X.columns[idx]}: {importance[idx]:.4f}")

# The final model is trained on all selected features, but not exported.
final_model = CatBoostClassifier(**params)
final_model.fit(X, y, verbose=0)
