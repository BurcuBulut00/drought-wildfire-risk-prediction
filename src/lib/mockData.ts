export const ILLER = [
  "Antalya",
  "İzmir",
  "Muğla",
  "Adana",
  "Mersin",
  "Çanakkale",
  "Balıkesir",
  "Bursa",
  "Afyonkarahisar",
  "Manisa",
] as const;

export const HAVZALAR = [
  "Antalya Havzası",
  "Batı Akdeniz",
  "Sakarya",
  "Susurluk",
  "Gediz",
  "Büyük Menderes",
  "Seyhan",
  "Ceyhan",
] as const;

export const AYLAR = [
  "Ocak",
  "Şubat",
  "Mart",
  "Nisan",
  "Mayıs",
  "Haziran",
  "Temmuz",
  "Ağustos",
  "Eylül",
  "Ekim",
  "Kasım",
  "Aralık",
] as const;

export const YILLAR = [2018, 2019, 2020, 2021, 2022, 2023, 2024] as const;

export const MODEL_HEDEFLERI = [
  "Fire_Occurrence_1_0",
  "Large_Fire_1_0",
  "Burned_Area_Regime",
  "F12_Critical_Fill_Risk_1_0",
] as const;

export type RiskLevel = "dusuk" | "orta" | "yuksek" | "cok-yuksek";

export const RISK_LABELS: Record<RiskLevel, string> = {
  dusuk: "Düşük",
  orta: "Orta",
  yuksek: "Yüksek",
  "cok-yuksek": "Çok Yüksek",
};

export function riskLevelFromProbability(p: number): RiskLevel {
  if (p < 0.25) return "dusuk";
  if (p < 0.5) return "orta";
  if (p < 0.75) return "yuksek";
  return "cok-yuksek";
}

// Deterministic pseudo-random based on string seed
function seedRandom(seed: string): number {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i++) {
    h = Math.imul(h ^ seed.charCodeAt(i), 16777619);
  }
  return ((h >>> 0) % 10000) / 10000;
}

export interface Feature {
  name: string;
  value: number;
  unit?: string;
  importance: number;
}

export interface DroughtPrediction {
  probability: number;
  riskLevel: RiskLevel;
  features: Feature[];
  binary: 0 | 1;
}

export function mockDroughtPrediction(havza: string, yil: number): DroughtPrediction {
  const r = seedRandom(`${havza}-${yil}`);
  const probability = 0.3 + r * 0.6;
  return {
    probability,
    riskLevel: riskLevelFromProbability(probability),
    binary: probability > 0.5 ? 1 : 0,
    features: [
      { name: "Yıllık_Toplam_Yağış", value: 412, unit: "mm", importance: 0.34 },
      { name: "Sıcaklık_Anomalisi", value: 1.8, unit: "°C", importance: 0.27 },
      { name: "Akış_Mevsimsellik_Oranı", value: 0.71, importance: 0.16 },
      { name: "Yaz_Yağış_Anomalisi", value: -23, unit: "%", importance: 0.12 },
      { name: "Kış_Sıcaklık_Ort", value: 4.2, unit: "°C", importance: 0.07 },
      { name: "Rüzgar_Hızı_Ort", value: 2.1, unit: "m/s", importance: 0.04 },
    ],
  };
}

export interface FirePrediction {
  probability: number;
  riskLevel: RiskLevel;
  features: Feature[];
  contextual: { name: string; value: string }[];
}

export function mockFirePrediction(il: string, ay: string, target: string): FirePrediction {
  const r = seedRandom(`${il}-${ay}-${target}`);
  const probability = 0.4 + r * 0.55;
  return {
    probability,
    riskLevel: riskLevelFromProbability(probability),
    features: [
      { name: "Sıcaklık_Anomalisi", value: 2.3, unit: "°C", importance: 0.31 },
      { name: "Bağıl_Nem", value: 34, unit: "%", importance: 0.24 },
      { name: "Hot_Dry_Ay_Sayısı", value: 12, importance: 0.18 },
      { name: "Yola_Mesafe", value: 820, unit: "m", importance: 0.11 },
      { name: "NDVI", value: 0.42, importance: 0.09 },
      { name: "WUI_Skoru", value: 0.61, importance: 0.07 },
    ],
    contextual: [
      { name: "Maks_Sıcaklık", value: "38.2 °C" },
      { name: "Bağıl_Nem", value: "%34" },
      { name: "Rüzgar_Hızı", value: "3.4 m/s" },
      { name: "Angstrom_İndeksi", value: "2.1" },
      { name: "NDVI", value: "0.42" },
      { name: "Yola_Mesafe", value: "820 m" },
      { name: "Yerleşime_Mesafe", value: "1.2 km" },
      { name: "Nüfus_Yoğunluğu", value: "87 /km²" },
      { name: "WUI_Skoru", value: "0.61" },
      { name: "Eğim", value: "12°" },
      { name: "Bakı", value: "Güney" },
      { name: "Yükseklik", value: "480 m" },
    ],
  };
}

export function mockTimeSeries(il: string) {
  const out: { tarih: string; deger: number }[] = [];
  for (let y = 2015; y <= 2024; y++) {
    for (let m = 0; m < 12; m++) {
      const r = seedRandom(`${il}-${y}-${m}`);
      const seasonal = Math.sin(((m + 1) / 12) * Math.PI * 2 - Math.PI / 2) * 40 + 50;
      out.push({
        tarih: `${y}-${String(m + 1).padStart(2, "0")}`,
        deger: Math.max(0, Math.round(seasonal + r * 60)),
      });
    }
  }
  return out;
}

export function mockFeatureImportance(model: "kuraklik" | "yangin"): Feature[] {
  if (model === "kuraklik") {
    return [
      { name: "Yıllık_Toplam_Yağış", value: 0, importance: 0.34 },
      { name: "Sıcaklık_Anomalisi", value: 0, importance: 0.27 },
      { name: "Akış_Mevsimsellik_Oranı", value: 0, importance: 0.16 },
      { name: "Yaz_Yağış_Anomalisi", value: 0, importance: 0.12 },
      { name: "Kış_Sıcaklık_Ort", value: 0, importance: 0.07 },
      { name: "Rüzgar_Hızı_Ort", value: 0, importance: 0.04 },
    ];
  }
  return [
    { name: "Sıcaklık_Anomalisi", value: 0, importance: 0.31 },
    { name: "Bağıl_Nem", value: 0, importance: 0.24 },
    { name: "Hot_Dry_Ay_Sayısı", value: 0, importance: 0.18 },
    { name: "Yola_Mesafe", value: 0, importance: 0.11 },
    { name: "NDVI", value: 0, importance: 0.09 },
    { name: "WUI_Skoru", value: 0, importance: 0.07 },
  ];
}
