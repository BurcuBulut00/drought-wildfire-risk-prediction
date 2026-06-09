import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Slider } from "@/components/ui/slider";
import { Label } from "@/components/ui/label";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ProbabilityGauge } from "@/components/risk/ProbabilityGauge";
import { RiskBadge } from "@/components/risk/RiskBadge";
import { TextualSummary } from "@/components/risk/TextualSummary";
import { useRegion } from "@/components/providers/RegionContext";
import {
  mockFirePrediction,
  riskLevelFromProbability,
} from "@/lib/mockData";
import { AlertTriangle } from "lucide-react";

export const Route = createFileRoute("/senaryo")({
  head: () => ({ meta: [{ title: "Senaryo Testi — Entegre Risk" }] }),
  component: Senaryo,
});

function Senaryo() {
  const r = useRegion();
  const base = React.useMemo(
    () => mockFirePrediction(r.il, r.ay, "Fire_Occurrence_1_0"),
    [r.il, r.ay],
  );

  // Senaryo etkisi: sıcaklık artışı +, yağış düşüşü +, kuraklık stresi +
  const delta =
    r.sicaklikAnomalisi * 0.04 +
    (-r.yagisDegisimi / 100) * 0.25 +
    (r.kurakStresi - 0.5) * 0.2;
  const senaryoP = Math.max(0, Math.min(1, base.probability + delta));
  const senaryoLevel = riskLevelFromProbability(senaryoP);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Senaryo Testi</h1>
        <p className="text-muted-foreground text-sm mt-1">
          İklim parametrelerini değiştirerek tahminin nasıl tepki verdiğini görün.
        </p>
      </header>

      <Alert variant="default" className="border-yellow-200 bg-yellow-50">
        <AlertTriangle className="h-4 w-4 text-yellow-600" />
        <AlertTitle className="text-yellow-900">Prototip Görsel</AlertTitle>
        <AlertDescription className="text-yellow-800">
          Bu bölüm henüz gerçek backend/model akışına bağlı değildir. Senaryo testleri kavramsal amaçlıdır.
          Parametreleri değiştirerek model tepkisinin eğilimini görmek için kullanılabilir; gerçek yeniden tahmin yapılmaz.
        </AlertDescription>
      </Alert>

      <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Senaryo Parametreleri</CardTitle>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <Label>Sıcaklık Anomalisi (°C)</Label>
                <span className="tabular-nums">
                  {r.sicaklikAnomalisi > 0 ? "+" : ""}
                  {r.sicaklikAnomalisi.toFixed(1)}
                </span>
              </div>
              <Slider
                min={-3}
                max={5}
                step={0.1}
                value={[r.sicaklikAnomalisi]}
                onValueChange={(v) => r.setSicaklikAnomalisi(v[0])}
              />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <Label>Yağış Değişimi (%)</Label>
                <span className="tabular-nums">
                  {r.yagisDegisimi > 0 ? "+" : ""}
                  {r.yagisDegisimi}
                </span>
              </div>
              <Slider
                min={-50}
                max={50}
                step={1}
                value={[r.yagisDegisimi]}
                onValueChange={(v) => r.setYagisDegisimi(v[0])}
              />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-xs">
                <Label>Kuraklık Stresi</Label>
                <span className="tabular-nums">{r.kurakStresi.toFixed(2)}</span>
              </div>
              <Slider
                min={0}
                max={1}
                step={0.01}
                value={[r.kurakStresi]}
                onValueChange={(v) => r.setKurakStresi(v[0])}
              />
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2">
              <Button
                variant="secondary"
                size="sm"
                onClick={() => r.setSicaklikAnomalisi(2)}
              >
                Sıcaklığı Artır (+2°C)
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => r.setYagisDegisimi(-30)}
              >
                Yağışı Azalt (-30%)
              </Button>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  r.setSicaklikAnomalisi(2.5);
                  r.setYagisDegisimi(-40);
                  r.setKurakStresi(0.8);
                }}
              >
                Kuraklık Yılını Simüle Et
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  r.setSicaklikAnomalisi(0);
                  r.setYagisDegisimi(0);
                  r.setKurakStresi(0.5);
                }}
              >
                Senaryoyu Sıfırla
              </Button>
            </div>
          </CardContent>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Senaryo Sonrası Tahmin</CardTitle>
              <CardDescription>{r.il} · {r.ay}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <ProbabilityGauge value={senaryoP} label="Yangın Olasılığı (Senaryo)" />
              <RiskBadge level={senaryoLevel} />
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Karşılaştırma</CardTitle>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Metrik</TableHead>
                    <TableHead className="text-right">Mevcut Tahmin</TableHead>
                    <TableHead className="text-right">Senaryo Sonrası</TableHead>
                    <TableHead className="text-right">Fark</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow>
                    <TableCell>Olasılık</TableCell>
                    <TableCell className="text-right tabular-nums">
                      {base.probability.toFixed(2)}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {senaryoP.toFixed(2)}
                    </TableCell>
                    <TableCell className="text-right tabular-nums">
                      {(senaryoP - base.probability >= 0 ? "+" : "") +
                        (senaryoP - base.probability).toFixed(2)}
                    </TableCell>
                  </TableRow>
                  <TableRow>
                    <TableCell>Risk Seviyesi</TableCell>
                    <TableCell className="text-right">
                      <RiskBadge level={base.riskLevel} />
                    </TableCell>
                    <TableCell className="text-right">
                      <RiskBadge level={senaryoLevel} />
                    </TableCell>
                    <TableCell className="text-right text-muted-foreground">—</TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Etki Açıklaması</CardTitle>
            </CardHeader>
            <CardContent>
              <TextualSummary>
                Seçilen senaryo altında {r.il} için yangın olasılığı{" "}
                {Math.abs(senaryoP - base.probability).toFixed(2)} puan{" "}
                {senaryoP > base.probability ? "yükselmiştir" : "düşmüştür"}.
                Sıcaklık anomalisi {r.sicaklikAnomalisi > 0 ? "+" : ""}
                {r.sicaklikAnomalisi.toFixed(1)} °C, yağış değişimi %
                {r.yagisDegisimi}, kuraklık stresi {r.kurakStresi.toFixed(2)}{" "}
                seviyesindedir. Bu çıktı il-aylık çözünürlüktedir.
              </TextualSummary>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
