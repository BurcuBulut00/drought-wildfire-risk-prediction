"""Yangın riski — tarihsel eğitim deneyi.

600 iterasyonlu dengeli CatBoost ve 0.05–0.30 eşik taraması; seçilen deney eşiği 0.15. Tarihsel kodda medyan bölmeden önce hesaplanır, eşik test üzerinde incelenir.
Kaynak: tez_chatboost(1).ipynb, hücre 26 (1 tabanlı).
Yalnızca eğitim ve konsol değerlendirmesi; çıktı dosyası oluşturulmaz.
"""

from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, accuracy_score, precision_score, recall_score, f1_score
from catboost import CatBoostClassifier
import warnings
warnings.filterwarnings('ignore')

print("="*80)
print("🛡️ ORMAN YANGINI - RADAR SİSTEMİ VE DETAYLI DENEY RAPORU 🛡️")
print("="*80)

# ==============================================================================
# 1. VERİ YÜKLEME VE TEMİZLİK
# ==============================================================================
file_path = Path(__file__).resolve().parents[2] / "datasets" / "wildfire_dataset" / "ORMAN_YANGINI_FINAL_MERGED_2013_2021.xlsx"
df = pd.read_excel(file_path)

target_col = 'Fire_Occurrence_1_0'

# Hedefi boş olanları sil
df = df.dropna(subset=[target_col]).reset_index(drop=True)

# Sızıntı (Leakage) Yapacak ve Olay Sonrası Sütunları Çıkar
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

# Kalan boşlukları medyan ile doldur (tarihsel deneyde bölme öncesi)
df = df.fillna(df.median())

# ==============================================================================
# 2. ÖZELLİK MÜHENDİSLİĞİ (İşe Yaradığı Kanıtlanmış Özellikler)
# ==============================================================================
# Yangın Hava İndeksi (Fire Weather Proxy)
if all(c in df.columns for c in ['T2M_MAX', 'WS10M', 'RH2M']):
    df['Fire_Weather_Proxy'] = (df['T2M_MAX'] * df['WS10M']) / (df['RH2M'] + 0.1)

# Girdi (X) ve Hedef (y) Ayrımı
X = df.drop(columns=[target_col])
y = df[target_col].astype(int)

# Stratified Split (Sınıf dengesini koruyan bölme)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# ==============================================================================
# 3. DOĞAL MODEL EĞİTİMİ
# ==============================================================================
print("\n🔥 CatBoost doğal dengesinde eğitiliyor...")
model = CatBoostClassifier(
    allow_writing_files=False,
    iterations=600,
    learning_rate=0.03,
    depth=6,
    auto_class_weights='Balanced', # CatBoost'un kendi makul dengeleme sistemi
    eval_metric='AUC',
    random_seed=42,
    verbose=False
)
model.fit(X_train, y_train)

# ==============================================================================
# 4. EŞİK RADARI (THRESHOLD SWEEP)
# ==============================================================================
y_test_proba = model.predict_proba(X_test)[:, 1]

print("\n" + "="*80)
print("📡 EŞİK RADARI: HANGİ EŞİK (THRESHOLD) KAÇ YANGIN YAKALIYOR?")
print("="*80)
print(f"Gerçekte Çıkan Toplam Yangın Sayısı (Test Seti): {sum(y_test)}")
print("-"*80)
print(f"{'Eşik (Threshold)':<18} | {'Yangın YAKALADI':<17} | {'Kaçırdı (Miss)':<15} | {'Yanlış Alarm':<15}")
print("-"*80)

esik_degerleri = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]

for thresh in esik_degerleri:
    preds = (y_test_proba >= thresh).astype(int)
    cm_temp = confusion_matrix(y_test, preds, labels=[0, 1])
    yakalanan = cm_temp[1][1]
    kacan = cm_temp[1][0]
    yanlis_alarm = cm_temp[0][1]

    marker = "⭐ (SEÇİLEN EŞİK)" if thresh == 0.15 else ""
    print(f"Eşik >= {thresh:.2f}     | {yakalanan:<17} | {kacan:<15} | {yanlis_alarm:<15} {marker}")

print("="*80)

# ==============================================================================
# 5. DETAYLI DENEY RAPORU (TEZ/SUNUM İÇİN)
# ==============================================================================
FINAL_THRESH = 0.15

y_pred_final = (y_test_proba >= FINAL_THRESH).astype(int)

# Confusion Matrix'ten Specificity Hesaplama
cm_final = confusion_matrix(y_test, y_pred_final, labels=[0, 1])
tn, fp, fn, tp = cm_final.ravel()
specificity = tn / (tn + fp)

print(f"\n🚀 SEÇİLEN EŞİK ({FINAL_THRESH}) İÇİN DETAYLI DENEY PERFORMANSI 🚀")
print("-" * 80)
print(f"Recall (Duyarlılık)     : {recall_score(y_test, y_pred_final):.4f}  🔥 (Çıkan yangınların ne kadarını yakaladık)")
print(f"AUC Skoru               : {roc_auc_score(y_test, y_test_proba):.4f}  🧠 (Modelin genel ayırt etme gücü)")
print(f"F1 Skoru                : {f1_score(y_test, y_pred_final):.4f}  ⚖️ (Yakalama ile yanlış alarmın harmonik dengesi)")
print(f"Precision (Hassasiyet)  : {precision_score(y_test, y_pred_final):.4f}  ⚠️ (Alarm verdiğimizde gerçekten yangın çıkma oranı)")
print(f"Accuracy (Genel Doğruluk): {accuracy_score(y_test, y_pred_final):.4f}  📊 (Sistemin genel bilme oranı)")
print(f"Specificity (Özgüllük)  : {specificity:.4f}  🛡️ (Yangın olmayan günleri doğru bilme oranı)")
print("-" * 80)

print("\n🔹 FİNAL KARMAŞIKLIK MATRİSİ:")
print(f"Gerçekte Yok (0) -> {tn} Doğru | {fp} Yanlış Alarm (FP)")
print(f"Gerçekte Var (1) -> {tp} YANGINI YAKALADI! | {fn} Gözden Kaçırdı (FN)")
print("="*80)

# En Etkili Değişkenler Raporu
feat_imp = model.get_feature_importance()
imp_df = pd.DataFrame({'Feature': X.columns, 'Importance': feat_imp}).sort_values(by='Importance', ascending=False)
print("\n🔥 Modele En Çok Etki Eden 10 Özellik:")
print(imp_df.head(10).to_string(index=False))
