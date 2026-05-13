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
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Copy, Check } from "lucide-react";

export const Route = createFileRoute("/disa-aktar")({
  head: () => ({ meta: [{ title: "Veri Dışa Aktarma — Entegre Risk" }] }),
  component: DisaAktar,
});

const CSV_OPTS = [
  "Kuraklık tahminleri",
  "Yangın tahminleri",
  "Önemli değişkenler",
  "Geçmiş seriler",
];

const API_SAMPLE = `GET /api/v1/risk-summary?il=Antalya&ay=Temmuz&yil=2024
Authorization: Bearer <token>

{
  "il": "Antalya",
  "ay": "Temmuz",
  "yangin_olasiligi": 0.78,
  "kuraklik_olasiligi": 0.62,
  "risk_seviyesi": "yuksek"
}`;

function DisaAktar() {
  const [copied, setCopied] = React.useState(false);

  function copy() {
    navigator.clipboard.writeText(API_SAMPLE);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">Veri Dışa Aktarma</h1>
        <p className="text-muted-foreground text-sm mt-1">
          Tahminleri ve geçmiş serileri farklı formatlarda indirin.
        </p>
      </header>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">CSV İndir</CardTitle>
            <CardDescription>İndirmek istediğiniz veri setlerini seçin</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {CSV_OPTS.map((o, i) => (
              <div key={o} className="flex items-center gap-2">
                <Checkbox id={`csv-${i}`} defaultChecked={i < 2} />
                <Label htmlFor={`csv-${i}`} className="text-sm cursor-pointer">
                  {o}
                </Label>
              </div>
            ))}
            <Button className="w-full mt-2">CSV Olarak İndir</Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Rapor İndir (PDF)</CardTitle>
            <CardDescription>Şablon seçerek otomatik rapor üretin</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <Label className="text-xs">Rapor Şablonu</Label>
            <Select defaultValue="il">
              <SelectTrigger><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="il">Tek İl Özeti</SelectItem>
                <SelectItem value="havza">Havza Özeti</SelectItem>
                <SelectItem value="turkiye">Türkiye Geneli</SelectItem>
              </SelectContent>
            </Select>
            <Button className="w-full mt-2">PDF Oluştur</Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Risk Özeti API</CardTitle>
            <CardDescription>Programatik erişim için örnek istek</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <pre className="rounded-md border bg-muted/50 p-3 text-[11px] font-mono overflow-x-auto leading-relaxed">
{API_SAMPLE}
            </pre>
            <Button variant="secondary" className="w-full" onClick={copy}>
              {copied ? (
                <>
                  <Check className="h-4 w-4 mr-2" /> Kopyalandı
                </>
              ) : (
                <>
                  <Copy className="h-4 w-4 mr-2" /> Kopyala
                </>
              )}
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
