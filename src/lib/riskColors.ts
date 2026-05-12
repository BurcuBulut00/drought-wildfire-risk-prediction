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
