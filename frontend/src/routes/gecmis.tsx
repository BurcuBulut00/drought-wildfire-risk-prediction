import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { mockTimeSeries } from "@/lib/mockData";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
} from "recharts";
import { AlertTriangle } from "lucide-react";

export const Route = createFileRoute("/gecmis")({
  head: () => ({ meta: [{ title: "Geçmiş Analizi — Entegre Risk" }] }),
  component: Gecmis,
});

const ILLER_TAB = ["Adana", "Antalya", "Afyonkarahisar", "İzmir"] as const;

function Gecmis() {
  const [tab, setTab] = React.useState<(typeof ILLER_TAB)[number]>("Antalya");

  const monthly = React.useMemo(() => mockTimeSeries(tab), [tab]);
  const yearly = React.useMemo(() => {
    const acc: Record<number, number> = {};
    monthly.forEach((m) => {
      const y = Number(m.tarih.slice(0, 4));
      acc[y] = (acc[y] ?? 0) + (m.deger > 60 ? 1 : 0);
    });
    return Object.entries(acc).map(([y, c]) => ({ yil: Number(y), sayi: c }));
  }, [monthly]);
  const anomaly = React.useMemo(
    () =>
      monthly.map((m) => ({
        tarih: m.tarih,
        anomali: Number((m.deger / 100 - 0.5).toFixed(2)),
      })),
    [monthly],
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Geçmiş Analizi</h1>
          <p className="text-muted-foreground text-sm mt-1">
            Tarihi yangın ve kuraklık göstergeleri.
          </p>
        </div>
        <Button variant="secondary" size="sm">
          Tarih Aralığı: 2015 — 2024
        </Button>
      </header>

      <Alert variant="default" className="border-yellow-200 bg-yellow-50">
        <AlertTriangle className="h-4 w-4 text-yellow-600" />
        <AlertTitle className="text-yellow-900">Prototip Görsel</AlertTitle>
        <AlertDescription className="text-yellow-800">
          Bu bölüm henüz gerçek backend/model akışına bağlı değildir. Gösterilen veriler örnek
          amaçlıdır. Tarihsel gözlem verileri, gerçek ölçüm sonuçlarını temsil etmez.
        </AlertDescription>
      </Alert>

      <Tabs value={tab} onValueChange={(v) => setTab(v as typeof tab)}>
        <TabsList>
          {ILLER_TAB.map((i) => (
            <TabsTrigger key={i} value={i}>
              {i}
            </TabsTrigger>
          ))}
        </TabsList>
        {ILLER_TAB.map((i) => (
          <TabsContent key={i} value={i} className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Aylık Yanmış Alan (ha)</CardTitle>
                <CardDescription>{i} · 2015–2024</CardDescription>
              </CardHeader>
              <CardContent style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={monthly.slice(-60)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="tarih" fontSize={10} stroke="var(--muted-foreground)" />
                    <YAxis fontSize={11} stroke="var(--muted-foreground)" />
                    <Tooltip
                      contentStyle={{
                        background: "var(--popover)",
                        border: "1px solid var(--border)",
                        fontSize: 12,
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="deger"
                      stroke="var(--risk-cok-yuksek)"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Yıllık Yangın Sayısı</CardTitle>
              </CardHeader>
              <CardContent style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={yearly}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="yil" fontSize={11} stroke="var(--muted-foreground)" />
                    <YAxis fontSize={11} stroke="var(--muted-foreground)" />
                    <Tooltip
                      contentStyle={{
                        background: "var(--popover)",
                        border: "1px solid var(--border)",
                        fontSize: 12,
                      }}
                    />
                    <Bar dataKey="sayi" fill="var(--risk-yuksek)" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Kuraklık Anomali İndeksi</CardTitle>
              </CardHeader>
              <CardContent style={{ height: 280 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={anomaly.slice(-60)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="tarih" fontSize={10} stroke="var(--muted-foreground)" />
                    <YAxis fontSize={11} stroke="var(--muted-foreground)" />
                    <Tooltip
                      contentStyle={{
                        background: "var(--popover)",
                        border: "1px solid var(--border)",
                        fontSize: 12,
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="anomali"
                      stroke="var(--risk-orta)"
                      fill="var(--risk-orta)"
                      fillOpacity={0.4}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </TabsContent>
        ))}
      </Tabs>
    </div>
  );
}
