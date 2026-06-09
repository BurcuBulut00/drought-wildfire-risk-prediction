import { createFileRoute } from "@tanstack/react-router";
import { AlertCircle, CheckCircle2, Layers, Loader2, MapPinned } from "lucide-react";
import * as React from "react";
import { MapPlaceholder } from "@/components/risk/MapPlaceholder";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  ApiError,
  DEFAULT_WILDFIRE_MODEL_MODE,
  getWildfireAvailability,
  predictWildfireMap,
  type WildfireAvailabilityResponse,
  type WildfireMapResponse,
  type WildfireModelMode,
} from "@/lib/api";
import { RISK_COLORS } from "@/lib/riskColors";
import { RISK_LABELS, type RiskLevel } from "@/lib/mockData";

export const Route = createFileRoute("/harita")({
  head: () => ({ meta: [{ title: "Harita — Entegre Risk" }] }),
  component: Harita,
});

const MONTH_NAMES = [
  "Ocak",
  "Şubat",
  "Mart",
  "Nisan",
  "Mayıs",
  "Haziran",
  "Temmuz",
  "Ağustos",
  "Eylül",
  "Ekim",
  "Kasım",
  "Aralık",
];

const MAP_LAYERS = [
  { label: "Yangın Katmanı (İl)", enabled: true },
  { label: "Kuraklık Katmanı (Havza)", enabled: false },
  { label: "Arazi Örtüsü", enabled: false },
  { label: "Geçmiş Yangınlar", enabled: false },
  { label: "WUI Bölgeleri", enabled: false },
  { label: "NDVI", enabled: false },
];

function chooseAvailableValue(values: number[], preferred: number): number {
  if (values.includes(preferred)) return preferred;
  return values[0] ?? preferred;
}

function getMapErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return "Backend ile iletişim kurulamadı. Bağlantıyı kontrol edip tekrar deneyin.";
  }

  switch (error.status) {
    case 403:
      return "Gerçek yangın modeli backend yapılandırmasında kapalı. Demo için WILDFIRE_REAL_INFERENCE_ENABLED=true olmalı.";
    case 404:
      return "Seçilen yıl ve ay için harita verisi bulunamadı.";
    case 422:
      return "Girilen yıl, ay veya model modu geçersiz.";
    case 502:
      return "Backend model veya veri kaynağına erişirken sorun oluştu.";
    case 500:
      return "Beklenmeyen bir backend hatası oluştu.";
    default:
      return "Yangın risk haritası yüklenemedi. Lütfen tekrar deneyin.";
  }
}

function Harita() {
  const now = React.useMemo(() => new Date(), []);
  const [year, setYear] = React.useState(now.getFullYear());
  const [month, setMonth] = React.useState(now.getMonth() + 1);
  const [modelMode, setModelMode] = React.useState<WildfireModelMode>(DEFAULT_WILDFIRE_MODEL_MODE);
  const [includeUnavailable, setIncludeUnavailable] = React.useState(true);
  const [availability, setAvailability] = React.useState<WildfireAvailabilityResponse | null>(null);
  const [mapResponse, setMapResponse] = React.useState<WildfireMapResponse | null>(null);
  const [availabilityWarning, setAvailabilityWarning] = React.useState<string | null>(null);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [technicalError, setTechnicalError] = React.useState<string | null>(null);
  const [isLoading, setIsLoading] = React.useState(false);

  const loadMap = React.useCallback(
    async (
      selectedYear: number,
      selectedMonth: number,
      selectedModelMode: WildfireModelMode,
      showUnavailable: boolean,
    ) => {
      setIsLoading(true);
      setErrorMessage(null);
      setTechnicalError(null);

      try {
        const response = await predictWildfireMap({
          year: selectedYear,
          month: selectedMonth,
          include_unavailable: showUnavailable,
          model_mode: selectedModelMode,
        });
        setMapResponse(response);
      } catch (error) {
        setMapResponse(null);
        setErrorMessage(getMapErrorMessage(error));
        if (import.meta.env.DEV && error instanceof Error) {
          setTechnicalError(error.message);
        }
      } finally {
        setIsLoading(false);
      }
    },
    [],
  );

  React.useEffect(() => {
    let active = true;

    async function initializeMap() {
      try {
        const response = await getWildfireAvailability();
        if (!active) return;

        setAvailability(response);
        const selectedYear = chooseAvailableValue(response.available_years, now.getFullYear());
        const months = response.available_months_by_year[String(selectedYear)] ?? [];
        const selectedMonth = chooseAvailableValue(months, now.getMonth() + 1);

        setYear(selectedYear);
        setMonth(selectedMonth);
        setAvailabilityWarning(null);
        await loadMap(selectedYear, selectedMonth, DEFAULT_WILDFIRE_MODEL_MODE, true);
      } catch (error) {
        if (!active) return;
        setAvailabilityWarning(
          "Kullanılabilir yıl ve ay bilgileri yüklenemedi. Filtreleri elle girerek haritayı güncelleyebilirsiniz.",
        );
        if (import.meta.env.DEV && error instanceof Error) {
          setTechnicalError(error.message);
        }
      }
    }

    void initializeMap();
    return () => {
      active = false;
    };
  }, [loadMap, now]);

  const availableMonths = availability?.available_months_by_year[String(year)] ?? [];

  function handleYearChange(nextYear: number) {
    setYear(nextYear);
    const months = availability?.available_months_by_year[String(nextYear)] ?? [];
    if (months.length > 0 && !months.includes(month)) {
      setMonth(chooseAvailableValue(months, now.getMonth() + 1));
    }
  }

  function updateMap(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void loadMap(year, month, modelMode, includeUnavailable);
  }

  return (
    <div className="space-y-6">
      <header>
        <div className="flex items-center gap-2">
          <MapPinned className="h-6 w-6 text-orange-600" aria-hidden="true" />
          <h1 className="text-2xl font-semibold tracking-tight">Türkiye Yangın Risk Haritası</h1>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Backend model çıktılarından üretilen il düzeyindeki aylık risk dağılımını inceleyin.
        </p>
      </header>

      {availabilityWarning && (
        <Alert>
          <AlertCircle aria-hidden="true" />
          <AlertTitle>Kullanılabilirlik bilgisi alınamadı</AlertTitle>
          <AlertDescription>{availabilityWarning}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Harita Filtreleri</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="flex flex-wrap items-end gap-3" onSubmit={updateMap}>
            <div className="min-w-36 flex-1 space-y-2">
              <Label htmlFor="map-year">Yıl</Label>
              {availability?.available_years.length ? (
                <Select
                  value={String(year)}
                  onValueChange={(value) => handleYearChange(Number(value))}
                >
                  <SelectTrigger id="map-year">
                    <SelectValue placeholder="Yıl seçiniz" />
                  </SelectTrigger>
                  <SelectContent>
                    {availability.available_years.map((availableYear) => (
                      <SelectItem key={availableYear} value={String(availableYear)}>
                        {availableYear}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              ) : (
                <Input
                  id="map-year"
                  type="number"
                  min={2000}
                  max={2100}
                  value={year}
                  onChange={(event) => setYear(Number(event.target.value))}
                />
              )}
            </div>

            <div className="min-w-36 flex-1 space-y-2">
              <Label htmlFor="map-month">Ay</Label>
              {availableMonths.length > 0 ? (
                <Select value={String(month)} onValueChange={(value) => setMonth(Number(value))}>
                  <SelectTrigger id="map-month">
                    <SelectValue placeholder="Ay seçiniz" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableMonths.map((availableMonth) => (
                      <SelectItem key={availableMonth} value={String(availableMonth)}>
                        {MONTH_NAMES[availableMonth - 1] ?? availableMonth}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              ) : (
                <Input
                  id="map-month"
                  type="number"
                  min={1}
                  max={12}
                  value={month}
                  onChange={(event) => setMonth(Number(event.target.value))}
                />
              )}
            </div>

            <div className="min-w-44 flex-1 space-y-2">
              <Label htmlFor="map-model-mode">Model modu</Label>
              <Select
                value={modelMode}
                onValueChange={(value) => setModelMode(value as WildfireModelMode)}
              >
                <SelectTrigger id="map-model-mode">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="real">Gerçek model</SelectItem>
                  <SelectItem value="mock">Mock test modu</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <Button type="submit" disabled={isLoading}>
              {isLoading ? (
                <Loader2 className="animate-spin" aria-hidden="true" />
              ) : (
                <Layers aria-hidden="true" />
              )}
              {isLoading ? "Harita hazırlanıyor..." : "Haritayı Güncelle"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {errorMessage && (
        <Alert variant="destructive">
          <AlertCircle aria-hidden="true" />
          <AlertTitle>Harita yüklenemedi</AlertTitle>
          <AlertDescription>
            <p>{errorMessage}</p>
            {technicalError && (
              <details className="mt-2 text-xs">
                <summary>Teknik ayrıntı</summary>
                <p className="mt-1 break-words">{technicalError}</p>
              </details>
            )}
          </AlertDescription>
        </Alert>
      )}

      {mapResponse && (
        <Alert variant={mapResponse.is_real_model_output ? "default" : "destructive"}>
          {mapResponse.is_real_model_output ? (
            <CheckCircle2 aria-hidden="true" />
          ) : (
            <AlertCircle aria-hidden="true" />
          )}
          <AlertTitle>
            {mapResponse.is_real_model_output
              ? "Gerçek model harita çıktısı"
              : "Mock harita uyarısı"}
          </AlertTitle>
          <AlertDescription>
            {mapResponse.is_real_model_output
              ? `${mapResponse.point_count} il gerçek model çıktısıyla haritada gösteriliyor.`
              : "Bu haritadaki noktalar mock çıktıdır; gerçek model sonucu değildir."}
          </AlertDescription>
        </Alert>
      )}

      <div className="grid gap-4 lg:grid-cols-[260px_1fr_240px]">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Katmanlar</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-3">
              {MAP_LAYERS.map((layer, index) => (
                <div key={layer.label} className="flex items-start gap-2">
                  <Checkbox
                    id={`layer-${index}`}
                    checked={layer.enabled}
                    disabled={!layer.enabled}
                  />
                  <Label htmlFor={`layer-${index}`} className="cursor-pointer text-xs leading-4">
                    {layer.label}
                    {!layer.enabled && (
                      <span className="block text-[10px] text-muted-foreground">
                        Bu sürümde aktif değil
                      </span>
                    )}
                  </Label>
                </div>
              ))}
            </div>

            <div className="border-t pt-4">
              <p className="text-xs font-medium">Aktif model hedefi</p>
              <Badge variant="outline" className="mt-2 font-mono text-[10px]">
                Fire_Occurrence_1_0
              </Badge>
              <p className="mt-2 text-[11px] text-muted-foreground">
                Diğer yangın hedefleri mevcut gerçek model artifactında desteklenmiyor.
              </p>
            </div>

            <div className="flex items-start gap-2 border-t pt-4">
              <Checkbox
                id="include-unavailable"
                checked={includeUnavailable}
                onCheckedChange={(checked) => setIncludeUnavailable(checked === true)}
              />
              <Label htmlFor="include-unavailable" className="cursor-pointer text-xs leading-4">
                Haritada gösterilemeyen illerin ayrıntılarını getir
              </Label>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="relative pt-6">
            <MapPlaceholder height={540} points={mapResponse?.points ?? []} />
            {isLoading && (
              <div className="absolute inset-6 flex items-center justify-center rounded-lg bg-background/70 backdrop-blur-[1px]">
                <div className="flex items-center gap-2 rounded-md border bg-card px-4 py-3 text-sm shadow">
                  <Loader2 className="animate-spin" aria-hidden="true" />
                  Risk noktaları hazırlanıyor...
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Lejant ve Durum</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              {(["dusuk", "orta", "yuksek", "cok-yuksek"] as RiskLevel[]).map((level) => (
                <div key={level} className="flex items-center gap-2">
                  <span
                    className="h-4 w-4 rounded"
                    style={{ backgroundColor: RISK_COLORS[level] }}
                    aria-hidden="true"
                  />
                  <span className="text-xs">{RISK_LABELS[level]}</span>
                </div>
              ))}
            </div>

            <div className="space-y-2 border-t pt-4 text-xs">
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">Nokta sayısı</span>
                <strong>{mapResponse?.point_count ?? 0}</strong>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">Gösterilemeyen il</span>
                <strong>{mapResponse?.skipped_count ?? 0}</strong>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">Model modu</span>
                <strong>{mapResponse?.model_mode ?? modelMode}</strong>
              </div>
              <div className="flex justify-between gap-2">
                <span className="text-muted-foreground">Kaydedildi</span>
                <strong>{mapResponse?.prediction_persisted ? "Evet" : "Hayır"}</strong>
              </div>
            </div>

            {mapResponse && mapResponse.skipped_count > 0 && (
              <div className="space-y-2 border-t pt-4">
                <p className="text-xs font-medium">
                  Haritada gösterilemeyen il sayısı: {mapResponse.skipped_count}
                </p>
                {mapResponse.skipped.length > 0 ? (
                  <ul className="space-y-1 text-[11px] text-muted-foreground">
                    {mapResponse.skipped.map((item) => (
                      <li key={`${item.il}-${item.reason}`}>
                        <strong className="text-foreground">{item.il}:</strong> {item.reason}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[11px] text-muted-foreground">
                    Ayrıntıları görmek için sol paneldeki seçeneği açıp haritayı güncelleyin.
                  </p>
                )}
              </div>
            )}

            <p className="border-t pt-4 text-[11px] text-muted-foreground">
              Renkler risk kategorisinden, kategori tanınamazsa risk skorundan hesaplanır.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
