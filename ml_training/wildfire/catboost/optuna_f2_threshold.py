"""Yangın riski — tarihsel eğitim deneyi.

Recall tabanlı Optuna araması ve F2 tabanlı eşik seçimi. Tarihsel çalışmada satır sırasına göre bölme uygulanır; kronolojik sıralama veri kaynağına bağlıdır. Medyan doldurma bölmeden önce, eşik seçimi eğitim tahminlerinde yapılır.
Kaynak: tez_chatboost(1).ipynb, hücre 24 (1 tabanlı).
Yalnızca eğitim ve konsol değerlendirmesi; çıktı dosyası oluşturulmaz.
"""

from pathlib import Path

import pandas as pd
import numpy as np
import optuna
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score, precision_score, recall_score, f1_score
from catboost import CatBoostClassifier
import warnings
warnings.filterwarnings('ignore')

print("="*80)
print("🏆 ORMAN YANGINI - CATBOOST MASTER PIPELINE (RECALL ÖNCELİKLİ) 🏆")
print("="*80)

# ==============================================================================
# 1. VERİ YÜKLEME VE TEMİZLİK (Data Cleaning & Leakage Prevention)
# ==============================================================================
file_path = Path(__file__).resolve().parents[2] / "datasets" / "wildfire_dataset" / "ORMAN_YANGINI_FINAL_MERGED_2013_2021.xlsx"
df = pd.read_excel(file_path)

target_col = 'Fire_Occurrence_1_0'

# Hedefi boş olanları sil
baslangic = len(df)
df = df.dropna(subset=[target_col]).reset_index(drop=True)
print(f"[1/6] Veri yüklendi. Label'ı boş olanlar silindi. Kalan satır: {len(df)}")

# Sızıntı yapacak ve gereksiz sütunları tamamen uçur (IL, YEAR ve MONTH dahil!)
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
df = df.drop(columns=cols_to_drop)
print(f"[2/6] Veri Sızıntısını önlemek için {len(cols_to_drop)} sütun çöpe atıldı.")

# Kalan tüm boşlukları medyan ile doldur (tarihsel deneyde bölme öncesi)
df = df.fillna(df.median())

# ==============================================================================
# 2. İLERİ ÖZELLİK MÜHENDİSLİĞİ (Advanced Feature Engineering)
# ==============================================================================
print("[3/6] Doğa kanunlarına uygun yeni Etkileşim Özellikleri (Interaction Features) üretiliyor...")

# Proxy 1: Yangın Hava İndeksi (Fire Weather Proxy) = (Sıcaklık * Rüzgar) / Nem
if all(c in df.columns for c in ['T2M_MAX', 'WS10M', 'RH2M']):
    df['Fire_Weather_Proxy'] = (df['T2M_MAX'] * df['WS10M']) / (df['RH2M'] + 0.1)

# Proxy 2: Kuraklık & Sıcaklık Etkileşimi = Kuraklık Skoru * Maksimum Sıcaklık
if 'Kuraklik_Olasilik_Skoru' in df.columns and 'T2M_MAX' in df.columns:
    df['Drought_Heat_Index'] = df['Kuraklik_Olasilik_Skoru'] * df['T2M_MAX']

X = df.drop(columns=[target_col])
y = df[target_col].astype(int)

# ==============================================================================
# 3. ZAMAN SERİSİ ÇAPRAZ DOĞRULAMASI İLE OPTUNA HİPERPARAMETRE OPTİMİZASYONU
# ==============================================================================
# Veriyi model ayarı (Tuning) ve Final Test olarak bölüyoruz. (İlk %80 Tuning, Son %20 Final Test)
split_idx = int(len(X) * 0.80)
X_tune, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
y_tune, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

print(f"\n[4/6] OPTUNA: Yapay Zeka en iyi CatBoost parametrelerini arıyor (Zaman Serisi CV)...")
optuna.logging.set_verbosity(optuna.logging.WARNING)

def objective(trial):
    params = {
        'iterations': trial.suggest_int('iterations', 200, 800),
        'learning_rate': trial.suggest_float('learning_rate', 0.01, 0.1, log=True),
        'depth': trial.suggest_int('depth', 4, 8),
        'l2_leaf_reg': trial.suggest_float('l2_leaf_reg', 1, 10),
        'auto_class_weights': 'Balanced',
        'verbose': False,
        'random_seed': 42
    }

    tscv = TimeSeriesSplit(n_splits=3)
    cv_recalls = []

    for train_idx, val_idx in tscv.split(X_tune):
        X_tr, X_val = X_tune.iloc[train_idx], X_tune.iloc[val_idx]
        y_tr, y_val = y_tune.iloc[train_idx], y_tune.iloc[val_idx]

        model = CatBoostClassifier(**params, allow_writing_files=False)
        model.fit(X_tr, y_tr, eval_set=(X_val, y_val), early_stopping_rounds=50)

        preds = (model.predict_proba(X_val)[:, 1] >= 0.40).astype(int)
        cv_recalls.append(recall_score(y_val, preds))

    return np.mean(cv_recalls)

study = optuna.create_study(direction='maximize')
study.optimize(objective, n_trials=20)

print("      ✅ En İyi Parametreler Bulundu:", study.best_params)

# ==============================================================================
# 4. EN İYİ MODELİ EĞİTME VE RECALL ÖNCELİKLİ (F2) EŞİK BULMA
# ==============================================================================
print("\n[5/6] En iyi parametrelerle Final Model eğitiliyor ve Altın Eşik Değeri hesaplanıyor...")

best_model = CatBoostClassifier(**study.best_params, allow_writing_files=False, auto_class_weights='Balanced', random_seed=42, verbose=False)
best_model.fit(X_tune, y_tune)

# YENİ EŞİK OPTİMİZASYONU: F2-Skoru (Recall'u Precision'dan 2 kat daha fazla önemser)
y_tune_proba = best_model.predict_proba(X_tune)[:, 1]
best_threshold = 0.5
best_f2 = 0

# Orman yangını için eşiği daha düşük bantlarda arıyoruz (0.15 - 0.50)
for thresh in np.arange(0.15, 0.50, 0.01):
    temp_preds = (y_tune_proba >= thresh).astype(int)
    p = precision_score(y_tune, temp_preds, zero_division=0)
    r = recall_score(y_tune, temp_preds, zero_division=0)

    if p + r == 0: continue

    # F2 Skoru Formülü (Recall'a 4 kat daha fazla ağırlık verir)
    temp_f2 = (5 * p * r) / ((4 * p) + r)

    if temp_f2 > best_f2:
        best_f2 = temp_f2
        best_threshold = thresh

print(f"      🎯 Recall Öncelikli Altın Eşik Değeri (Threshold): {best_threshold:.2f}")

# ==============================================================================
# 5. FİNAL TESTİ (HİÇ GÖRÜLMEYEN GELECEK VERİSİ ÜZERİNDE)
# ==============================================================================
print("\n[6/6] Model hiç görmediği Test Seti üzerinde sınava giriyor...\n")

y_test_proba = best_model.predict_proba(X_test)[:, 1]
y_pred_final = (y_test_proba >= best_threshold).astype(int)

print("="*45)
print(f"🚀 CATBOOST DENEY PERFORMANSI (Thresh: {best_threshold:.2f}) 🚀")
print("="*45)

print(f"Accuracy    : {accuracy_score(y_test, y_pred_final):.4f}")
print(f"AUC         : {roc_auc_score(y_test, y_test_proba):.4f}")
print(f"F1          : {f1_score(y_test, y_pred_final):.4f}")
print(f"Recall      : {recall_score(y_test, y_pred_final):.4f}")
print(f"Precision   : {precision_score(y_test, y_pred_final):.4f}")
print("-" * 45)

cm = confusion_matrix(y_test, y_pred_final, labels=[0, 1])
print("\n🔹 Karmaşıklık Matrisi (Confusion Matrix):")
print(f"Gerçekte 0 olanları (Yok) -> {cm[0][0]} Doğru | {cm[0][1]} Yanlış Alarm (FP)")
print(f"Gerçekte 1 olanları (Var) -> {cm[1][1]} Doğru | {cm[1][0]} Gözden Kaçırdı (Miss/FN)")
print("="*80)

# ==============================================================================
# 6. EN ETKİLİ DEĞİŞKENLER
# ==============================================================================
feat_imp = best_model.get_feature_importance()
imp_df = pd.DataFrame({'Feature': X.columns, 'Importance': feat_imp}).sort_values(by='Importance', ascending=False)
print("\n🔥 Modele En Çok Etki Eden 10 Özellik:")
print(imp_df.head(10).to_string(index=False))
