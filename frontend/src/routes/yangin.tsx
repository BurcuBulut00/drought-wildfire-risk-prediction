import { createFileRoute } from "@tanstack/react-router";
import { AlertCircle, CheckCircle2, Flame, Loader2, LocateFixed, MapPin } from "lucide-react";
import * as React from "react";
import { ProbabilityGauge } from "@/components/risk/ProbabilityGauge";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  ApiError,
  DEFAULT_WILDFIRE_MODEL_MODE,
  getWildfireAvailability,
  predictWildfireByAddress,
  predictWildfireByLocation,
  predictWildfireByProvince,
  type WildfireAvailabilityResponse,
  type WildfireModelMode,
  type WildfireNext3MonthsResponse,
} from "@/lib/api";

export const Route = createFileRoute("/yangin")({
  head: () => ({
    meta: [{ title: "Yangın Riski — Entegre Risk" }],
  }),
  component: YanginRiski,
});

type LocationInputMode = "province" | "address" | "coordinates";

interface ResolvedLocationSummary {
  title: string;
  description: string;
}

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

function choosePreferredValue(values: number[], preferred: number): number {
  if (values.includes(preferred)) return preferred;
  return values.at(-1) ?? preferred;
}

function getPredictionErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return "Backend ile iletişim kurulamadı. Bağlantıyı kontrol edip tekrar deneyin.";
  }

  switch (error.status) {
    case 403:
      return "Gerçek yangın modeli backend yapılandırmasında kapalı. Demo için WILDFIRE_REAL_INFERENCE_ENABLED=true olmalı.";
    case 404:
      return "Seçilen yıl, ay veya konum için yangın verisi bulunamadı.";
    case 422:
      return "Girilen bilgiler geçersiz. Lütfen yıl, ay ve konum alanlarını kontrol edin.";
    case 502:
      return "Backend model veya veri kaynağına erişirken sorun oluştu.";
    case 500:
      return "Beklenmeyen bir backend hatası oluştu.";
    default:
      return "Yangın riski tahmini alınamadı. Lütfen tekrar deneyin.";
  }
}

function monthLabel(year: number, month: number): string {
  return `${MONTH_NAMES[month - 1] ?? month} ${year}`;
}

function YanginRiski() {
  const [inputMode, setInputMode] = React.useState<LocationInputMode>("province");
  const [province, setProvince] = React.useState("Antalya");
  const [address, setAddress] = React.useState("Antalya Konyaaltı Gürsu Mahallesi");
  const [latitude, setLatitude] = React.useState("36.8841");
  const [longitude, setLongitude] = React.useState("30.7056");
  const [year, setYear] = React.useState(2026);
  const [month, setMonth] = React.useState(6);
  const [modelMode, setModelMode] = React.useState<WildfireModelMode>(DEFAULT_WILDFIRE_MODEL_MODE);

  const [availability, setAvailability] = React.useState<WildfireAvailabilityResponse | null>(null);
  const [yearAvailability, setYearAvailability] =
    React.useState<WildfireAvailabilityResponse | null>(null);
  const [availabilityLoading, setAvailabilityLoading] = React.useState(true);
  const [availabilityWarning, setAvailabilityWarning] = React.useState<string | null>(null);

  const [prediction, setPrediction] = React.useState<WildfireNext3MonthsResponse | null>(null);
  const [resolvedLocation, setResolvedLocation] = React.useState<ResolvedLocationSummary | null>(
    null,
  );
  const [isLoading, setIsLoading] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [technicalError, setTechnicalError] = React.useState<string | null>(null);
  const [geolocationLoading, setGeolocationLoading] = React.useState(false);
  const [geolocationMessage, setGeolocationMessage] = React.useState<string | null>(null);

  React.useEffect(() => {
    let active = true;

    async function loadAvailability() {
      setAvailabilityLoading(true);
      try {
        const response = await getWildfireAvailability();
        if (!active) return;

        setAvailability(response);
        const preferredYear = choosePreferredValue(response.available_years, 2026);
        const availableMonths = response.available_months_by_year[String(preferredYear)] ?? [];
        setYear(preferredYear);
        setMonth(choosePreferredValue(availableMonths, 6));
        setAvailabilityWarning(null);
      } catch (error) {
        if (!active) return;
        setAvailabilityWarning(
          "Kullanılabilir dönemler yüklenemedi. Alanları elle girerek tahmin isteği gönderebilirsiniz.",
        );
        if (import.meta.env.DEV && error instanceof Error) {
          setTechnicalError(error.message);
        }
      } finally {
        if (active) setAvailabilityLoading(false);
      }
    }

    void loadAvailability();
    return () => {
      active = false;
    };
  }, []);

  React.useEffect(() => {
    if (!availability?.available_years.includes(year)) return;

    let active = true;
    async function loadYearAvailability() {
      try {
        const response = await getWildfireAvailability(year);
        if (!active) return;

        setYearAvailability(response);
        const availableProvinces = response.cities.map((city) => city.il);
        setProvince((currentProvince) => {
          if (availableProvinces.length === 0 || availableProvinces.includes(currentProvince)) {
            return currentProvince;
          }
          return availableProvinces.includes("Antalya") ? "Antalya" : availableProvinces[0];
        });
      } catch (error) {
        if (!active) return;
        setYearAvailability(null);
        setAvailabilityWarning(
          "İl listesi yüklenemedi. İl adını elle girerek devam edebilirsiniz.",
        );
        if (import.meta.env.DEV && error instanceof Error) {
          setTechnicalError(error.message);
        }
      }
    }

    void loadYearAvailability();
    return () => {
      active = false;
    };
  }, [availability, year]);

  const availableMonths = availability?.available_months_by_year[String(year)] ?? [];
  const availableProvinces = yearAvailability?.cities ?? [];

  function handleYearChange(nextYear: number) {
    setYear(nextYear);
    const months = availability?.available_months_by_year[String(nextYear)] ?? [];
    if (months.length > 0 && !months.includes(month)) {
      setMonth(choosePreferredValue(months, 6));
    }
  }

  function useCurrentLocation() {
    setGeolocationMessage(null);
    if (!navigator.geolocation) {
      setGeolocationMessage("Tarayıcınız konum özelliğini desteklemiyor.");
      return;
    }

    setGeolocationLoading(true);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setLatitude(position.coords.latitude.toFixed(6));
        setLongitude(position.coords.longitude.toFixed(6));
        setGeolocationMessage("Konum alındı. Koordinatlar yalnızca tahmin isteğinde kullanılacak.");
        setGeolocationLoading(false);
      },
      (error) => {
        const denied = error.code === error.PERMISSION_DENIED;
        setGeolocationMessage(
          denied
            ? "Konum izni verilmedi. Koordinatları elle girebilirsiniz."
            : "Konum alınamadı. Koordinatları elle girerek devam edin.",
        );
        setGeolocationLoading(false);
      },
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 60000 },
    );
  }

  async function runPrediction(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);
    setTechnicalError(null);
    setPrediction(null);
    setResolvedLocation(null);

    if (!Number.isInteger(year) || !Number.isInteger(month) || month < 1 || month > 12) {
      setErrorMessage("Lütfen geçerli bir yıl ve ay seçin.");
      return;
    }

    setIsLoading(true);
    try {
      if (inputMode === "province") {
        if (!province.trim()) {
          setErrorMessage("Lütfen bir il seçin veya il adını girin.");
          return;
        }

        const response = await predictWildfireByProvince({
          il: province.trim(),
          start_year: year,
          start_month: month,
          model_mode: modelMode,
        });
        setPrediction(response);
        setResolvedLocation({
          title: response.il,
          description: "Tahmin seçilen il için il-aylık çözünürlükte hazırlandı.",
        });
      } else if (inputMode === "address") {
        if (!address.trim()) {
          setErrorMessage("Lütfen il adı içeren bir adres girin.");
          return;
        }

        const response = await predictWildfireByAddress({
          address: address.trim(),
          start_year: year,
          start_month: month,
          model_mode: modelMode,
        });
        setPrediction(response.prediction);
        setResolvedLocation({
          title: response.resolved_location.resolved_il,
          description: response.resolved_location.warning,
        });
      } else {
        const parsedLatitude = Number(latitude);
        const parsedLongitude = Number(longitude);
        const coordinatesValid =
          Number.isFinite(parsedLatitude) &&
          Number.isFinite(parsedLongitude) &&
          parsedLatitude >= -90 &&
          parsedLatitude <= 90 &&
          parsedLongitude >= -180 &&
          parsedLongitude <= 180;

        if (!coordinatesValid) {
          setErrorMessage("Enlem -90 ile 90, boylam -180 ile 180 arasında olmalı.");
          return;
        }

        const response = await predictWildfireByLocation({
          latitude: parsedLatitude,
          longitude: parsedLongitude,
          start_year: year,
          start_month: month,
          model_mode: modelMode,
        });
        setPrediction(response.prediction);
        setResolvedLocation({
          title: response.resolved_location.resolved_il,
          description: `En yakın il merkezi ${response.resolved_location.distance_km.toFixed(
            2,
          )} km uzaklıkta çözümlendi.`,
        });
      }
    } catch (error) {
      setErrorMessage(getPredictionErrorMessage(error));
      if (import.meta.env.DEV && error instanceof Error) {
        setTechnicalError(error.message);
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <div className="flex items-center gap-2">
          <Flame className="h-6 w-6 text-orange-600" aria-hidden="true" />
          <h1 className="text-2xl font-semibold tracking-tight">Yangın Riski Tahmini</h1>
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          İl, adres veya koordinat ile üç aylık orman yangını riski tahmini alın.
        </p>
      </header>

      {availabilityWarning && (
        <Alert>
          <AlertCircle aria-hidden="true" />
          <AlertTitle>Kullanılabilirlik bilgisi sınırlı</AlertTitle>
          <AlertDescription>{availabilityWarning}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Tahmin Girdileri</CardTitle>
          <CardDescription>
            Demo modu varsayılan olarak gerçek modeli ister. Backend gerçek çıkarımı kapalıysa istek
            mock moda çevrilmez.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-5" onSubmit={runPrediction}>
            <Tabs
              value={inputMode}
              onValueChange={(value) => setInputMode(value as LocationInputMode)}
            >
              <TabsList className="grid h-auto w-full grid-cols-3">
                <TabsTrigger value="province">İl</TabsTrigger>
                <TabsTrigger value="address">Adres</TabsTrigger>
                <TabsTrigger value="coordinates">Koordinat</TabsTrigger>
              </TabsList>

              <TabsContent value="province" className="pt-3">
                <div className="space-y-2">
                  <Label htmlFor="province">İl</Label>
                  {availableProvinces.length > 0 ? (
                    <Select value={province} onValueChange={setProvince}>
                      <SelectTrigger id="province">
                        <SelectValue placeholder="İl seçiniz" />
                      </SelectTrigger>
                      <SelectContent>
                        {availableProvinces.map((city) => (
                          <SelectItem key={city.il} value={city.il}>
                            {city.il}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  ) : (
                    <Input
                      id="province"
                      value={province}
                      onChange={(event) => setProvince(event.target.value)}
                      placeholder="Antalya"
                    />
                  )}
                </div>
              </TabsContent>

              <TabsContent value="address" className="pt-3">
                <div className="space-y-2">
                  <Label htmlFor="address">Adres</Label>
                  <Input
                    id="address"
                    value={address}
                    maxLength={300}
                    onChange={(event) => setAddress(event.target.value)}
                    placeholder="Antalya Konyaaltı Gürsu Mahallesi"
                  />
                  <p className="text-xs text-muted-foreground">
                    Adres il düzeyinde çözümlenir; tam adres koordinatı hesaplanmaz.
                  </p>
                </div>
              </TabsContent>

              <TabsContent value="coordinates" className="pt-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="latitude">Enlem</Label>
                    <Input
                      id="latitude"
                      type="number"
                      min={-90}
                      max={90}
                      step="any"
                      value={latitude}
                      onChange={(event) => setLatitude(event.target.value)}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="longitude">Boylam</Label>
                    <Input
                      id="longitude"
                      type="number"
                      min={-180}
                      max={180}
                      step="any"
                      value={longitude}
                      onChange={(event) => setLongitude(event.target.value)}
                    />
                  </div>
                </div>
                <div className="mt-3 flex flex-wrap items-center gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={useCurrentLocation}
                    disabled={geolocationLoading}
                  >
                    {geolocationLoading ? (
                      <Loader2 className="animate-spin" aria-hidden="true" />
                    ) : (
                      <LocateFixed aria-hidden="true" />
                    )}
                    Mevcut Konumumu Kullan
                  </Button>
                  {geolocationMessage && (
                    <p className="text-xs text-muted-foreground">{geolocationMessage}</p>
                  )}
                </div>
              </TabsContent>
            </Tabs>

            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-2">
                <Label htmlFor="year">Başlangıç yılı</Label>
                {availability?.available_years.length ? (
                  <Select
                    value={String(year)}
                    onValueChange={(value) => handleYearChange(Number(value))}
                  >
                    <SelectTrigger id="year">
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
                    id="year"
                    type="number"
                    min={2000}
                    max={2100}
                    value={year}
                    onChange={(event) => setYear(Number(event.target.value))}
                  />
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="month">Başlangıç ayı</Label>
                {availableMonths.length > 0 ? (
                  <Select value={String(month)} onValueChange={(value) => setMonth(Number(value))}>
                    <SelectTrigger id="month">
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
                    id="month"
                    type="number"
                    min={1}
                    max={12}
                    value={month}
                    onChange={(event) => setMonth(Number(event.target.value))}
                  />
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="model-mode">Model modu</Label>
                <Select
                  value={modelMode}
                  onValueChange={(value) => setModelMode(value as WildfireModelMode)}
                >
                  <SelectTrigger id="model-mode">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="real">Gerçek model</SelectItem>
                    <SelectItem value="mock">Mock test modu</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            {errorMessage && (
              <Alert variant="destructive">
                <AlertCircle aria-hidden="true" />
                <AlertTitle>Tahmin alınamadı</AlertTitle>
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

            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={isLoading || availabilityLoading}>
                {isLoading ? (
                  <Loader2 className="animate-spin" aria-hidden="true" />
                ) : (
                  <Flame aria-hidden="true" />
                )}
                {isLoading ? "Tahmin hazırlanıyor..." : "3 Aylık Tahmini Çalıştır"}
              </Button>
              <Badge variant={modelMode === "real" ? "default" : "secondary"}>
                İstek modu: {modelMode}
              </Badge>
            </div>
          </form>
        </CardContent>
      </Card>

      {prediction && (
        <section className="space-y-4" aria-live="polite">
          <Alert variant={prediction.is_real_model_output ? "default" : "destructive"}>
            {prediction.is_real_model_output ? (
              <CheckCircle2 aria-hidden="true" />
            ) : (
              <AlertCircle aria-hidden="true" />
            )}
            <AlertTitle>
              {prediction.is_real_model_output ? "Gerçek model çıktısı" : "Mock model uyarısı"}
            </AlertTitle>
            <AlertDescription>
              {prediction.is_real_model_output
                ? "Sonuçlar eğitilmiş Logistic Regression modelinden üretilmiştir."
                : "Bu sonuç mock çıktıdır; gerçek model sonucu değildir."}
            </AlertDescription>
          </Alert>

          {resolvedLocation && (
            <Card>
              <CardContent className="flex items-start gap-3 pt-6">
                <MapPin className="mt-0.5 h-5 w-5 text-primary" aria-hidden="true" />
                <div>
                  <p className="font-semibold">Çözümlenen il: {resolvedLocation.title}</p>
                  <p className="text-sm text-muted-foreground">{resolvedLocation.description}</p>
                </div>
              </CardContent>
            </Card>
          )}

          <div className="grid gap-4 xl:grid-cols-3">
            {prediction.results.map((result) => {
              const probability =
                result.model_mode === "real"
                  ? result.wildfire_probability
                  : result.mock_wildfire_risk_score / 100;
              const score =
                result.model_mode === "real"
                  ? result.wildfire_risk_score
                  : result.mock_wildfire_risk_score;
              const category =
                result.model_mode === "real" ? result.risk_category : result.mock_risk_category;

              return (
                <Card key={`${result.year}-${result.month}`}>
                  <CardHeader>
                    <div className="flex items-center justify-between gap-2">
                      <CardTitle className="text-base">
                        {monthLabel(result.year, result.month)}
                      </CardTitle>
                      <Badge variant={result.is_real_model_output ? "default" : "secondary"}>
                        {result.model_mode}
                      </Badge>
                    </div>
                    <CardDescription>{result.il}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-5">
                    <ProbabilityGauge
                      value={probability}
                      label="Yangın Olasılığı"
                      caption="İl-aylık model çıktısı"
                    />

                    <div className="grid grid-cols-2 gap-3 text-sm">
                      <div className="rounded-md border p-3">
                        <p className="text-xs text-muted-foreground">Risk Skoru</p>
                        <p className="text-lg font-semibold tabular-nums">{score.toFixed(2)}</p>
                      </div>
                      <div className="rounded-md border p-3">
                        <p className="text-xs text-muted-foreground">Risk Kategorisi</p>
                        <p className="font-semibold">{category}</p>
                      </div>
                    </div>

                    <dl className="space-y-2 text-sm">
                      {result.model_mode === "real" && (
                        <>
                          <div className="flex justify-between gap-3">
                            <dt className="text-muted-foreground">Model Kararı</dt>
                            <dd className="font-medium">
                              {result.wildfire_prediction_1_0 === 1
                                ? "Risk var (1)"
                                : "Risk yok (0)"}
                            </dd>
                          </div>
                          <div className="flex justify-between gap-3">
                            <dt className="text-muted-foreground">Karar Eşiği</dt>
                            <dd className="font-medium tabular-nums">{result.threshold_used}</dd>
                          </div>
                        </>
                      )}
                      <div className="flex justify-between gap-3">
                        <dt className="text-muted-foreground">Özellik Sayısı</dt>
                        <dd className="font-medium tabular-nums">{result.feature_count}</dd>
                      </div>
                      <div className="flex justify-between gap-3">
                        <dt className="text-muted-foreground">Model Modu</dt>
                        <dd className="font-medium">{result.model_mode}</dd>
                      </div>
                      <div className="flex justify-between gap-3">
                        <dt className="text-muted-foreground">Gerçek Model Çıktısı</dt>
                        <dd className="font-medium">
                          {result.is_real_model_output ? "Evet" : "Hayır"}
                        </dd>
                      </div>
                      <div className="flex justify-between gap-3">
                        <dt className="text-muted-foreground">Kaydedildi</dt>
                        <dd className="font-medium">
                          {result.prediction_persisted ? "Evet" : "Hayır"}
                        </dd>
                      </div>
                    </dl>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          <p className="text-xs text-muted-foreground">{prediction.warning}</p>
        </section>
      )}
    </div>
  );
}
