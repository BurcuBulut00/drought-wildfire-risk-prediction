"""Yangın riski — tarihsel eğitim deneyi.

Kuraklık skoru ile ve olmadan LR, RF (200 ağaç), CatBoost (500 iterasyon) ve RF tabanlı özellik seçimi + CatBoost karşılaştırması. Stratified 5-Fold. %40 eksiklik filtresi ve dummy dönüşümü CV öncesinde yapılır.
Kaynak: tez_chatboost(1).ipynb, hücre 22 (1 tabanlı).
Yalnızca eğitim ve konsol değerlendirmesi; çıktı dosyası oluşturulmaz.
"""

from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectFromModel
from catboost import CatBoostClassifier
import warnings
warnings.filterwarnings('ignore')

print("="*75)
print("🔥 ORMAN YANGINI - KAPSAMLI MODEL KARŞILAŞTIRMA VE A/B TESTİ 🔥")
print("="*75)

# ==============================================================================
# 1. VERİYİ YÜKLEME VE HEDEF BELİRLEME
# ==============================================================================
file_path = Path(__file__).resolve().parents[2] / "datasets" / "wildfire_dataset" / "ORMAN_YANGINI_FINAL_MERGED_2013_2021.xlsx"
df = pd.read_excel(file_path)

target_col = 'Fire_Occurrence_1_0'

# ==============================================================================
# 2. HEDEF SÜTUNU (LABEL) NaN OLANLARI DÜŞÜRME
# ==============================================================================
baslangic = len(df)
df = df.dropna(subset=[target_col]).reset_index(drop=True)
print(f"Toplam satır: {baslangic} | Hedefi boş olanlar silindi. Modelin eğitileceği satır: {len(df)}")

# ==============================================================================
# 3. DATA LEAKAGE VE GÜRÜLTÜ SÜTUNLARINI ÇIKARMA
# ==============================================================================
leakage_and_info_cols = [
    'IL', 'YEAR', 'MONTH', 'Kuraklik_Sentetik_Mi',
    'Fire_Count', 'Total_Burned_Area_ha', 'Max_Burned_Area_ha',
    'Mean_Burned_Area_ha', 'Large_Fire_1_0', 'Burned_Area_Regime'
]

land_cover_cols = [
    'BROADLEA', 'CONIFER', 'MIXED', 'SCLEROPH', 'TRANSIT',
    'OTHERNATLC', 'AGRIAREAS', 'ARTIFSURF', 'OTHERLC', 'PERCNA2K'
]

cols_to_drop = [c for c in (leakage_and_info_cols + land_cover_cols) if c in df.columns]

X_full = df.drop(columns=[target_col] + cols_to_drop)
y = df[target_col].astype(int)

print(f"🗑️ Sızıntı (Leakage) ve olay-sonrası olma ihtimali olan {len(cols_to_drop)} sütun çıkarıldı.")

# ==============================================================================
# 4. %40 NaN KURALI VE EKSİK VERİ YÖNETİMİ
# ==============================================================================
nan_oranlari = X_full.isnull().sum() / len(X_full)
yuzde_40_ustu_sutunlar = nan_oranlari[nan_oranlari > 0.40].index.tolist()

if yuzde_40_ustu_sutunlar:
    print(f"🚨 %40'tan fazla NaN içeren sütunlar tamamen silindi: {yuzde_40_ustu_sutunlar}")
    X_full = X_full.drop(columns=yuzde_40_ustu_sutunlar)
else:
    print("✅ %40'tan fazla NaN içeren sütun bulunamadı.")

# Kalan tüm değişkenlerin sayısal olduğundan emin ol (Gerekirse dummy yap)
X_full = pd.get_dummies(X_full, drop_first=True)

# ==============================================================================
# 5. DENEY A VE B İÇİN VERİ SETİ AYRIMI (A/B TESTİ)
# ==============================================================================
if 'Kuraklik_Olasilik_Skoru' in X_full.columns:
    X_A = X_full.drop(columns=['Kuraklik_Olasilik_Skoru']) # Model A: Kuraklık Skoru YOK
    X_B = X_full.copy()                                    # Model B: Kuraklık Skoru VAR
else:
    raise ValueError("A/B testi için Kuraklik_Olasilik_Skoru sütunu gereklidir.")

# ==============================================================================
# 6. MÜHENDİSLİK YAKLAŞIMI: MODELLER VE PIPELINE'LAR
# ==============================================================================
# Metrikler
scoring = {
    'Recall': 'recall',
    'F1': 'f1',
    'ROC_AUC': 'roc_auc',
    'PR_AUC': 'average_precision',
    'Accuracy': 'accuracy'
}

# 5-Fold Stratified CV
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

# Modellerin tanımlanması (Hepsi sınıf dengesizliğine karşı 'balanced' ayarında)
lr_model = LogisticRegression(class_weight='balanced', max_iter=2000, random_state=42)
rf_model = RandomForestClassifier(class_weight='balanced', n_estimators=200, max_depth=10, random_state=42)
cat_model = CatBoostClassifier(allow_writing_files=False, auto_class_weights='Balanced', iterations=500, depth=6, learning_rate=0.05, verbose=False, random_seed=42)

# Özellik Seçici (Feature Selector) -> Random Forest kullanarak en önemli özellikleri seçer
feature_selector = SelectFromModel(RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced'))

pipelines = {
    "1. Logistic Regression (Baseline)": Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler()),
        ('model', lr_model)
    ]),
    "2. Random Forest (Tüm Özellikler)": Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('model', rf_model)
    ]),
    "3. CatBoost (Tüm Özellikler)": Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('model', cat_model)
    ]),
    # MÜHENDİSLİK DOKUNUŞU: Sadece en iyi (Top) özellikleri seçerek CatBoost eğitme
    "4. CatBoost (Sadece En İyi Özellikler - Feature Selection)": Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('selector', feature_selector),
        ('model', cat_model)
    ])
}

# ==============================================================================
# 7. EĞİTİM VE A/B TESTİ DÖNGÜSÜ
# ==============================================================================
def evaluate_models(X_data, experiment_name):
    print(f"\n" + "*"*75)
    print(f"🧪 {experiment_name} 🧪")
    print("*"*75)

    results = []

    for name, pipeline in pipelines.items():
        # Stratified 5-Fold CV uygulanıyor
        scores = cross_validate(pipeline, X_data, y, cv=cv, scoring=scoring, n_jobs=-1)

        results.append({
            'Model': name,
            'Recall': np.mean(scores['test_Recall']),
            'F1': np.mean(scores['test_F1']),
            'ROC_AUC': np.mean(scores['test_ROC_AUC']),
            'PR_AUC': np.mean(scores['test_PR_AUC']),
            'Accuracy': np.mean(scores['test_Accuracy'])
        })

    # Sonuçları güzel bir tablo halinde yazdır
    results_df = pd.DataFrame(results)
    # Öncelik sırasına göre sırala: Recall > F1 > ROC_AUC
    results_df = results_df.sort_values(by=['Recall', 'F1', 'ROC_AUC'], ascending=False).reset_index(drop=True)

    print(results_df.to_string(index=False, float_format="%.4f"))
    return results_df

# DENEY A'YI ÇALIŞTIR (Kuraklık Skoru Yok)
df_res_A = evaluate_models(X_A, "DENEY A: Kuraklik_Olasilik_Skoru OLMADAN")

# DENEY B'Yİ ÇALIŞTIR (Kuraklık Skoru Var)
df_res_B = evaluate_models(X_B, "DENEY B: Kuraklik_Olasilik_Skoru İLE")

print("\n" + "="*75)
print("✅ TÜM EĞİTİMLER VE STRATIFIED 5-FOLD CV TESTLERİ TAMAMLANDI!")
print("="*75)
