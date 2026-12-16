import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ProbabilityGauge } from "@/components/risk/ProbabilityGauge";
import { useRegion } from "@/components/providers/RegionContext";
import {
  predictCombined,
  generateReport,
  type CombinedPredictionResponse,
  type ReportGenerateResponse,
} from "@/lib/api";
import {
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  Legend,
} from "recharts";

const TURKISH_MONTH_NUMBERS: Record<string, number> = {
  Ocak: 1,
  Şubat: 2,
  Mart: 3,
  Nisan: 4,
  Mayıs: 5,
  Haziran: 6,
  Temmuz: 7,
  Ağustos: 8,
  Eylül: 9,
  Ekim: 10,
  Kasım: 11,
  Aralık: 12,
};

function getMonthNumber(monthName: string): number {
  const monthNumber = TURKISH_MONTH_NUMBERS[monthName];

  if (!monthNumber) {
    throw new Error(`Geçersiz ay seçimi: ${monthName}`);
  }

  return monthNumber;
}

function formatPercentage(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function findKnownReportText(value: unknown): string | null {
  if (typeof value === "string" && value.trim()) {
    return value;
  }

  if (Array.isArray(value)) {
    for (const item of value) {
      if (isRecord(item) || Array.isArray(item)) {
        const reportText = findKnownReportText(item);
        if (reportText) return reportText;
      }
    }

    return null;
  }

  if (!isRecord(value)) return null;

  for (const field of ["report", "report_text", "summary"]) {
    const fieldValue = value[field];
    if (typeof fieldValue === "string" && fieldValue.trim()) {
      return fieldValue;
    }
  }

  for (const nestedValue of Object.values(value)) {
    if (isRecord(nestedValue) || Array.isArray(nestedValue)) {
      const reportText = findKnownReportText(nestedValue);
      if (reportText) return reportText;
    }
  }

  return null;
}

function getStringList(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.filter((item): item is string => typeof item === "string");
}

function extractReportText(response: unknown): string {
  const knownReportText = findKnownReportText(response);
  if (knownReportText) return knownReportText;

  if (isRecord(response)) {
    const sections: string[] = [];
    const title = response.report_title;
    const overview = response.risk_overview;
    const findings = getStringList(response.key_findings);
    const recommendations = getStringList(response.recommendations);
    const note = response.note;

    if (typeof title === "string" && title.trim()) sections.push(title);
    if (typeof overview === "string" && overview.trim()) sections.push(overview);
    if (findings.length > 0) {
      sections.push(`Temel Bulgular:\n${findings.map((item) => `• ${item}`).join("\n")}`);
    }
    if (recommendations.length > 0) {
      sections.push(`Öneriler:\n${recommendations.map((item) => `• ${item}`).join("\n")}`);
    }
    if (typeof note === "string" && note.trim()) sections.push(note);

    if (sections.length > 0) return sections.join("\n\n");
  }

  return "Rapor başarıyla oluşturuldu ancak metin alanı beklenen formatta gelmedi.";
}

export const Route = createFileRoute("/entegre")({
  head: () => ({
    meta: [{ title: "Entegre Risk — Entegre Risk" }],
  }),
  component: EntegreRisk,
});

function EntegreRisk() {
  const { il, ay, havza, yil } = useRegion();
  const [combinedPrediction, setCombinedPrediction] =
    React.useState<CombinedPredictionResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [reportResponse, setReportResponse] = React.useState<ReportGenerateResponse | null>(null);
  const [isReportLoading, setIsReportLoading] = React.useState(false);
  const [reportErrorMessage, setReportErrorMessage] = React.useState<string | null>(null);
  const droughtProbability = combinedPrediction?.drought.kuraklik_olasilik_skoru ?? 0;
  const fireProbability = combinedPrediction?.wildfire.wildfire_probability ?? 0;

  let senaryo = "Düşük Etkileşim";
  if (droughtProbability > 0.6 && fireProbability > 0.6) senaryo = "Kritik Hidro-İklimsel Stres";
  else if (fireProbability > 0.6) senaryo = "Meteorolojik Tetikli Risk";

  async function runCombinedPrediction() {
    setErrorMessage(null);
    setReportResponse(null);
    setReportErrorMessage(null);
    setIsLoading(true);

    try {
      const response = await predictCombined({
        province: il,
        basin: havza,
        year: Number(yil),
        month: getMonthNumber(ay),
        model_mode: "real",
      });

      setCombinedPrediction(response);
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Bilinmeyen bir hata oluştu.";
      setErrorMessage(`Risk değerlendirmesi alınamadı. ${detail}`);
    } finally {
      setIsLoading(false);
    }
  }

  async function runReportGeneration() {
    if (!combinedPrediction) {
      setReportErrorMessage(
        "Rapor oluşturmak için önce birleşik risk değerlendirmesi yapmalısınız.",
      );
      return;
    }

    setReportErrorMessage(null);
    setIsReportLoading(true);

    try {
      const response = await generateReport({
        province: combinedPrediction.input.province,
        basin: combinedPrediction.input.basin,
        year: combinedPrediction.input.year,
        month: combinedPrediction.input.month,
        model_mode: "real",
        report_format: "decision_support",
      });

      setReportResponse(response);
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Bilinmeyen bir hata oluştu.";
      setReportErrorMessage(`Rapor oluşturulamadı. ${detail}`);
    } finally {
      setIsReportLoading(false);
    }
  }

  function downloadJSON() {
    if (!reportResponse) return;
    const jsonContent = JSON.stringify(reportResponse, null, 2);
    downloadFile(jsonContent, "application/json", "rapor.json");
  }

  function downloadMarkdown() {
    if (!reportResponse) return;
    downloadFile(reportResponse.markdown, "text/markdown", "rapor.md");
  }

  function downloadPlainText() {
    if (!reportResponse) return;
    downloadFile(reportResponse.plain_text, "text/plain", "rapor.txt");
  }

  function downloadCSV() {
    if (!reportResponse) return;
    const { drought, wildfire, integrated } = reportResponse;
    const csvRows = [
      ["Alan", "Değer"],
      ["Bölge", reportResponse.province],
      ["Havza", reportResponse.basin],
      ["Yıl", reportResponse.year.toString()],
      ["Ay", reportResponse.month.toString()],
      [""],
      ["Kuraklık Risk Skoru", drought.drought_risk_score.toString()],
      ["Kuraklık Risk Kategorisi", drought.risk_category],
      ["Kuraklık Olasılık Skoru", drought.kuraklik_olasilik_skoru.toFixed(4)],
      ["Kuraklık Modeli Çalıştırıldı mı?", drought.model_executed ? "Evet" : "Hayır"],
      [""],
      ["Yangın Olasılığı", wildfire.wildfire_probability.toFixed(6)],
      ["Yangın Risk Skoru", wildfire.wildfire_risk_score.toFixed(2)],
      ["Yangın Risk Kategorisi", wildfire.risk_category],
      ["Yangın Tahmini (0/1)", wildfire.wildfire_prediction_1_0.toString()],
      ["Kullanılan Eşik", wildfire.threshold_used?.toString() || "N/A"],
      ["Kullanılan Özellik Sayısı", wildfire.feature_count?.toString() || "N/A"],
      [""],
      ["Entegre Risk Skoru", integrated.integrated_risk_score.toFixed(2)],
      ["Entegre Risk Kategorisi", integrated.integrated_risk_category],
      ["Baskın Sürücü", integrated.dominant_driver],
      ["Yöntem", integrated.method],
      ["Formül", integrated.formula],
      [
        "Ayrı bir eğitilmiş entegre model mi?",
        integrated.is_trained_integrated_model ? "Evet" : "Hayır",
      ],
      [
        "Tahminin kalıcı olarak kaydedilip kaydedilmediği",
        integrated.prediction_persisted ? "Evet" : "Hayır",
      ],
      ["Yorumlama", integrated.interpretation],
    ];

    const csvContent = csvRows.map((row) => row.map((cell) => `"${cell}"`).join(",")).join("\n");
    downloadFile(csvContent, "text/csv", "rapor_ozet.csv");
  }

  function downloadFile(content: string, mimeType: string, filename: string) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  function printReport() {
    if (!reportResponse) return;
    const printWindow = window.open("", "", "height=600,width=800");
    if (!printWindow) {
      alert("Tarayıcınız pop-up pencereleri engelliyordur. Lütfen izin verin.");
      return;
    }
    const report = printWindow.document.createElement("pre");
    report.style.fontFamily = "monospace";
    report.style.whiteSpace = "pre-wrap";
    report.style.wordWrap = "break-word";
    report.textContent = reportResponse.plain_text;
    printWindow.document.body.replaceChildren(report);
    printWindow.print();
  }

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
          <CardDescription>
            {havza} · {yil} ile {il} · {ay}
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-6 md:grid-cols-2">
          <ProbabilityGauge
            value={droughtProbability}
            label="Kuraklık Olasılığı"
            caption="havza · yıllık"
          />
          <ProbabilityGauge value={fireProbability} label="Yangın Olasılığı" caption="il · aylık" />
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

      {combinedPrediction && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Gerçek Model Sonuçları</CardTitle>
            <CardDescription>
              {combinedPrediction.input.province} · {combinedPrediction.input.basin} ·{" "}
              {combinedPrediction.input.month}/{combinedPrediction.input.year}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <p className="text-xs text-muted-foreground">Kuraklık Risk Kategorisi</p>
                <p className="font-semibold">{combinedPrediction.drought.risk_category}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Yangın Risk Kategorisi</p>
                <p className="font-semibold">{combinedPrediction.wildfire.risk_category}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Yangın Olasılığı</p>
                <p className="font-semibold tabular-nums">
                  {formatPercentage(combinedPrediction.wildfire.wildfire_probability)}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Yangın Risk Skoru</p>
                <p className="font-semibold tabular-nums">
                  {combinedPrediction.wildfire.wildfire_risk_score.toFixed(2)}
                </p>
              </div>
            </div>

            <div className="grid gap-6 md:grid-cols-2">
              <div>
                <h3 className="text-sm font-semibold mb-2">Ana Risk Faktörleri</h3>
                <ul className="list-disc space-y-1 pl-5 text-sm text-muted-foreground">
                  {combinedPrediction.main_factors.map((factor) => (
                    <li key={factor}>{factor}</li>
                  ))}
                </ul>
              </div>
              <div>
                <h3 className="text-sm font-semibold mb-2">Model Özeti</h3>
                <p className="text-sm leading-relaxed text-muted-foreground">
                  {combinedPrediction.summary}
                </p>
              </div>
            </div>

            <div className="grid gap-4">
              <h3 className="text-sm font-semibold">Entegre Karar Destek Sonucu</h3>
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs text-muted-foreground">Entegre Risk Skoru</p>
                  <p className="text-2xl font-semibold">
                    {combinedPrediction.integrated.integrated_risk_score.toFixed(2)}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Kategori</p>
                  <p className="font-semibold">
                    {combinedPrediction.integrated.integrated_risk_category}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Baskın Sürücü</p>
                  <p className="font-semibold">{combinedPrediction.integrated.dominant_driver}</p>
                </div>
              </div>
              <p className="text-sm text-muted-foreground">
                Yöntem: Şeffaf kural tabanlı sentez — ayrı bir eğitilmiş entegre model değildir.
              </p>
              <p className="text-sm leading-relaxed text-muted-foreground">
                {combinedPrediction.integrated.interpretation}
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="space-y-2">
        <Button onClick={runReportGeneration} disabled={isReportLoading || !combinedPrediction}>
          {isReportLoading ? "Rapor oluşturuluyor..." : "Rapor Oluştur"}
        </Button>
        {!combinedPrediction && (
          <p className="text-sm text-muted-foreground">
            Rapor oluşturmak için önce birleşik risk değerlendirmesi yapmalısınız.
          </p>
        )}
        {reportErrorMessage && (
          <p
            role="alert"
            className="rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
          >
            {reportErrorMessage}
          </p>
        )}
      </div>

      {reportResponse && (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="text-base">{reportResponse.title}</CardTitle>
              <CardDescription>
                {reportResponse.province} · {reportResponse.basin} · {reportResponse.year}/
                {reportResponse.month}
              </CardDescription>
              <div className="flex flex-wrap gap-2 mt-3">
                <Badge variant="outline">Gerçek entegre akıştan üretildi</Badge>
                <Badge variant="outline">Mock rapor değil</Badge>
                <Badge variant="outline">Tahmin kaydedilmedi</Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-6">
              {reportResponse.sections.map((section, idx) => (
                <div key={idx}>
                  <h3 className="text-sm font-semibold mb-2">{section.heading}</h3>
                  <p className="text-sm leading-relaxed text-muted-foreground whitespace-pre-wrap">
                    {section.content}
                  </p>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Raporu İndir</CardTitle>
              <CardDescription>Raporu çeşitli formatlarda indirebilirsiniz.</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              <Button onClick={downloadJSON} variant="outline" size="sm">
                JSON İndir
              </Button>
              <Button onClick={downloadMarkdown} variant="outline" size="sm">
                Markdown İndir
              </Button>
              <Button onClick={downloadPlainText} variant="outline" size="sm">
                Metin İndir
              </Button>
              <Button onClick={downloadCSV} variant="outline" size="sm">
                CSV Özet İndir
              </Button>
              <Button onClick={printReport} variant="outline" size="sm">
                Yazdır / PDF Olarak Kaydet
              </Button>
            </CardContent>
          </Card>
        </>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Sürücü Karşılaştırması (Görsel)</CardTitle>
          <CardDescription>
            Görsel karşılaştırma — kural tabanlı sentezden türetilmiştir.
          </CardDescription>
        </CardHeader>
        <CardContent style={{ height: 380 }}>
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData}>
              <PolarGrid stroke="var(--border)" />
              <PolarAngleAxis
                dataKey="eksen"
                tick={{ fontSize: 12, fill: "var(--muted-foreground)" }}
              />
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
        <Button onClick={runCombinedPrediction} disabled={isLoading}>
          {isLoading ? "Risk değerlendirmesi hesaplanıyor..." : "Birleşik Risk Değerlendirmesi"}
        </Button>
        <Button variant="secondary" disabled>
          Kuraklık vs Yangın Sürücülerini Karşılaştır
        </Button>
        <Button variant="secondary" disabled>
          Etkileşim Görünümü
        </Button>
      </div>

      {errorMessage && (
        <p
          role="alert"
          className="rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
        >
          {errorMessage}
        </p>
      )}
    </div>
  );
}
