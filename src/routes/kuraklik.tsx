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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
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
import { useRegion } from "@/components/providers/RegionContext";
import { mockDroughtPrediction, mockTimeSeries } from "@/lib/mockData";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from "recharts";

export const Route = createFileRoute("/kuraklik")({
  head: () => ({
    meta: [{ title: "Kuraklık Riski — Entegre Risk" }],
  }),
  component: KuraklikRiski,
});

function KuraklikRiski() {
  const { havza, yil, il } = useRegion();
  const [pred, setPred] = React.useState(() => mockDroughtPrediction(havza, yil));

  function run() {
    setPred(mockDroughtPrediction(havza, yil));
  }

  const series = React.useMemo(() => {
    const monthly = mockTimeSeries(il);
    // Yıllık ortalama
    const byYear: Record<number, { sum: number; n: number }> = {};
    monthly.forEach((m) => {
      const y = Number(m.tarih.slice(0, 4));
      byYear[y] = byYear[y] || { sum: 0, n: 0 };
      byYear[y].sum += m.deger;
      byYear[y].n += 1;
    });
    return Object.entries(byYear).map(([y, v]) => ({
      yil: Number(y),
      ortalama: Math.round(v.sum / v.n),
    }));
  }, [il]);

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Kuraklık Riski Tahmini</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Havza ve yıl seçerek yıllık kuraklık riski tahmini alın. Çözünürlük: havza · yıllık.
        </p>
      </header>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Havza ve Yıl Seçimi</CardTitle>
          <CardDescription>
            Aktif seçim: <span className="font-medium text-foreground">{havza}</span> · {yil}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button onClick={run}>Kuraklık Tahmini Çalıştır</Button>
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Tahmin Çıktısı</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <ProbabilityGauge
              value={pred.probability}
              label="Kritik Doluluk Riski"
              caption="Model çıktısı — çözünürlük: havza · yıllık"
            />
            <div className="flex flex-wrap items-center gap-3">
              <RiskBadge level={pred.riskLevel} />
              <code className="text-xs px-2 py-1 rounded bg-muted font-mono">
                F12_Kritik_Doluluk_Riski = {pred.binary}
              </code>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Eylemler</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            <Button variant="secondary">Önemli Değişkenleri Göster</Button>
            <Button variant="secondary">Geçmiş Karşılaştırma</Button>
            <Button variant="secondary">Sonucu Dışa Aktar</Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Önemli Değişkenler</CardTitle>
          <CardDescription>SHAP-benzeri yorum — modelin temel sürücüleri</CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="yillik">
            <TabsList>
              <TabsTrigger value="yillik">Yıllık</TabsTrigger>
              <TabsTrigger value="mevsimlik">Mevsimlik</TabsTrigger>
              <TabsTrigger value="anomali">Anomali</TabsTrigger>
            </TabsList>
            <TabsContent value="yillik">
              <FeatureTable rows={pred.features.slice(0, 3)} />
            </TabsContent>
            <TabsContent value="mevsimlik">
              <FeatureTable rows={pred.features.slice(2, 5)} />
            </TabsContent>
            <TabsContent value="anomali">
              <FeatureTable rows={pred.features.slice(1, 6)} />
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Geçmiş Karşılaştırma</CardTitle>
          <CardDescription>2010–2024 yıllık ortalama kuraklık göstergesi</CardDescription>
        </CardHeader>
        <CardContent style={{ height: 320 }}>
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={series} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
              <XAxis dataKey="yil" stroke="var(--muted-foreground)" fontSize={12} />
              <YAxis stroke="var(--muted-foreground)" fontSize={12} />
              <Tooltip
                contentStyle={{
                  background: "var(--popover)",
                  border: "1px solid var(--border)",
                  borderRadius: 8,
                  fontSize: 12,
                }}
                labelFormatter={(l) => `Yıl ${l}`}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="ortalama"
                name="Kuraklık göstergesi"
                stroke="var(--risk-yuksek)"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}

function FeatureTable({
  rows,
}: {
  rows: { name: string; value: number; unit?: string; importance: number }[];
}) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Değişken</TableHead>
          <TableHead className="text-right">Değer</TableHead>
          <TableHead className="text-right">Önem</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {rows.map((r) => (
          <TableRow key={r.name}>
            <TableCell className="font-mono text-xs">{r.name}</TableCell>
            <TableCell className="text-right tabular-nums">
              {r.value} {r.unit ?? ""}
            </TableCell>
            <TableCell className="text-right tabular-nums text-muted-foreground">
              {(r.importance * 100).toFixed(1)}%
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
