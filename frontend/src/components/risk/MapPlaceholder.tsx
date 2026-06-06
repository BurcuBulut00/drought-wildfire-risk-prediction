import * as React from "react";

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

export function MapPlaceholder({ height = 360 }: { height?: number }) {
  const [Comp, setComp] = React.useState<React.ReactNode>(null);

  React.useEffect(() => {
    let cancelled = false;
    (async () => {
      const L = await import("leaflet");
      const RL = await import("react-leaflet");

      // Fix default icon
      delete (L.Icon.Default.prototype as unknown as { _getIconUrl?: unknown })._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconRetinaUrl:
          "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
        iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
        shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
      });

      if (cancelled) return;

      setComp(
        <RL.MapContainer
          center={[39, 35]}
          zoom={5}
          scrollWheelZoom={false}
          style={{ height: "100%", width: "100%" }}
          aria-label="Türkiye risk haritası"
        >
          <RL.TileLayer
            attribution='&copy; OpenStreetMap'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {TURKEY_CITIES.map((c) => (
            <RL.CircleMarker
              key={c.name}
              center={[c.lat, c.lng]}
              radius={12}
              pathOptions={{ color: c.risk, fillColor: c.risk, fillOpacity: 0.7, weight: 2 }}
            >
              <RL.Tooltip>{c.name}</RL.Tooltip>
            </RL.CircleMarker>
          ))}
        </RL.MapContainer>,
      );
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div
      className="w-full overflow-hidden rounded-lg border bg-muted"
      style={{ height }}
      aria-label="Harita önizleme alanı"
    >
      {Comp ?? (
        <div className="flex h-full w-full items-center justify-center text-sm text-muted-foreground">
          Harita yükleniyor…
        </div>
      )}
    </div>
  );
}
