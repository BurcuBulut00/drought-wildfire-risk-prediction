import { createFileRoute } from "@tanstack/react-router";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { FeatureImportancePanel } from "@/components/risk/FeatureImportancePanel";
import { mockFeatureImportance } from "@/lib/mockData";
import { AlertTriangle } from "lucide-react";

export const Route = createFileRoute("/aciklanabilirlik")({
  head: () => ({ meta: [{ title: "Açıklanabilirlik — Entegre Risk" }] }),
  component: Aciklanabilirlik,
});

function Aciklanabilirlik() {
  const drought = mockFeatureImportance("kuraklik");
  const fire = mockFeatureImportance("yangin");

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Model Açıklanabilirliği</h1>
        <p className="text-muted-foreground text-sm mt-1">Model sürücüleri ve karar yolları.</p>
      </header>

      <Alert variant="default" className="border-yellow-200 bg-yellow-50">
        <AlertTriangle className="h-4 w-4 text-yellow-600" />
        <AlertTitle className="text-yellow-900">Prototip Görsel</AlertTitle>
        <AlertDescription className="text-yellow-800">
          Bu bölüm henüz gerçek backend/model akışına bağlı değildir. Gösterilen değerler örnek
          amaçlıdır. Gerçek SHAP açıklamaları ve model güven aralıkları henüz uygulanmamıştır.
        </AlertDescription>
      </Alert>

      <div className="flex flex-wrap gap-2">
        <Button disabled>Mevcut Tahmin İçin Önemli Değişkenler</Button>
        <Button variant="secondary" disabled>
          SHAP Görünümü
        </Button>
        <Button variant="secondary" disabled>
          Bölgeler Arası Karşılaştırma
        </Button>
        <Button variant="secondary" disabled>
          Model Güveni
        </Button>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Kuraklık Modeli — Önemli Değişkenler</CardTitle>
            <CardDescription>Havza · Yıllık</CardDescription>
          </CardHeader>
          <CardContent>
            <FeatureImportancePanel features={drought} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Yangın Modeli — Önemli Değişkenler</CardTitle>
            <CardDescription>İl · Aylık</CardDescription>
          </CardHeader>
          <CardContent>
            <FeatureImportancePanel features={fire} />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Bölgeler Arası Karşılaştırma</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-3">
          {(["Antalya", "Çanakkale", "Adana"] as const).map((il) => (
            <div key={il} className="rounded-lg border p-4">
              <p className="text-sm font-semibold mb-2">{il}</p>
              <FeatureImportancePanel features={fire.slice(0, 4)} />
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Model Güveni</CardTitle>
          <CardDescription>Tahminin istatistiksel güven aralığı</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          <div className="flex justify-between text-sm">
            <span>%82 güven aralığı</span>
            <span className="font-mono tabular-nums">82%</span>
          </div>
          <Progress value={82} />
        </CardContent>
      </Card>
    </div>
  );
}
