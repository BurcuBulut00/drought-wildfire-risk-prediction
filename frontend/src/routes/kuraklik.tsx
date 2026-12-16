import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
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
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { ProbabilityGauge } from "@/components/risk/ProbabilityGauge";
import { RiskBadge } from "@/components/risk/RiskBadge";
import { useRegion } from "@/components/providers/RegionContext";
import { mockDroughtPrediction, mockTimeSeries } from "@/lib/mockData";
import { ApiError, getDroughtResult, type DroughtResultResponse } from "@/lib/api";
import { AlertTriangle, Loader2 } from "lucide-react";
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
  const [result, setResult] = React.useState<DroughtResultResponse | null>(null);
  const [loading, setLoading] = React.useState(false);
  const [error, setError] = React.useState<string | null>(null);

  async function runDroughtResult() {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await getDroughtResult({
        il,
        year: yil,
      });
      setResult(response);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Beklenmeyen bir hata oluştu.");
      }
    } finally {
      setLoading(false);
    }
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
        <p className="text-muted-foreground text-xs mt-2 italic">
          Kuraklık sonuçları önceden üretilmiş model çıktılarıdır ve Supabase'den okunur. Bu ekranda
          yeniden model eğitimi veya inference yapılmaz.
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
          <Button onClick={runDroughtResult} disabled={loading}>
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                Yükleniyor...
              </>
            ) : (
              "Kuraklık Tahmini Çalıştır"
            )}
          </Button>
        </CardContent>
      </Card>

      {error && (
        <Alert variant="destructive">
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Hata</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      )}

      {result && (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle className="text-base">Tahmin Çıktısı</CardTitle>
              <CardDescription>Supabase'ten okunan gerçek depolanmış sonuç</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <ProbabilityGauge
                value={result.kuraklik_olasilik_skoru}
                label="Kuraklık Risk Skoru"
                caption={`${(result.kuraklik_olasilik_skoru * 100).toFixed(2)}% olasılık`}
              />

              <div className="space-y-3">
                <h3 className="text-sm font-semibold">Sonuç Detayları</h3>
                <div className="grid gap-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Risk Kategorisi:</span>
                    <span className="font-medium">{result.risk_category || "—"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Kuraklık Olasılık Skoru:</span>
                    <span className="font-medium">{result.kuraklik_olasilik_skoru.toFixed(4)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Veri Kaynağı:</span>
                    <code className="text-xs bg-muted px-2 py-1 rounded">
                      {result.source_table}
                    </code>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Model bu ekranda çalıştırıldı:</span>
                    <span className="font-medium">
                      Hayır ({result.model_executed === false ? "✓" : "✗"})
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Sonuç kaydedildi:</span>
                    <span className="font-medium">
                      Hayır ({result.prediction_persisted === false ? "✓" : "✗"})
                    </span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Eylemler</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-2">
              <Button variant="secondary" disabled>
                Önemli Değişkenleri Göster
              </Button>
              <p className="text-xs text-muted-foreground">Yakında</p>
              <Button variant="secondary" disabled className="mt-2">
                Geçmiş Karşılaştırma
              </Button>
              <p className="text-xs text-muted-foreground">Yakında</p>
              <Button variant="secondary" disabled className="mt-2">
                Sonucu Dışa Aktar
              </Button>
              <p className="text-xs text-muted-foreground">Yakında</p>
            </CardContent>
          </Card>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Açıklayıcı Bölümler (Prototip)</CardTitle>
          <CardDescription>
            Bu bölüm açıklayıcı/prototip görseldir; gerçek model açıklaması değildir.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Tabs defaultValue="yillik">
            <TabsList>
              <TabsTrigger value="yillik">Yıllık</TabsTrigger>
              <TabsTrigger value="mevsimlik">Mevsimlik</TabsTrigger>
              <TabsTrigger value="anomali">Anomali</TabsTrigger>
            </TabsList>
            <TabsContent value="yillik">
              <FeatureTable
                rows={[
                  { name: "PRCP_AVG", value: 45.2, unit: "mm", importance: 0.34 },
                  { name: "TEMP_ANOM", value: 2.1, unit: "°C", importance: 0.28 },
                  { name: "FLOW_INDEX", value: 0.81, unit: "—", importance: 0.18 },
                ]}
              />
            </TabsContent>
            <TabsContent value="mevsimlik">
              <FeatureTable
                rows={[
                  { name: "PRCP_JJA", value: 120.5, unit: "mm", importance: 0.22 },
                  { name: "TEMP_JJA", value: 28.3, unit: "°C", importance: 0.19 },
                  { name: "HUMIDITY_JJA", value: 55, unit: "%", importance: 0.15 },
                ]}
              />
            </TabsContent>
            <TabsContent value="anomali">
              <FeatureTable
                rows={[
                  { name: "PRCP_ANOM_2023", value: -35, unit: "mm", importance: 0.31 },
                  { name: "TEMP_ANOM_2023", value: 1.8, unit: "°C", importance: 0.26 },
                  { name: "SPI_12M", value: -1.2, unit: "—", importance: 0.21 },
                ]}
              />
            </TabsContent>
          </Tabs>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Geçmiş Karşılaştırma (Prototip)</CardTitle>
          <CardDescription>2010–2024 yıllık ortalama kuraklık göstergesi (örnek)</CardDescription>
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
