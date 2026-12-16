"""Yangın riski — tarihsel eğitim deneyi.

Zamansal CatBoost deneyi: 1000 iterasyon, 0.05 öğrenme oranı, 0.35 eşik. Tarihsel kodda test kümesi early stopping için de kullanıldığı için ölçüm bağımsız değildir.
Kaynak: tez_chatboost(1).ipynb, hücre 20 (1 tabanlı).
Yalnızca eğitim ve konsol değerlendirmesi; çıktı dosyası oluşturulmaz.
"""

from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score, precision_score, recall_score, f1_score
from catboost import CatBoostClassifier

print("="*65)
print("🌲 ORMAN YANGINI - CATBOOST (ZAMANSAL DENEY) THRESHOLD: 0.35 🌲")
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
baslangic_satir = len(df)
df = df.dropna(subset=[target_col]).reset_index(drop=True)
print(f"Toplam satır: {baslangic_satir} | Label'ı boş olanlar silindi. Kalan: {len(df)}")

# ==============================================================================
# 3. VERİ SIZINTISI (LEAKAGE) VE GÜRÜLTÜ SÜTUNLARINI ÇIKARMA
# ==============================================================================
leakage_cols = [
    'Fire_Count', 'Total_Burned_Area_ha', 'Max_Burned_Area_ha',
    'Mean_Burned_Area_ha', 'Large_Fire_1_0', 'Burned_Area_Regime'
]

# Lojistik Regresyon'da belirlediğimiz gereksiz arazi örtüleri ve MONTH tuzağı
user_drop_cols = [
    'BROADLEA', 'CONIFER', 'MIXED', 'SCLEROPH', 'TRANSIT',
    'OTHERNATLC', 'AGRIAREAS', 'ARTIFSURF', 'OTHERLC', 'PERCNA2K',
    'MONTH'
]

cols_to_drop = [c for c in (leakage_cols + user_drop_cols) if c in df.columns]
if 'Kuraklik_Sentetik_Mi' in df.columns:
    cols_to_drop.append('Kuraklik_Sentetik_Mi')

df = df.drop(columns=cols_to_drop)

# ==============================================================================
# 4. EKSİK VERİ KONTROLÜ
# ==============================================================================
if df.isnull().sum().sum() > 0:
    df = df.dropna().reset_index(drop=True)
    print(f"✅ Özelliklerdeki eksik satırlar silindi. Tam orijinal satır: {len(df)}")

# ==============================================================================
# 5. GİRDİ (X) VE HEDEF (Y) AYRIMI
# ==============================================================================
# DİKKAT: CatBoost kategorik verileri (IL) kendi işler. get_dummies yapmıyoruz!
df['IL'] = df['IL'].astype(str) # Kategori olduğunu garanti edelim

X = df.drop(columns=[target_col])
y = df[target_col].astype(int)

# ==============================================================================
# 6. ZAMANSAL (TEMPORAL) TRAIN / TEST AYRIMI
# ==============================================================================
if 'YEAR' in X.columns:
    print("\nZamana bağlı eğitim ayrımı yapılıyor (2013-2019 Eğitim, 2020-2021 Test)...")
    train_mask = X['YEAR'] <= 2019
    test_mask = X['YEAR'] > 2019

    X_train = X[train_mask].drop(columns=['YEAR'])
    X_test = X[test_mask].drop(columns=['YEAR'])
    y_train = y[train_mask]
    y_test = y[test_mask]
else:
    print("\nYEAR bulunamadı, rastgele ayrım yapılıyor...")
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# CatBoost'a kategorik sütunların hangileri olduğunu söylüyoruz
categorical_features_indices = [i for i, dtype in enumerate(X_train.dtypes) if not pd.api.types.is_numeric_dtype(dtype)]

# ==============================================================================
# 7. MODEL EĞİTİMİ (CATBOOST)
# ==============================================================================
print("CatBoost Modeli Eğitiliyor (Early Stopping Devrede)...\n")

# DİKKAT: auto_class_weights='Balanced' ile sınıf dengesizliğini otomatik çözer
model = CatBoostClassifier(
    allow_writing_files=False,
    iterations=1000,
    learning_rate=0.05,
    depth=6,
    auto_class_weights='Balanced', # 882 Negatif / 150 Pozitif sorununu telafi eder
    cat_features=categorical_features_indices,
    eval_metric='AUC',
    random_seed=42,
    verbose=100 # Sadece her 100 adımda bir bilgi ver (ekran kirliliğini önler)
)

# eval_set ile test verisini veriyoruz ki model aşırı ezberlemeye (overfitting) başladığında dursun
model.fit(
    X_train, y_train,
    eval_set=(X_test, y_test),
    early_stopping_rounds=100
)

# ==============================================================================
# 8. TAHMİN VE 0.35 EŞİK (THRESHOLD) UYGULAMASI
# ==============================================================================
THRESHOLD = 0.35

y_pred_proba = model.predict_proba(X_test)[:, 1]
y_pred_custom = (y_pred_proba >= THRESHOLD).astype(int)

print("\n" + "="*40)
print(f"📊 CATBOOST DEĞERLENDİRME SONUÇLARI (THRESHOLD: {THRESHOLD})")
print("="*40)

print(f"Accuracy    : {accuracy_score(y_test, y_pred_custom):.4f}")
print(f"AUC         : {roc_auc_score(y_test, y_pred_proba):.4f}")
print(f"F1          : {f1_score(y_test, y_pred_custom):.4f}")
print(f"Recall      : {recall_score(y_test, y_pred_custom):.4f}")
print(f"Precision   : {precision_score(y_test, y_pred_custom):.4f}")
print("-" * 40)

print("\n🔹 Karmaşıklık Matrisi (Confusion Matrix):")
cm = confusion_matrix(y_test, y_pred_custom, labels=[0, 1])
print(f"Gerçekte 0 olanları (Yok) -> {cm[0][0]} doğru bildi, {cm[0][1]} yanlış alarm (False Positive)")
print(f"Gerçekte 1 olanları (Var) -> {cm[1][1]} doğru bildi, {cm[1][0]} gözden kaçırdı (Miss)")
print("="*65)

# EKSTRA: Hangi değişkenler en çok etkili oldu?
feature_importances = model.get_feature_importance()
feature_names = X_train.columns
importance_df = pd.DataFrame({'Feature': feature_names, 'Importance': feature_importances})
importance_df = importance_df.sort_values(by='Importance', ascending=False).head(10)

print("\n🔥 CatBoost'a Göre En Etkili 10 Değişken (Yüzdelik Etki):")
print(importance_df.to_string(index=False))
