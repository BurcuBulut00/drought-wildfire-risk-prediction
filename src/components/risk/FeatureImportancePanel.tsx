import type { Feature } from "@/lib/mockData";

export function FeatureImportancePanel({
  features,
  title,
}: {
  features: Feature[];
  title?: string;
}) {
  const max = Math.max(...features.map((f) => f.importance), 0.01);
  return (
    <div className="space-y-3">
      {title && <h3 className="text-sm font-semibold text-muted-foreground">{title}</h3>}
      <ul className="space-y-2">
        {features.map((f) => {
          const pct = (f.importance / max) * 100;
          return (
            <li key={f.name} className="space-y-1">
              <div className="flex items-baseline justify-between gap-2 text-xs">
                <span className="font-medium text-foreground">{f.name}</span>
                <span className="tabular-nums text-muted-foreground">
                  {(f.importance * 100).toFixed(1)}%
                </span>
              </div>
              <div className="h-2 w-full rounded-sm bg-muted overflow-hidden">
                <div
                  className="h-full bg-primary transition-all"
                  style={{ width: `${pct}%` }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
