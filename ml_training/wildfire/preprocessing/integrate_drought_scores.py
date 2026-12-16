"""Yangın verisine havza-yıl kuraklık olasılık skorlarının aktarılması.

Kaynak: tez_chatboost(1).ipynb hücre 10 ve Yapıştırılan metin(2).txt.
Orijinal eşleştirme, ortalama ve eksik veri doldurma mantığı korunur.
Colab değişkenleri yerine açık girdiler alınır; Excel çıktısı oluşturulmaz.
Değerlendirme sırasında skorlar yalnızca eğitim verisine dayanan out-of-fold
veya geçmişe dayalı tahminlerden sağlanmalıdır. Tarihsel ilin ortalaması da
gelecek/test bilgisi içermemelidir; aşağıdaki doldurma tarihsel kodu temsil eder.
"""

import pandas as pd
import numpy as np


def integrate_drought_scores(drought_df, drought_scores, wildfire_df):
    """Kuraklık verisiyle aynı satır sırasında olan olasılıkları alır,
    2013–2021 yangın verisiyle birleştirir ve DataFrame döndürür.
    """
    # 1. KURAKLIK SKORLARINI ÜRETME VE İSİM TEMİZLİĞİ
    df = drought_df.copy()
    if len(drought_scores) != len(df):
        raise ValueError('Kuraklık skorları veri satırlarıyla aynı uzunlukta olmalıdır.')
    df['Kuraklik_Olasilik_Skoru'] = np.asarray(drought_scores, dtype=float)

    df_drought_scores = df[['Basin_Name', 'Year', 'Kuraklik_Olasilik_Skoru']].copy()
    df_drought_scores = df_drought_scores.groupby(['Basin_Name', 'Year']).mean().reset_index()

    # Havza isimlerini küçük harfe çevirip boşlukları siliyoruz (Güvenlik için)
    df_drought_scores['Basin_Name_Clean'] = df_drought_scores['Basin_Name'].astype(str).str.lower().str.replace(' ', '').str.replace('_', '')

    # ==============================================================================
    # 2. DİNAMİK HAVZA - İL EŞLEŞTİRMESİ (VERİ SETİNDEN OTOMATİK ÇEKİM)
    # ==============================================================================
    print("  * Havza-İl eşleşmeleri 'Covered_Provinces' sütunundan dinamik olarak çekiliyor...")

    # Veri setindeki eşsiz Havza ve İl gruplarını alıyoruz
    basin_prov_df = df[['Basin_Name', 'Covered_Provinces']].drop_duplicates().dropna()

    # Türkçe karakterleri İngilizce'ye çeviren ve temizleyen yardımcı fonksiyon
    def clean_province_name(prov):
        prov = prov.strip().title()
        replacements = {'ı': 'i', 'İ': 'I', 'ğ': 'g', 'Ğ': 'G', 'ü': 'u', 'Ü': 'U',
                        'ş': 's', 'Ş': 'S', 'ö': 'o', 'Ö': 'O', 'ç': 'c', 'Ç': 'C'}
        for tr, eng in replacements.items():
            prov = prov.replace(tr, eng)
        return prov

    mapping_rows = []
    for _, row in basin_prov_df.iterrows():
        basin_clean = str(row['Basin_Name']).lower().replace(' ', '').replace('_', '')

        # İller virgül veya tire ile ayrılmış olabilir, hepsini virgüle çevirip parçalıyoruz
        provinces_raw = str(row['Covered_Provinces']).replace('-', ',').replace('/', ',').split(',')

        for prov in provinces_raw:
            clean_prov = clean_province_name(prov)
            if clean_prov: # Boşlukları atla
                mapping_rows.append({'Basin_Name_Clean': basin_clean, 'IL': clean_prov})

    df_mapping = pd.DataFrame(mapping_rows, columns=['Basin_Name_Clean', 'IL'])

    # Ege ve Akdeniz illerimizi filtreleyelim (Yangın veri setimizde olmayan İç Anadolu illeri vs. karışmasın)
    target_provinces = ["Izmir", "Manisa", "Aydin", "Denizli", "Usak", "Mugla",
                        "Antalya", "Isparta", "Burdur", "Mersin", "Adana", "Hatay", "Osmaniye"]
    df_mapping = df_mapping[df_mapping['IL'].isin(target_provinces)]

    # Dinamik olarak oluşturduğumuz sözlük ile skorları birleştiriyoruz
    df_il_drought = pd.merge(df_drought_scores, df_mapping, on='Basin_Name_Clean', how='inner')

    # ÇOK KRİTİK: Bir il (Örn: İzmir) birden fazla havzada yer alıyorsa, skorlarının ortalamasını alarak tekilleştir!
    df_il_drought = df_il_drought.groupby(['IL', 'Year'])['Kuraklik_Olasilik_Skoru'].mean().reset_index()

    df_il_drought.rename(columns={'Year': 'YEAR'}, inplace=True)

    # ==============================================================================
    # 3. YANGIN VERİ SETİ (V3) İLE BİRLEŞTİRME
    # ==============================================================================
    df_fire = wildfire_df.copy()

    print("  * Yangın veri seti 2013-2021 yılları arasına daraltılıyor...")
    df_fire = df_fire[(df_fire['YEAR'] >= 2013) & (df_fire['YEAR'] <= 2021)].reset_index(drop=True)

    # İl ve Yıl üzerinden birleştirme (Merge) yapıyoruz
    df_fire_v4 = pd.merge(df_fire, df_il_drought, on=['IL', 'YEAR'], how='left')

    # ==============================================================================
    # 4. KESİN EKSİK TESPİTİ VE RAPORLAMA (GÜVENLİK AĞI)
    # ==============================================================================
    missing_mask = df_fire_v4['Kuraklik_Olasilik_Skoru'].isnull()
    eksik_sayisi = missing_mask.sum()

    if eksik_sayisi > 0:
        print("\n⚠️ DİKKAT: Bazı kayıtlar havza verisiyle eşleşmedi (Sentetik veri üretilecek)!")
        eksik_ilanlar = df_fire_v4[missing_mask][['IL', 'YEAR']].drop_duplicates()
        print("\n[EKSİK OLAN İL VE YILLAR LİSTESİ]:")
        print(eksik_ilanlar.to_string(index=False))
    else:
        print("\n✅ MÜKEMMEL! Yangın veri setindeki tüm iller Covered_Provinces sütunu ile kusursuz eşleşti.")

    # MODEL İÇİN İZ BIRAKMA (BAYRAK SÜTUNU)
    df_fire_v4['Kuraklik_Sentetik_Mi'] = missing_mask.astype(int)

    # ==============================================================================
    # 5. DOLDURMA (IMPUTATION) İŞLEMLERİ
    # ==============================================================================
    # Adım 1: Kısmi eksiklikler varsa (bazı yıllar yoksa) ilin tarihsel ortalamasıyla doldur
    df_fire_v4['Kuraklik_Olasilik_Skoru'] = df_fire_v4.groupby('IL')['Kuraklik_Olasilik_Skoru'].transform(lambda x: x.fillna(x.mean()))

    # Adım 2: İl tamamen eksikse matematiksel proxy (Sigmoid) ile kurtar
    if df_fire_v4['Kuraklik_Olasilik_Skoru'].isnull().sum() > 0:
        df_fire_v4['Kuraklik_Olasilik_Skoru'] = df_fire_v4['Kuraklik_Olasilik_Skoru'].fillna(
            1 / (1 + np.exp(df_fire_v4['GWETTOP_Anomaly']))
        )

    return df_fire_v4
