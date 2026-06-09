import { useRouterState } from "@tanstack/react-router";
import * as React from "react";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import { Label } from "@/components/ui/label";
import { Slider } from "@/components/ui/slider";
import { ILLER, HAVZALAR, AYLAR, YILLAR, MODEL_HEDEFLERI } from "@/lib/mockData";
import { useRegion } from "@/components/providers/RegionContext";

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="space-y-3 border-b py-4 last:border-b-0">
      <h3 className="text-[11px] uppercase tracking-wider font-semibold text-muted-foreground px-4">
        {title}
      </h3>
      <div className="space-y-3 px-4">{children}</div>
    </div>
  );
}

export function SideBar() {
  const r = useRegion();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  const senaryoActive = pathname.startsWith("/senaryo");
  const wildfireModelRoute = pathname.startsWith("/yangin") || pathname.startsWith("/harita");

  React.useEffect(() => {
    if (wildfireModelRoute && r.modelHedefi !== "Fire_Occurrence_1_0") {
      r.setModelHedefi("Fire_Occurrence_1_0");
    }
  }, [r, wildfireModelRoute]);

  return (
    <aside className="text-sm" aria-label="Bölge ve zaman seçimi">
      <Section title="Bölge Seçimi">
        <div className="space-y-1.5">
          <Label className="text-xs">İl</Label>
          <Select value={r.il} onValueChange={(v) => r.setIl(v as typeof r.il)}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {ILLER.map((i) => (
                <SelectItem key={i} value={i}>
                  {i}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1.5">
          <Label className="text-xs">Havza</Label>
          <Select value={r.havza} onValueChange={(v) => r.setHavza(v as typeof r.havza)}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {HAVZALAR.map((h) => (
                <SelectItem key={h} value={h}>
                  {h}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </Section>

      <Section title="Zaman Seçimi">
        <div className="space-y-1.5">
          <Label className="text-xs">Yıl</Label>
          <Select value={String(r.yil)} onValueChange={(v) => r.setYil(Number(v) as typeof r.yil)}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {YILLAR.map((y) => (
                <SelectItem key={y} value={String(y)}>
                  {y}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1.5">
          <Label className="text-xs">Ay</Label>
          <Select value={r.ay} onValueChange={(v) => r.setAy(v as typeof r.ay)}>
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {AYLAR.map((a) => (
                <SelectItem key={a} value={a}>
                  {a}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </Section>

      <Section title="Model Hedefi">
        {wildfireModelRoute && (
          <p className="text-[11px] text-muted-foreground">
            Gerçek yangın modeli yalnızca Fire_Occurrence_1_0 hedefini destekler.
          </p>
        )}
        <RadioGroup
          value={r.modelHedefi}
          onValueChange={(v) => r.setModelHedefi(v as typeof r.modelHedefi)}
          className="space-y-2"
        >
          {MODEL_HEDEFLERI.map((m) => {
            const disabled = wildfireModelRoute && m !== "Fire_Occurrence_1_0";

            return (
              <div key={m} className="flex items-start gap-2">
                <RadioGroupItem value={m} id={`model-${m}`} disabled={disabled} />
                <Label htmlFor={`model-${m}`} className="cursor-pointer text-xs font-mono">
                  {m}
                  {disabled && (
                    <span className="block font-sans text-[10px] text-muted-foreground">
                      Bu sürümde aktif değil
                    </span>
                  )}
                </Label>
              </div>
            );
          })}
        </RadioGroup>
      </Section>

      <Section title="Senaryo Slider'ları">
        <p className="text-[11px] text-muted-foreground -mt-1">
          {senaryoActive
            ? "Aktif: değerleri değiştirin."
            : "Yalnızca Senaryo Testi sayfasında etkindir."}
        </p>
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs">
            <Label>Sıcaklık Anomalisi (°C)</Label>
            <span className="tabular-nums text-muted-foreground">
              {r.sicaklikAnomalisi > 0 ? "+" : ""}
              {r.sicaklikAnomalisi.toFixed(1)}
            </span>
          </div>
          <Slider
            disabled={!senaryoActive}
            min={-3}
            max={5}
            step={0.1}
            value={[r.sicaklikAnomalisi]}
            onValueChange={(v) => r.setSicaklikAnomalisi(v[0])}
          />
        </div>
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs">
            <Label>Yağış Değişimi (%)</Label>
            <span className="tabular-nums text-muted-foreground">
              {r.yagisDegisimi > 0 ? "+" : ""}
              {r.yagisDegisimi}
            </span>
          </div>
          <Slider
            disabled={!senaryoActive}
            min={-50}
            max={50}
            step={1}
            value={[r.yagisDegisimi]}
            onValueChange={(v) => r.setYagisDegisimi(v[0])}
          />
        </div>
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs">
            <Label>Kuraklık Stresi</Label>
            <span className="tabular-nums text-muted-foreground">{r.kurakStresi.toFixed(2)}</span>
          </div>
          <Slider
            disabled={!senaryoActive}
            min={0}
            max={1}
            step={0.01}
            value={[r.kurakStresi]}
            onValueChange={(v) => r.setKurakStresi(v[0])}
          />
        </div>
      </Section>
    </aside>
  );
}
