import { Badge } from "@/components/ui/badge";
import { RISK_COLORS, RISK_FG } from "@/lib/riskColors";
import { RISK_LABELS, type RiskLevel } from "@/lib/mockData";
import { cn } from "@/lib/utils";

export function RiskBadge({ level, className }: { level: RiskLevel; className?: string }) {
  return (
    <Badge
      className={cn(
        "border-0 font-semibold tracking-wide uppercase text-xs px-2.5 py-1",
        className,
      )}
      style={{ backgroundColor: RISK_COLORS[level], color: RISK_FG[level] }}
      aria-label={`Risk seviyesi: ${RISK_LABELS[level]}`}
    >
      {RISK_LABELS[level]}
    </Badge>
  );
}
