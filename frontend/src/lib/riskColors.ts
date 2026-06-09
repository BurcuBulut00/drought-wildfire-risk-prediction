import type { RiskLevel } from "./mockData";

export const RISK_COLORS: Record<RiskLevel, string> = {
  dusuk: "var(--risk-dusuk)",
  orta: "var(--risk-orta)",
  yuksek: "var(--risk-yuksek)",
  "cok-yuksek": "var(--risk-cok-yuksek)",
};

export const RISK_FG: Record<RiskLevel, string> = {
  dusuk: "#ffffff",
  orta: "#1a1a1a",
  yuksek: "#ffffff",
  "cok-yuksek": "#ffffff",
};

export function wildfireRiskLevel(category: string, riskScore: number): RiskLevel {
  const normalizedCategory = category.toLocaleLowerCase("tr-TR");

  if (normalizedCategory.includes("kritik") || normalizedCategory.includes("çok yüksek")) {
    return "cok-yuksek";
  }
  if (normalizedCategory.includes("yüksek")) return "yuksek";
  if (normalizedCategory.includes("orta")) return "orta";
  if (normalizedCategory.includes("düşük")) return "dusuk";

  const normalizedScore = Math.max(0, Math.min(100, riskScore));
  if (normalizedScore < 25) return "dusuk";
  if (normalizedScore < 50) return "orta";
  if (normalizedScore < 75) return "yuksek";
  return "cok-yuksek";
}
