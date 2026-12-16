import { createFileRoute } from "@tanstack/react-router";
import * as React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { AlertTriangle, CheckCircle } from "lucide-react";
import { getRegions, getYears, generateReport, type ReportGenerateResponse } from "@/lib/api";

export const Route = createFileRoute("/disa-aktar")({
  head: () => ({ meta: [{ title: "Veri Dışa Aktarma — Entegre Risk" }] }),
  component: DisaAktar,
});

function DisaAktar() {
  const [regions, setRegions] = React.useState<Array<{ province: string; basin: string }>>([]);
  const [years, setYears] = React.useState<number[]>([]);
  const [selectedProvince, setSelectedProvince] = React.useState<string>("");
  const [selectedBasin, setSelectedBasin] = React.useState<string>("");
  const [selectedYear, setSelectedYear] = React.useState<string>("");
  const [selectedMonth, setSelectedMonth] = React.useState<string>("6");
  const [reportResponse, setReportResponse] = React.useState<ReportGenerateResponse | null>(null);
  const [isLoading, setIsLoading] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);

  React.useEffect(() => {
    async function loadData() {
      try {
        const regionsData = await getRegions();
        setRegions(regionsData);
        const yearsResponse = await getYears();
        setYears(yearsResponse.years);
        if (regionsData.length > 0) {
          setSelectedProvince(regionsData[0].province);
          setSelectedBasin(regionsData[0].basin);
        }
        if (yearsResponse.years.length > 0) {
          setSelectedYear(yearsResponse.years[0].toString());
        }
      } catch (error) {
        console.error("Veri yüklenirken hata:", error);
      }
    }
    loadData();
  }, []);

  const distinctProvinces = Array.from(new Map(regions.map((r) => [r.province, r])).values()).map(
    (r) => r.province,
  );

  const basinsForProvince = regions
    .filter((r) => r.province === selectedProvince)
    .map((r) => r.basin);

  async function generateAndExportReport() {
    if (!selectedProvince || !selectedYear) {
      setErrorMessage("Lütfen bölge ve yıl seçiniz.");
      return;
    }

    setErrorMessage(null);
    setIsLoading(true);

    try {
      const response = await generateReport({
        province: selectedProvince,
        basin: selectedBasin || "",
        year: parseInt(selectedYear),
        month: parseInt(selectedMonth),
        model_mode: "real",
        report_format: "decision_support",
      });

      setReportResponse(response);
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Bilinmeyen bir hata oluştu.";
      setErrorMessage(`Rapor oluşturulamadı: ${detail}`);
    } finally {
      setIsLoading(false);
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

  function downloadCSV() {
    if (!reportResponse) return;
    const { drought, wildfire, integrated } = reportResponse;
    const csvRows = [
      ["Alan", "Değer"],
      ["Bölge", reportResponse.province],
      ["Havza", reportResponse.basin],
      ["Yıl", reportResponse.year.toString()],
      ["Ay", reportResponse.month.toString()],
      ["Oluşturma Zamanı", reportResponse.generated_at],
      [""],
      ["Kuraklık Risk Skoru", drought.drought_risk_score.toString()],
      ["Kuraklık Risk Kategorisi", drought.risk_category],
      ["Kuraklık Olasılık Skoru", drought.kuraklik_olasilik_skoru.toFixed(4)],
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

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-semibold tracking-tight">
          Veri Dışa Aktarma ve Rapor Oluşturma
        </h1>
        <p className="text-muted-foreground text-sm mt-1">
          Gerçek entegre kuraklık ve yangın risk raporu oluşturun ve çeşitli formatlarda indirin.
        </p>
      </header>

      <Alert variant="default" className="bg-green-50 border-green-200">
        <CheckCircle className="h-4 w-4 text-green-600" />
        <AlertTitle className="text-green-900">B18 Aşaması Aktif</AlertTitle>
        <AlertDescription className="text-green-800">
          Bu sayfa artık gerçek entegre risk akışına bağlıdır. Rapor ve dışa aktarma fonksiyonları
          aktiftir.
        </AlertDescription>
      </Alert>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Rapor Parametreleri</CardTitle>
          <CardDescription>Rapor oluşturmak istediğiniz bölge, yıl ve ayı seçiniz.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-4">
            <div>
              <label htmlFor="province" className="text-sm font-medium">
                İl
              </label>
              <Select value={selectedProvince} onValueChange={setSelectedProvince}>
                <SelectTrigger id="province">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {distinctProvinces.map((prov) => (
                    <SelectItem key={prov} value={prov}>
                      {prov}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <label htmlFor="basin" className="text-sm font-medium">
                Havza
              </label>
              <Select value={selectedBasin} onValueChange={setSelectedBasin}>
                <SelectTrigger id="basin">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {basinsForProvince.map((basin) => (
                    <SelectItem key={basin} value={basin}>
                      {basin}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <label htmlFor="year" className="text-sm font-medium">
                Yıl
              </label>
              <Select value={selectedYear} onValueChange={setSelectedYear}>
                <SelectTrigger id="year">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {years.map((year) => (
                    <SelectItem key={year} value={year.toString()}>
                      {year}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div>
              <label htmlFor="month" className="text-sm font-medium">
                Ay
              </label>
              <Select value={selectedMonth} onValueChange={setSelectedMonth}>
                <SelectTrigger id="month">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {[
                    { value: "1", label: "Ocak" },
                    { value: "2", label: "Şubat" },
                    { value: "3", label: "Mart" },
                    { value: "4", label: "Nisan" },
                    { value: "5", label: "Mayıs" },
                    { value: "6", label: "Haziran" },
                    { value: "7", label: "Temmuz" },
                    { value: "8", label: "Ağustos" },
                    { value: "9", label: "Eylül" },
                    { value: "10", label: "Ekim" },
                    { value: "11", label: "Kasım" },
                    { value: "12", label: "Aralık" },
                  ].map(({ value, label }) => (
                    <SelectItem key={value} value={value}>
                      {label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <Button onClick={generateAndExportReport} disabled={isLoading} className="w-full">
            {isLoading ? "Rapor oluşturuluyor..." : "Rapor Oluştur"}
          </Button>

          {errorMessage && (
            <p
              role="alert"
              className="rounded-md border border-destructive/40 bg-destructive/10 px-4 py-3 text-sm text-destructive"
            >
              {errorMessage}
            </p>
          )}
        </CardContent>
      </Card>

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
              <Button onClick={downloadCSV} variant="outline" size="sm">
                CSV Özet İndir
              </Button>
              <Button onClick={printReport} variant="outline" size="sm">
                Yazdır / PDF Olarak Kaydet
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">API Referansı</CardTitle>
              <CardDescription>Programatik erişim için kullanılan endpoint</CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="rounded-md border bg-muted/50 p-3 text-xs font-mono leading-relaxed text-muted-foreground">
                <div>POST /report/generate</div>
                <div className="mt-2 text-muted-foreground text-xs">
                  Bu endpoint gerçek entegre risk akışını kullanarak karar destek raporu üretir.
                </div>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
