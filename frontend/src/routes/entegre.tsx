import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ProbabilityGauge } from "@/components/risk/ProbabilityGauge";
import { useRegion } from "@/components/providers/RegionContext";
import { mockDroughtPrediction, mockFirePrediction } from "@/lib/mockData";
import { generateReport, predictCombined, type CombinedPredictionResponse } from "@/lib/api";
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
  const [reportText, setReportText] = React.useState<string | null>(null);
  const [isReportLoading, setIsReportLoading] = React.useState(false);
  const [reportErrorMessage, setReportErrorMessage] = React.useState<string | null>(null);
  const drought = mockDroughtPrediction(havza, yil);
  const fire = mockFirePrediction(il, ay, "Fire_Occurrence_1_0");
  const droughtProbability = combinedPrediction?.drought.risk_score ?? drought.probability;
  const fireProbability =
    combinedPrediction?.wildfire.fire_occurrence_probability ?? fire.probability;

  let senaryo = "Düşük Etkileşim";
  if (droughtProbability > 0.6 && fireProbability > 0.6) senaryo = "Kritik Hidro-İklimsel Stres";
  else if (fireProbability > 0.6) senaryo = "Meteorolojik Tetikli Risk";

  async function runCombinedPrediction() {
    setErrorMessage(null);
    setReportText(null);
    setReportErrorMessage(null);
    setIsLoading(true);

    try {
      const response = await predictCombined({
        province: il,
        basin: havza,
        year: Number(yil),
        month: getMonthNumber(ay),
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
    if (!combinedPrediction) return;

    setReportErrorMessage(null);
    setIsReportLoading(true);

    try {
      const response = await generateReport({
        province: il,
        basin: havza,
        year: Number(yil),
        month: getMonthNumber(ay),
        prediction_result: combinedPrediction,
      });

      setReportText(extractReportText(response));
    } catch {
      setReportErrorMessage(
        "Rapor oluşturulurken bir hata oluştu. Lütfen backend servisinin çalıştığından emin olun.",
      );
    } finally {
      setIsReportLoading(false);
    }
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
            <CardTitle className="text-base">Backend Model Sonuçları</CardTitle>
            <CardDescription>
              {combinedPrediction.input.province} · {combinedPrediction.input.basin} ·{" "}
              {combinedPrediction.input.month}/{combinedPrediction.input.year}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <p className="text-xs text-muted-foreground">Kuraklık Risk Seviyesi</p>
                <p className="font-semibold">{combinedPrediction.drought.risk_label}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Yangın Risk Seviyesi</p>
                <p className="font-semibold">{combinedPrediction.wildfire.risk_level}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Büyük Yangın Olasılığı</p>
                <p className="font-semibold tabular-nums">
                  {formatPercentage(combinedPrediction.wildfire.large_fire_probability)}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Yanmış Alan Rejimi</p>
                <p className="font-semibold">{combinedPrediction.wildfire.burned_area_regime}</p>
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

      {reportText && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Karar Destek Raporu</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="whitespace-pre-line text-sm leading-relaxed text-muted-foreground">
              {reportText}
            </p>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Sürücü Karşılaştırması</CardTitle>
          <CardDescription>Kuraklık vs Yangın — temel değişken eksenlerinde</CardDescription>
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
        <Button variant="secondary">Kuraklık vs Yangın Sürücülerini Karşılaştır</Button>
        <Button variant="secondary">Etkileşim Görünümü</Button>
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
