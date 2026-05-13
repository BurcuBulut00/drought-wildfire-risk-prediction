import { createFileRoute } from "@tanstack/react-router";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ProbabilityGauge } from "@/components/risk/ProbabilityGauge";
import { useRegion } from "@/components/providers/RegionContext";
import {
  mockDroughtPrediction,
  mockFirePrediction,
} from "@/lib/mockData";
import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  Legend,
} from "recharts";

export const Route = createFileRoute("/entegre")({
  head: () => ({
    meta: [{ title: "Entegre Risk — Entegre Risk" }],
  }),
  component: EntegreRisk,
});

function EntegreRisk() {
  const { il, ay, havza, yil } = useRegion();
  const drought = mockDroughtPrediction(havza, yil);
  const fire = mockFirePrediction(il, ay, "Fire_Occurrence_1_0");

  let senaryo = "Düşük Etkileşim";
  if (drought.probability > 0.6 && fire.probability > 0.6)
    senaryo = "Kritik Hidro-İklimsel Stres";
  else if (fire.probability > 0.6) senaryo = "Meteorolojik Tetikli Risk";

  const radarData = [
    { eksen: "Sıcaklık", kuraklik: 78, yangin: 88 },
    { eksen: "Yağış Açığı", kuraklik: 82, yangin: 60 },
    { eksen: "Akış", kuraklik: 71, yangin: 30 },
    { eksen: "NDVI", kuraklik: 45, yangin: 70 },
    { eksen: "Rüzgar", kuraklik: 35, yangin: 65 },
    { eksen: "Nem", kuraklik: 50, yangin: 80 },
  ];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Entegre Risk Değerlendirmesi</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Kuraklık ve yangın çıktılarının birleşik çevresel stres yorumu.
        </p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Birleşik Değerlendirme</CardTitle>
          <CardDescription>{havza} · {yil} ile {il} · {ay}</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-6 md:grid-cols-2">
          <ProbabilityGauge
            value={drought.probability}
            label="Kuraklık Olasılığı"
            caption="havza · yıllık"
          />
          <ProbabilityGauge
            value={fire.probability}
            label="Yangın Olasılığı"
            caption="il · aylık"
          />
          <div className="md:col-span-2 flex items-center gap-3">
            <span className="text-sm text-muted-foreground">Birleşik senaryo:</span>
            <Badge
              className="text-sm"
              style={{
                backgroundColor:
                  senaryo === "Kritik Hidro-İklimsel Stres"
                    ? "var(--risk-cok-yuksek)"
                    : senaryo === "Meteorolojik Tetikli Risk"
                    ? "var(--risk-yuksek)"
                    : "var(--risk-dusuk)",
                color: "white",
              }}
            >
              {senaryo}
            </Badge>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Sürücü Karşılaştırması</CardTitle>
          <CardDescription>Kuraklık vs Yangın — temel değişken eksenlerinde</CardDescription>
        </CardHeader>
        <CardContent style={{ height: 380 }}>
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData}>
              <PolarGrid stroke="var(--border)" />
              <PolarAngleAxis dataKey="eksen" tick={{ fontSize: 12, fill: "var(--muted-foreground)" }} />
              <PolarRadiusAxis tick={{ fontSize: 10 }} />
              <Radar
                name="Kuraklık"
                dataKey="kuraklik"
                stroke="var(--risk-yuksek)"
                fill="var(--risk-yuksek)"
                fillOpacity={0.3}
              />
              <Radar
                name="Yangın"
                dataKey="yangin"
                stroke="var(--risk-cok-yuksek)"
                fill="var(--risk-cok-yuksek)"
                fillOpacity={0.3}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
            </RadarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <div className="flex flex-wrap gap-2">
        <Button>Birleşik Risk Değerlendirmesi</Button>
        <Button variant="secondary">Kuraklık vs Yangın Sürücülerini Karşılaştır</Button>
        <Button variant="secondary">Etkileşim Görünümü</Button>
      </div>
    </div>
  );
}
