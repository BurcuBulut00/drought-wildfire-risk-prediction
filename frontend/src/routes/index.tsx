import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, Droplets, Flame, Layers, AlertTriangle } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { MapPlaceholder } from "@/components/risk/MapPlaceholder";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Ana Sayfa — Entegre Risk Karar Destek Platformu" },
      {
        name: "description",
        content:
          "Türkiye için entegre kuraklık ve yangın riski karar destek platformu — akademik tez sürümü.",
      },
    ],
  }),
  component: AnaSayfa,
});

function AnaSayfa() {
  return (
    <div className="space-y-8">
      <section className="space-y-4 max-w-3xl">
        <span className="inline-block text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">
          Karar Destek Platformu
        </span>
        <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
          Entegre Çevresel Risk Tahmin ve Karar Destek Platformu
        </h1>
        <p className="text-muted-foreground leading-relaxed">
          Bu platform Türkiye genelinde iki ayrı modeli birleştirir:{" "}
          <strong className="text-foreground">kuraklık riski</strong>{" "}
          havza-yıllık çözünürlükte hidro-iklimsel göstergelerden, {" "}
          <strong className="text-foreground">yangın riski</strong> ise il-aylık
          çözünürlükte meteorolojik ve arazi değişkenlerinden tahmin edilir.
          Çıktılar, karar vericilerin senaryo karşılaştırması ve önceliklendirme
          yapmasını destekler.
        </p>
      </section>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Droplets className="h-5 w-5" style={{ color: "var(--risk-yuksek)" }} />
              <CardTitle className="text-base">Kuraklık Modeli</CardTitle>
            </div>
            <CardDescription>Havza · Yıllık</CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Yağış, sıcaklık anomalisi ve akış göstergelerinden kritik doluluk
            riski tahmini.
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Flame className="h-5 w-5" style={{ color: "var(--risk-cok-yuksek)" }} />
              <CardTitle className="text-base">Yangın Modeli</CardTitle>
            </div>
            <CardDescription>İl · Aylık</CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Sıcaklık, nem, rüzgâr, yağış, toprak nemi, topoğrafya, insan baskısı, 
            orman/fuel göstergeleri ve kuraklık skoru ile il-ay düzeyinde yangın oluşum olasılığı.
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <Layers className="h-5 w-5" style={{ color: "var(--risk-orta)" }} />
              <CardTitle className="text-base">Entegre Risk</CardTitle>
            </div>
            <CardDescription>Çevresel Stres Yorumu</CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            Kuraklık ve yangın çıktılarının ortak çevresel stres olarak
            yorumlanması.
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Model Akışı</CardTitle>
          <CardDescription>Kuraklık → Yangın → Entegre</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-[1fr_auto_1fr_auto_1fr] items-center">
            <PipelineCard
              icon={<Droplets className="h-5 w-5" />}
              color="var(--risk-yuksek)"
              title="Kuraklık"
              caption="Havza · Yıllık"
            />
            <ArrowRight className="h-5 w-5 mx-auto text-muted-foreground hidden md:block" />
            <PipelineCard
              icon={<Flame className="h-5 w-5" />}
              color="var(--risk-cok-yuksek)"
              title="Yangın"
              caption="İl · Aylık"
            />
            <ArrowRight className="h-5 w-5 mx-auto text-muted-foreground hidden md:block" />
            <PipelineCard
              icon={<Layers className="h-5 w-5" />}
              color="var(--risk-orta)"
              title="Entegre"
              caption="Çevresel Stres"
            />
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Türkiye Geneli Risk Önizlemesi</CardTitle>
          <CardDescription>
            Örnek görsel önizleme — canlı risk haritası için Harita sayfasını kullanın
          </CardDescription>
        </CardHeader>
        <CardContent>
          <MapPlaceholder height={380} />
        </CardContent>
      </Card>

      <Alert>
        <AlertTriangle className="h-4 w-4" />
        <AlertTitle>Akademik Karar Destek Aracı</AlertTitle>
        <AlertDescription>
          Bu platform akademik bir karar destek aracıdır. Çıktılar resmi acil
          durum uyarısı yerine geçmez.
        </AlertDescription>
      </Alert>

      <div className="flex flex-wrap gap-3">
        <Button asChild>
          <Link to="/kuraklik">Kuraklık Modülüne Git</Link>
        </Button>
        <Button asChild variant="secondary">
          <Link to="/yangin">Yangın Modülüne Git</Link>
        </Button>
      </div>
    </div>
  );
}

function PipelineCard({
  icon,
  color,
  title,
  caption,
}: {
  icon: React.ReactNode;
  color: string;
  title: string;
  caption: string;
}) {
  return (
    <div className="rounded-lg border p-4 bg-card">
      <div
        className="h-9 w-9 rounded-md flex items-center justify-center text-white mb-2"
        style={{ backgroundColor: color }}
      >
        {icon}
      </div>
      <p className="font-semibold text-sm">{title}</p>
      <p className="text-xs text-muted-foreground">{caption}</p>
    </div>
  );
}
