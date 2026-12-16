"""Drought CatBoost baseline — exclude year and f13.

Source: tez_chatboost.ipynb, original cell 12. Same core settings as
corresponding earlier reporting variants. Kept the original CV procedure.
The evaluated fold is also used for early stopping (historical limitation).
Prints evaluation summaries only; automatic CatBoost logging files disabled.
"""

from pathlib import Path

# !pip install catboost

import pandas as pd
import numpy as np
from catboost import CatBoostClassifier
from sklearn.model_selection import StratifiedKFold
# confusion_matrix ve ConfusionMatrixDisplay kütüphaneleri eklendi
from sklearn.metrics import accuracy_score, f1_score, recall_score, precision_score, roc_auc_score, confusion_matrix
import torch

# 2. VERİYİ OKU
path = Path(__file__).resolve().parents[2] / "datasets" / "drought_dataset" / "final_dataset_english_columns.xlsx"
df = pd.read_excel(path)

# 3. VERİ HAZIRLIĞI, LEAKAGE VE İSTENMEYEN SÜTUNLARI ÇIKARMA
target = 'F12_Critical_Fill_Risk_1_0'

# Kesinlikle çıkarılacaklar (Leakage, Kimlik, Yıl ve F13)
drop_cols = [
    'Region', 'Basin_Name', 'Covered_Provinces', 'Basin_Name_Normalized', # Kimlik
    'Dam_Fill_Ratio_Percent', 'F11_Dam_Fill_Deviation_Index',            # Leakage
    'Year',                                                              # İsteğin üzerine çıkarıldı
    'F13_Water_Reserve_Stability_Std',                                   # İsteğin üzerine çıkarıldı
    target
]

# Redundant (Birbirinin aynısı) ve Çok Boş Olanlar
redundant_cols = [
    'Surface_Runoff_km3', 'Annual_Mean_Flow', 'Annual_Total_Volume',
    'Irrigation_Ratio', 'F9_Basin_Demand_Intensity'
]

X = df.drop(columns=drop_cols + redundant_cols)
y = df[target]

print(f"Eğitim Başlıyor... Toplam Veri: {len(X)} satır.")
print(f"Kullanılan Özellik Sayısı: {X.shape[1]}")
print(f"Çıkarılan Sütunlar: Year, F13 ve diğer leakage/kimlik sütunları.\n")

# 4. METRİK LİSTELERİ
metrics = {
    'Accuracy': [],
    'AUC': [],
    'F1': [],
    'Recall': [],
    'Precision': []
}

# Confusion matrix için gerçek değerleri ve tahminleri biriktireceğimiz listeler
all_y_true = []
all_y_pred = []

# 5. STRATIFIED K-FOLD (5-Fold)
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

# CatBoost Parametreleri
params = {
    'iterations': 500,
    'learning_rate': 0.03,
    'depth': 3,
    'l2_leaf_reg': 10,
    'loss_function': 'Logloss',
    'random_seed': 42,
    'verbose': 0,
    'allow_writing_files': False,
    'task_type': 'GPU' if torch.cuda.is_available() else 'CPU'
}

# 6. EĞİTİM DÖNGÜSÜ
for fold, (train_idx, test_idx) in enumerate(skf.split(X, y)):
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    model = CatBoostClassifier(**params)
    model.fit(X_train, y_train, eval_set=(X_test, y_test), early_stopping_rounds=50)

    # Tahminler
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    # Metrikleri Hesapla
    metrics['Accuracy'].append(accuracy_score(y_test, y_pred))
    metrics['AUC'].append(roc_auc_score(y_test, y_proba))
    metrics['F1'].append(f1_score(y_test, y_pred))
    metrics['Recall'].append(recall_score(y_test, y_pred))
    metrics['Precision'].append(precision_score(y_test, y_pred))

    # Kümülatif confusion matrix için değerleri listeye ekle
    all_y_true.extend(y_test)
    all_y_pred.extend(y_pred)

    print(f"Fold {fold+1} | Accuracy: {metrics['Accuracy'][-1]:.4f} | AUC: {metrics['AUC'][-1]:.4f}")

# 7. SONUÇLARIN ÖZETİ
print("\n" + "="*35)
print("  MODEL PERFORMANSI (YIL & F13 HARİÇ)")
print("="*35)
for m_name, m_list in metrics.items():
    print(f"{m_name:12}: {np.mean(m_list):.4f} (+/- {np.std(m_list):.4f})")
print("="*35)
 
# Confusion matrix and feature importance are evaluation summaries, printed only.
print("\nConfusion matrix:")
print(confusion_matrix(all_y_true, all_y_pred))
importance = model.get_feature_importance()
top_indices = np.argsort(importance)[-15:][::-1]
for idx in top_indices:
    print(f"{X.columns[idx]}: {importance[idx]:.4f}")
