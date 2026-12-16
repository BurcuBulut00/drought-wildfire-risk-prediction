"""Yangın riski — tarihsel eğitim deneyi.

İyileştirilmiş lojistik regresyon deneyi. MONTH çıkarılır, eşik 0.35; TXT dosyasındaki kodla aynıdır.
Kaynak: tez_chatboost(1).ipynb, hücre 18 (1 tabanlı).
Yalnızca eğitim ve konsol değerlendirmesi; çıktı dosyası oluşturulmaz.
"""

from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score, precision_score, recall_score, f1_score

print("="*65)
print("🔥 ORMAN YANGINI - OPTİMİZE LOJİSTİK REGRESYON (THRESHOLD 0.35) 🔥")
print("="*65)

# ==============================================================================
# 1. VERİYİ YÜKLEME VE HEDEF BELİRLEME
# ==============================================================================
file_path = Path(__file__).resolve().parents[2] / "datasets" / "wildfire_dataset" / "ORMAN_YANGINI_FINAL_MERGED_2013_2021.xlsx"
df = pd.read_excel(file_path)

target_col = 'Fire_Occurrence_1_0'

# ==============================================================================
# 2. HEDEF (LABEL) SÜTUNU BOŞ OLANLARI DÜŞÜRME
# ==============================================================================
df = df.dropna(subset=[target_col]).reset_index(drop=True)

# ==============================================================================
# 3. VERİ SIZINTISI (LEAKAGE) VE GÜRÜLTÜ SÜTUNLARINI ÇIKARMA
# ==============================================================================
leakage_cols = [
    'Fire_Count', 'Total_Burned_Area_ha', 'Max_Burned_Area_ha',
    'Mean_Burned_Area_ha', 'Large_Fire_1_0', 'Burned_Area_Regime'
]

# DİKKAT (ÇÖZÜM B): 'MONTH' sütunu eklendi! Sadece Month_Sin ve Month_Cos kalacak.
user_drop_cols = [
    'BROADLEA', 'CONIFER', 'MIXED', 'SCLEROPH', 'TRANSIT',
    'OTHERNATLC', 'AGRIAREAS', 'ARTIFSURF', 'OTHERLC', 'PERCNA2K',
    'MONTH' # <--- Multicollinearity Tuzağını Temizliyoruz
]

all_cols_to_drop = leakage_cols + user_drop_cols
cols_to_drop = [c for c in all_cols_to_drop if c in df.columns]

if 'Kuraklik_Sentetik_Mi' in df.columns:
    cols_to_drop.append('Kuraklik_Sentetik_Mi')

df = df.drop(columns=cols_to_drop)

# ==============================================================================
# 4. EKSİK VERİ KONTROLÜ
# ==============================================================================
if df.isnull().sum().sum() > 0:
    df = df.dropna().reset_index(drop=True)

# ==============================================================================
# 5. GİRDİ (X) VE HEDEF (Y) AYRIMI
# ==============================================================================
df = pd.get_dummies(df, columns=['IL'], drop_first=True)
X = df.drop(columns=[target_col])
y = df[target_col].astype(int)

# ==============================================================================
# 6. ZAMANSAL (TEMPORAL) TRAIN / TEST AYRIMI
# ==============================================================================
if 'YEAR' in X.columns:
    train_mask = X['YEAR'] <= 2019
    test_mask = X['YEAR'] > 2019

    X_train = X[train_mask].drop(columns=['YEAR'])
    X_test = X[test_mask].drop(columns=['YEAR'])
    y_train = y[train_mask]
    y_test = y[test_mask]
else:
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# ==============================================================================
# 7. ÖLÇEKLENDİRME (SCALING)
# ==============================================================================
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

# ==============================================================================
# 8. MODEL EĞİTİMİ
# ==============================================================================
print("Model Eğitiliyor...\n")
model = LogisticRegression(class_weight='balanced', max_iter=2000, random_state=42)
model.fit(X_train_scaled, y_train)

# ==============================================================================
# 9. DİKKAT (ÇÖZÜM C): TAHMİN VE 0.35 EŞİK (THRESHOLD) UYGULAMASI
# ==============================================================================
# Sadece predict_proba kullanıp, skoru 0.35'ten büyük olanları 1 (Yangın) kabul ediyoruz.
THRESHOLD = 0.35

y_pred_proba = model.predict_proba(X_test_scaled)[:, 1]
y_pred_custom = (y_pred_proba >= THRESHOLD).astype(int)

print("="*40)
print(f"📊 MODEL DEĞERLENDİRME SONUÇLARI (THRESHOLD: {THRESHOLD})")
print("="*40)

print(f"Accuracy    : {accuracy_score(y_test, y_pred_custom):.4f}")
print(f"AUC         : {roc_auc_score(y_test, y_pred_proba):.4f}")
print(f"F1          : {f1_score(y_test, y_pred_custom):.4f}")
print(f"Recall      : {recall_score(y_test, y_pred_custom):.4f}")
print(f"Precision   : {precision_score(y_test, y_pred_custom):.4f}")
print("-" * 40)

print("\n🔹 Karmaşıklık Matrisi (Confusion Matrix):")
cm = confusion_matrix(y_test, y_pred_custom, labels=[0, 1])
print(f"Gerçekte 0 olanları (Yok) -> {cm[0][0]} doğru bildi, {cm[0][1]} yanlış alarm verdi (False Positive)")
print(f"Gerçekte 1 olanları (Var) -> {cm[1][1]} doğru bildi, {cm[1][0]} gözden kaçırdı (Miss / False Negative)")
print("="*65)

# EKSTRA: Hangi değişkenler en çok etkili oldu?
feature_names = X_train.columns
coefficients = model.coef_[0]
importance_df = pd.DataFrame({'Feature': feature_names, 'Coefficient': coefficients})
importance_df = importance_df.sort_values(by='Coefficient', key=abs, ascending=False).head(10)

print("\n🔥 En Etkili 10 Değişken (Katsayılarına Göre):")
print(importance_df.to_string(index=False))
