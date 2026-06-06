import { riskLevelFromProbability } from "@/lib/mockData";
import { RISK_COLORS } from "@/lib/riskColors";

export function ProbabilityGauge({
  value,
  label,
  caption = "Model çıktısı — çözünürlük: il · aylık",
}: {
  value: number;
  label: string;
  caption?: string;
}) {
  const pct = Math.max(0, Math.min(1, value));
  const level = riskLevelFromProbability(pct);
  const color = RISK_COLORS[level];

  return (
    <div className="space-y-3" aria-label={`${label}: ${(pct * 100).toFixed(0)} yüzde`}>
      <div className="flex items-baseline justify-between gap-4">
        <span className="text-sm font-medium text-muted-foreground">{label}</span>
        <span className="text-4xl font-bold tabular-nums" style={{ color }}>
          {(pct * 100).toFixed(0)}
          <span className="text-xl text-muted-foreground">%</span>
        </span>
      </div>
      <div
        className="h-3 w-full rounded-full bg-muted overflow-hidden"
        role="progressbar"
        aria-valuenow={Math.round(pct * 100)}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${pct * 100}%`, backgroundColor: color }}
        />
      </div>
      <p className="text-xs text-muted-foreground">{caption}</p>
    </div>
  );
}
