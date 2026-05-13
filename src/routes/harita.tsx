import { createFileRoute } from "@tanstack/react-router";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { MapPlaceholder } from "@/components/risk/MapPlaceholder";
import { RISK_LABELS, type RiskLevel } from "@/lib/mockData";
import { RISK_COLORS } from "@/lib/riskColors";

export const Route = createFileRoute("/harita")({
  head: () => ({ meta: [{ title: "Harita — Entegre Risk" }] }),
  component: Harita,
});

const KATMANLAR = [
  "Kuraklık Katmanı (Havza)",
  "Yangın Katmanı (İl)",
  "Arazi Örtüsü",
  "Geçmiş Yangınlar",
  "WUI Bölgeleri",
  "NDVI",
];

function Harita() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Türkiye Risk Haritası</h1>
        <p className="text-muted-foreground text-sm mt-1">
          İl ve havza katmanlarını seçerek mekânsal risk dağılımını inceleyin.
        </p>
      </header>

      <Card>
        <CardContent className="flex flex-wrap gap-2 pt-6">
          <Button variant="secondary" size="sm">İl Seç</Button>
          <Button variant="secondary" size="sm">Havza Seç</Button>
          <Button variant="secondary" size="sm">Konumumu Bul</Button>
          <Button variant="secondary" size="sm">Geçmiş Yangınları Göster</Button>
          <Button variant="secondary" size="sm">Kuraklık Katmanını Bindir</Button>
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-[260px_1fr_220px]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Katmanlar</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {KATMANLAR.map((k, i) => (
              <div key={k} className="flex items-center gap-2">
                <Checkbox id={`layer-${i}`} defaultChecked={i < 2} />
                <Label htmlFor={`layer-${i}`} className="text-xs cursor-pointer">
                  {k}
                </Label>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardContent className="pt-6">
            <MapPlaceholder height={520} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Lejant</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(["dusuk", "orta", "yuksek", "cok-yuksek"] as RiskLevel[]).map((l) => (
              <div key={l} className="flex items-center gap-2">
                <span
                  className="h-4 w-4 rounded"
                  style={{ backgroundColor: RISK_COLORS[l] }}
                  aria-hidden
                />
                <span className="text-xs">{RISK_LABELS[l]}</span>
              </div>
            ))}
            <p className="text-[11px] text-muted-foreground pt-2">
              Renk skalası tüm haritalarda tutarlıdır.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
