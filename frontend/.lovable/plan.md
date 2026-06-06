# ÇevreRisk Karar Destek Platformu — Uygulama Planı

Proje TanStack Start üzerinde olduğu için yönlendirme **TanStack Router (dosya tabanlı)** ile yapılacak. URL'ler ve menü etiketleri spesifikasyonla birebir aynı kalacak. Tüm görünür metinler Türkçe, veriler mock.

## 1. Bağımlılıklar
- `recharts` — grafikler
- `leaflet`, `react-leaflet`, `@types/leaflet` — harita
- `next-themes` — koyu tema (Layout root'a `ThemeProvider`)
- shadcn bileşenleri zaten mevcut (Card, Button, Select, Tabs, Slider, Switch, Sheet, Badge, Progress, RadioGroup, ToggleGroup, Checkbox, Table, Alert)

Leaflet CSS `src/styles.css` üzerinden import edilir. Harita bileşeni SSR'a karşı `useEffect` + dynamic-mount ile korunur (window guard).

## 2. Dosya yapısı
```text
src/
  routes/
    __root.tsx              (mevcut — providers + <Layout>)
    index.tsx               (Ana Sayfa — yeniden yazılır, placeholder kaldırılır)
    kuraklik.tsx
    yangin.tsx
    entegre.tsx
    harita.tsx
    gecmis.tsx
    aciklanabilirlik.tsx
    senaryo.tsx
    disa-aktar.tsx
  components/
    layout/
      Layout.tsx            (topbar + sidebar + disclaimer + <Outlet/>)
      TopBar.tsx
      SideBar.tsx           (Sheet on mobile, sticky on lg+)
      DisclaimerBanner.tsx
      ThemeToggle.tsx
    risk/
      RiskBadge.tsx
      ProbabilityGauge.tsx
      TextualSummary.tsx
      FeatureImportancePanel.tsx
      MapPlaceholder.tsx    (react-leaflet, client-only)
    providers/
      ThemeProvider.tsx
      RegionContext.tsx     (il/havza/yıl/ay/model/senaryo state)
  lib/
    mockData.ts             (ILLER, HAVZALAR, AYLAR, mock fonksiyonları)
    riskColors.ts           (4 seviye → token eşleme)
```

## 3. Tasarım sistemi
`src/styles.css` içine 4 risk tokenı + earth-tone paleti eklenir (oklch):
- `--risk-dusuk` (emerald-500), `--risk-orta` (amber-400), `--risk-yuksek` (orange-500), `--risk-cok-yuksek` (red-600)
- Nötr arka plan stone/zinc tonlarında; koyu tema dahil
- Inter font (Google Fonts link `__root.tsx` head'inde)

`RiskBadge` ve `ProbabilityGauge` bu tokenları doğrudan inline-style/CSS değişken olarak okur — Tailwind class enjeksiyonu güvenli kalır.

## 4. Layout
- **TopBar**: marka, NavLink listesi (9 link, `activeProps` ile vurgu), `ThemeToggle` Switch ("Koyu Tema"), "Dil: TR" badge, "v0.1 — Tez Sürümü" pill
- **SideBar**: Bölge / Zaman / Model / Senaryo bölümleri. Senaryo slider'ları yalnızca `/senaryo` rotasında etkin (`useRouterState` ile pathname kontrolü)
- **DisclaimerBanner**: Alert (warning), her sayfanın üstünde
- Mobilde sidebar `Sheet` + hamburger; lg+'da sabit kolon

State `RegionContext` ile paylaşılır (il, havza, yıl, ay, model hedefi, senaryo değerleri). Sayfalar `useRegion()` ile okur.

## 5. Sayfalar
- **/** Ana Sayfa — Hero, 3 kart (kuraklık/yangın/entegre), 3 oklu pipeline, MapPlaceholder, Alert, 2 CTA
- **/kuraklik** — Seçim kartı + "Tahmini Çalıştır", ProbabilityGauge + RiskBadge, ikili çıktı, Tabs (Yıllık/Mevsimlik/Anomali) ile değişken tablosu, Recharts LineChart 2010–2024
- **/yangin** — Spesifikasyondaki tam component (İl/Ay seçimi, ToggleGroup, Gauge, RiskBadge, TextualSummary, eylem butonları, bağlamsal göstergeler tablosu)
- **/entegre** — Yan yana olasılıklar, birleşik senaryo Badge, RadarChart, butonlar (skeleton+temel grafik)
- **/harita** — MapPlaceholder, Katmanlar Checkbox paneli, toolbar, Legend kartı (skeleton)
- **/gecmis** — Tabs (Adana/Antalya/Afyonkarahisar/İzmir), 3 grafik (Line/Bar/Area) — temel grafikler bağlı
- **/aciklanabilirlik** — 2 FeatureImportancePanel, bölge karşılaştırma kartı, güven Progress (skeleton+bileşenler)
- **/senaryo** — Sayfa-içi Slider'lar, hızlı eylem butonları, gerçek-zamanlı Gauge + before/after Table (skeleton+çekirdek etkileşim)
- **/disa-aktar** — 3 kart (CSV checkbox + buton, PDF Select + buton, kopyalanabilir API code block)

İlk iterasyonda **Ana Sayfa, /kuraklik, /yangin tam**; diğer 6 sayfa başlık + ana butonlar + temel kart iskeleti ile teslim edilir (spesifikasyona göre).

## 6. Mock veri (`src/lib/mockData.ts`)
- `ILLER`, `HAVZALAR`, `AYLAR` sabitleri
- `mockDroughtPrediction(havza, yil)` — deterministik (havza+yıl seed) `{ probability, riskLevel, features }`
- `mockFirePrediction(il, ay, target)` — `{ probability, riskLevel, features, contextual }`
- `mockTimeSeries(il)` — 2015–2024 aylık dizi
- `mockFeatureImportance(model)` — SHAP-benzeri sıralı dizi
- `riskLevelFromProbability(p)` yardımcısı (4 eşik)

## 7. Erişilebilirlik & Responsive
- Tüm interaktif öğelerde `aria-label` Türkçe
- Klavye odak halkaları (`focus-visible:ring-2 ring-ring`)
- `prefers-reduced-motion` saygısı
- Breakpoint'ler: sm tek kolon, md 2 kolon kart grid, lg sidebar + 3 kolon

## 8. Doğrulama
- Build çıktısı (otomatik) hatasız
- `/` her route'a manuel navigasyon (browser tool ile spot check)
- Koyu tema toggle, mobil viewport sidebar Sheet açılması

Sonraki iterasyonlarda /entegre, /harita, /gecmis, /aciklanabilirlik, /senaryo, /disa-aktar sayfaları tamamen doldurulacak.
