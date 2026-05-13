import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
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
import { ILLER, AYLAR, mockFirePrediction, RISK_LABELS } from "@/lib/mockData";

export const Route = createFileRoute("/yangin")({
  head: () => ({
    meta: [{ title: "Yangın Riski — Entegre Risk" }],
  }),
  component: YanginRiski,
});

function YanginRiski() {
  const { il, ay, setIl, setAy } = useRegion();
  const [target, setTarget] = React.useState<"occurrence" | "large">("occurrence");
  const [pred, setPred] = React.useState(() =>
    mockFirePrediction(il, ay, "Fire_Occurrence_1_0"),
  );

  function run() {
    setPred(
      mockFirePrediction(
        il,
        ay,
        target === "large" ? "Large_Fire_1_0" : "Fire_Occurrence_1_0",
      ),
    );
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Yangın Riski Tahmini</h1>
        <p className="text-muted-foreground text-sm mt-1">
          İl ve ay seçerek aylık yangın riski tahmini alın. Çözünürlük: il · aylık.
        </p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">İl ve Ay Seçimi</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3 items-center">
          <Select value={il} onValueChange={(v) => setIl(v as typeof il)}>
            <SelectTrigger className="w-[180px]">
              <SelectValue placeholder="İl seçiniz" />
            </SelectTrigger>
            <SelectContent>
              {ILLER.map((i) => (
                <SelectItem key={i} value={i}>{i}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={ay} onValueChange={(v) => setAy(v as typeof ay)}>
            <SelectTrigger className="w-[160px]">
              <SelectValue placeholder="Ay seçiniz" />
            </SelectTrigger>
            <SelectContent>
              {AYLAR.map((a) => (
                <SelectItem key={a} value={a}>{a}</SelectItem>
              ))}
            </SelectContent>
          </Select>
          <ToggleGroup
            type="single"
            value={target}
            onValueChange={(v) => v && setTarget(v as typeof target)}
            aria-label="Model hedefi"
          >
            <ToggleGroupItem value="occurrence">Yangın Oluşumu</ToggleGroupItem>
            <ToggleGroupItem value="large">Büyük Yangın</ToggleGroupItem>
          </ToggleGroup>
          <Button onClick={run}>Yangın Tahmini Çalıştır</Button>
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Tahmin Sonucu</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <ProbabilityGauge
              value={pred.probability}
              label={
                target === "large"
                  ? "Büyük Yangın Olasılığı"
                  : "Yangın Oluşum Olasılığı"
              }
              caption="Model çıktısı — çözünürlük: il · aylık"
            />
            <div className="flex items-center gap-2">
              <RiskBadge level={pred.riskLevel} />
            </div>
            <TextualSummary>
              {il} için {ay} {pred.probability > 0.5 ? "döneminde" : "ayında"}{" "}
              yangın riski{" "}
              <strong>{RISK_LABELS[pred.riskLevel].toLocaleUpperCase("tr")}</strong>{" "}
              olarak tahmin edilmiştir (olasılık {pred.probability.toFixed(2)}).
              Başlıca etkenler: yüksek sıcaklık anomalisi (+2.3°C), düşük bağıl
              nem (%34), 12 hot-dry ay göstergesi ve yola yakınlık. Bu çıktı
              il-aylık çözünürlüktedir; parsel düzeyinde kesinlik iddiası
              taşımaz.
            </TextualSummary>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Eylemler</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            <Button
              variant="secondary"
              onClick={() => setTarget(target === "large" ? "occurrence" : "large")}
            >
              {target === "large"
                ? "Yangın Oluşumu Moduna Geç"
                : "Büyük Yangın Moduna Geç"}
            </Button>
            <Button variant="secondary">Yanmış Alan Geçmişi</Button>
            <Button variant="secondary">Yalnızca Yangın Sezonu</Button>
            <Button variant="secondary">Tahmini Açıkla</Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Bağlamsal Göstergeler</CardTitle>
          <CardDescription>
            {il} · {ay} için ölçülen meteorolojik ve arazi değişkenleri
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Gösterge</TableHead>
                <TableHead className="text-right">Değer</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {pred.contextual.map((c) => (
                <TableRow key={c.name}>
                  <TableCell className="font-mono text-xs">{c.name}</TableCell>
                  <TableCell className="text-right tabular-nums">{c.value}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
