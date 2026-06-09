import * as React from "react";
import type { WildfireMapPoint } from "@/lib/api";
import { RISK_COLORS, wildfireRiskLevel } from "@/lib/riskColors";

const TURKEY_CITIES: { name: string; lat: number; lng: number; risk: string }[] = [
  { name: "Antalya", lat: 36.9, lng: 30.7, risk: "var(--risk-cok-yuksek)" },
  { name: "İzmir", lat: 38.4, lng: 27.1, risk: "var(--risk-yuksek)" },
  { name: "Muğla", lat: 37.2, lng: 28.4, risk: "var(--risk-cok-yuksek)" },
  { name: "Adana", lat: 37.0, lng: 35.3, risk: "var(--risk-yuksek)" },
  { name: "Mersin", lat: 36.8, lng: 34.6, risk: "var(--risk-yuksek)" },
  { name: "Çanakkale", lat: 40.1, lng: 26.4, risk: "var(--risk-orta)" },
  { name: "Balıkesir", lat: 39.6, lng: 27.9, risk: "var(--risk-orta)" },
  { name: "Bursa", lat: 40.2, lng: 29.1, risk: "var(--risk-orta)" },
  { name: "Afyonkarahisar", lat: 38.7, lng: 30.5, risk: "var(--risk-dusuk)" },
  { name: "Manisa", lat: 38.6, lng: 27.4, risk: "var(--risk-yuksek)" },
];

function getPointDisplay(point: WildfireMapPoint) {
  if (point.model_mode === "real") {
    return {
      probability: point.wildfire_probability,
      score: point.wildfire_risk_score,
      category: point.risk_category,
      decision: point.wildfire_prediction_1_0 === 1 ? "Risk var (1)" : "Risk yok (0)",
      threshold: String(point.threshold_used),
    };
  }

  return {
    probability: point.mock_wildfire_risk_score / 100,
    score: point.mock_wildfire_risk_score,
    category: point.mock_risk_category,
    decision: "Mock çıktı",
    threshold: "-",
  };
}

export function MapPlaceholder({
  height = 360,
  points,
}: {
  height?: number;
  points?: WildfireMapPoint[];
}) {
  const [Comp, setComp] = React.useState<React.ReactNode>(null);

  React.useEffect(() => {
    let cancelled = false;
    setComp(null);

    (async () => {
      const RL = await import("react-leaflet");
      if (cancelled) return;

      setComp(
        <RL.MapContainer
          center={[39, 35]}
          zoom={5}
          scrollWheelZoom
          style={{ height: "100%", width: "100%" }}
          aria-label="Türkiye yangın risk haritası"
        >
          <RL.TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {points === undefined
            ? TURKEY_CITIES.map((city) => (
                <RL.CircleMarker
                  key={city.name}
                  center={[city.lat, city.lng]}
                  radius={12}
                  pathOptions={{
                    color: city.risk,
                    fillColor: city.risk,
                    fillOpacity: 0.7,
                    weight: 2,
                  }}
                >
                  <RL.Tooltip>{city.name}</RL.Tooltip>
                </RL.CircleMarker>
              ))
            : points.map((point) => {
                const display = getPointDisplay(point);
                const level = wildfireRiskLevel(display.category, display.score);
                const color = RISK_COLORS[level];

                return (
                  <RL.CircleMarker
                    key={`${point.il}-${point.year}-${point.month}`}
                    center={[point.latitude, point.longitude]}
                    radius={10 + Math.min(5, display.score / 25)}
                    pathOptions={{
                      color,
                      fillColor: color,
                      fillOpacity: 0.78,
                      weight: 2,
                    }}
                  >
                    <RL.Tooltip>
                      {point.il}: {display.score.toFixed(2)}
                    </RL.Tooltip>
                    <RL.Popup>
                      <div className="min-w-56 space-y-2 text-sm">
                        <div>
                          <p className="font-bold">{point.il}</p>
                          <p className="text-xs text-gray-500">
                            {point.year} / {point.month}
                          </p>
                        </div>
                        <dl className="grid grid-cols-[1fr_auto] gap-x-3 gap-y-1">
                          <dt>Risk Skoru</dt>
                          <dd className="font-semibold">{display.score.toFixed(2)}</dd>
                          <dt>Risk Kategorisi</dt>
                          <dd className="font-semibold">{display.category}</dd>
                          <dt>Yangın Olasılığı</dt>
                          <dd className="font-semibold">
                            {(display.probability * 100).toFixed(2)}%
                          </dd>
                          <dt>Model Kararı</dt>
                          <dd className="font-semibold">{display.decision}</dd>
                          <dt>Karar Eşiği</dt>
                          <dd className="font-semibold">{display.threshold}</dd>
                          <dt>Özellik Sayısı</dt>
                          <dd className="font-semibold">{point.feature_count}</dd>
                          <dt>Model Modu</dt>
                          <dd className="font-semibold">{point.model_mode}</dd>
                          <dt>Gerçek Model Çıktısı</dt>
                          <dd className="font-semibold">
                            {point.is_real_model_output ? "Evet" : "Hayır"}
                          </dd>
                          <dt>Kaydedildi</dt>
                          <dd className="font-semibold">
                            {point.prediction_persisted ? "Evet" : "Hayır"}
                          </dd>
                        </dl>
                        <p
                          className={
                            point.is_real_model_output
                              ? "font-semibold text-green-700"
                              : "font-semibold text-amber-700"
                          }
                        >
                          {point.is_real_model_output
                            ? "Gerçek model çıktısı"
                            : "Mock çıktı — gerçek model sonucu değildir"}
                        </p>
                      </div>
                    </RL.Popup>
                  </RL.CircleMarker>
                );
              })}
        </RL.MapContainer>,
      );
    })();

    return () => {
      cancelled = true;
    };
  }, [points]);

  return (
    <div
      className="w-full overflow-hidden rounded-lg border bg-muted"
      style={{ height }}
      aria-label="Harita önizleme alanı"
    >
      {Comp ?? (
        <div className="flex h-full w-full items-center justify-center text-sm text-muted-foreground">
          Harita yükleniyor...
        </div>
      )}
    </div>
  );
}
