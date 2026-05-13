import { createFileRoute } from "@tanstack/react-router";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { FeatureImportancePanel } from "@/components/risk/FeatureImportancePanel";
import { mockFeatureImportance } from "@/lib/mockData";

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
        <p className="text-muted-foreground text-sm mt-1">
          SHAP-benzeri yorumlarla modelin temel sürücüleri.
        </p>
      </header>

      <div className="flex flex-wrap gap-2">
        <Button>Mevcut Tahmin İçin Önemli Değişkenler</Button>
        <Button variant="secondary">SHAP Görünümü</Button>
        <Button variant="secondary">Bölgeler Arası Karşılaştırma</Button>
        <Button variant="secondary">Model Güveni</Button>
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
