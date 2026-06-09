# B16A Frontend UI Element Inventory and Endpoint/Data-Source Audit

## 1. Executive summary

This audit inspected the current TanStack Start/Router frontend, its shared controls, all nine user-facing routes, the frontend API client, and the registered FastAPI routes.

The current implementation has two demo-safe, real wildfire flows:

| Route | Status | Main data source |
|---|---|---|
| `/yangin` | Real backend connected | Controlled real/mock wildfire prediction endpoints |
| `/harita` | Real backend connected | Controlled real/mock wildfire map endpoint |

The remaining analytical pages are not equivalent to the trained B11 wildfire model:

| Route | Current reality |
|---|---|
| `/` | Static product description and static map preview |
| `/kuraklik` | Local deterministic mock prediction and history |
| `/entegre` | Legacy combined backend plus local mock fallback and static chart |
| `/gecmis` | Local deterministic synthetic series |
| `/aciklanabilirlik` | Local mock feature importance and fixed confidence |
| `/senaryo` | Local mock baseline plus a handcrafted client-side formula |
| `/disa-aktar` | Static controls; CSV/PDF actions are not implemented |

Key audit results:

- Nine user-facing routes exist.
- Eleven API helper functions exist in `frontend/src/lib/api.ts`.
- Seven API helpers are used; four metadata/system helpers are unused.
- Twelve visible buttons have no click handler and therefore perform no action.
- `/predict/combined` is used, but it is a legacy/local-file mock flow and does not use the B11 real wildfire model.
- `/report/generate` is used, but its response is explicitly mock report content.
- The frontend sends `prediction_result` to `/report/generate`, but the backend request schema does not declare or consume that field.
- Global sidebar values do not drive the real `/yangin` and `/harita` forms; those pages own separate year, month, location, and model-mode state.
- The global sidebar year list ends at 2024, while the real wildfire demo uses backend availability such as 2026. This can confuse users even though the real pages have their own valid controls.

## 2. Route/page inventory

| Frontend route | Page title and visible purpose | User inputs | Visible outputs | Data source | Backend endpoint | Reality | Advisor demo safety |
|---|---|---|---|---|---|---|---|
| `/` | Ana Sayfa; introduces drought, wildfire, integrated risk, and the model flow | Navigation links only | Three model cards, pipeline diagram, Turkey risk preview map, academic warning | Static JSX; `MapPlaceholder` uses hard-coded city markers when no points are passed | None | Static overview | Partial. Safe as navigation, but map and some model descriptions must not be presented as live results |
| `/kuraklik` | Kuraklık Riski Tahmini; basin/year drought result | Global basin, year, and province; local run button | Probability gauge, risk badge, binary class, feature tables, yearly line chart | `mockDroughtPrediction()` and `mockTimeSeries()` | None | Local deterministic mock | No, unless clearly introduced as prototype/mock |
| `/yangin` | Yangın Riski Tahmini; three-month wildfire inference | Province/address/coordinate tabs, province or address, latitude, longitude, current location, start year/month, model mode | Resolved province, three monthly cards, probability, score/category, binary decision, threshold, 48-feature count, model flags, persistence flag, errors | Backend availability and prediction responses | `GET /predict/forest-fire/availability`; `POST /predict/forest-fire/next-3-months`; `/by-address`; `/by-location` | Real or mock according to explicit mode; `.env` defaults frontend to real | Yes, when backend has `WILDFIRE_REAL_INFERENCE_ENABLED=true` |
| `/entegre` | Entegre Risk Değerlendirmesi; combines drought and wildfire values | Global province, basin, year, month; combined and report buttons | Two gauges, combined scenario badge, backend result card, main factors, summary, report text, radar chart | Local mock fallback plus legacy combined backend; static radar data | `POST /predict/combined`; `POST /report/generate` | Mixed, but not B11 real wildfire inference | No. High risk of being mistaken for real integrated model output |
| `/harita` | Türkiye Yangın Risk Haritası; province points by year/month | Local year, month, model mode, include-unavailable checkbox | Real/mock markers, popup probability/score/category/decision/threshold/feature count, skipped cities, status and legend | Backend availability and map responses; OpenStreetMap base tiles | `GET /predict/forest-fire/availability`; `POST /predict/forest-fire/map` | Real or mock according to explicit mode | Yes, when backend real mode is enabled |
| `/gecmis` | Geçmiş Analizi; historical fire and drought charts | Four hard-coded province tabs; inactive date-range button | Monthly burned-area line chart, annual fire-count bar chart, drought anomaly area chart | `mockTimeSeries()` and client-side derived values | None | Local synthetic data | No, unless explicitly labelled prototype/synthetic |
| `/aciklanabilirlik` | Model Açıklanabilirliği; feature importance and confidence | Four inactive view buttons | Drought/fire importance bars, province comparison, fixed 82% confidence | `mockFeatureImportance()` and fixed constants | None | Local mock/static | No. SHAP-like wording can strongly imply real model explainability |
| `/senaryo` | Senaryo Testi; adjust climate variables and compare probability | Global/local sliders and four preset/reset buttons | Scenario probability, risk badge, before/after table, generated text summary | `mockFirePrediction()` plus handcrafted client-side delta formula | None | Local mock/client-derived | No, unless clearly labelled illustrative |
| `/disa-aktar` | Veri Dışa Aktarma; CSV/PDF/API access | Four local checkboxes, report-template select, copy button | Static API request example and copied state | Static constants only | None | Placeholder | No. CSV/PDF do not work and displayed endpoint does not exist |

### Route-specific observations

#### `/`

- `MapPlaceholder` receives no backend points, so it renders ten hard-coded city markers.
- The page describes wildfire inputs as including NDVI. The current trained 48-feature Logistic Regression artifact does not use an NDVI feature.
- “Kuraklık Modeli” and “Entegre Risk” cards describe capabilities that are not fully connected to production-quality model outputs.
- “Kuraklık Modülüne Git” and “Yangın Modülüne Git” are working navigation links.

#### `/kuraklik`

- “Kuraklık Tahmini Çalıştır” only recalculates deterministic local mock data.
- The three action buttons have no handlers.
- “SHAP-benzeri yorum” is based on static mock feature values, not SHAP output.
- The chart description says 2010–2024, while `mockTimeSeries()` generates 2015–2024.

#### `/yangin`

- Availability is loaded at page start and again for the selected year.
- The province list and valid months are derived from backend availability when available.
- Address resolution is province-level and the UI correctly states that exact address coordinates are not calculated.
- Browser geolocation only fills coordinates; prediction still occurs through `/by-location`.
- Real mode is not silently changed to mock after a 403.
- Output cards distinguish real and mock fields and show `prediction_persisted`.
- The page has its own controls and does not consume global sidebar location/year/month values.

#### `/entegre`

- Before the backend request completes, the gauges show local mock drought/fire values.
- After the request, `/predict/combined` returns values from a legacy local-file flow whose drought and wildfire model boxes contain fixed mock outputs.
- The service further maps local risk labels to fixed demo probabilities.
- The radar chart values are hard-coded and do not change with backend output or selected location.
- `/report/generate` returns explicit mock report text.
- The frontend includes `prediction_result` in the request, but the backend `ReportGenerateRequest` only accepts province, basin, year, and month and the report service does not use the combined result.

#### `/harita`

- Availability controls valid years/months.
- The map request explicitly carries model mode and `include_unavailable`.
- The wildfire layer is active; unsupported layers are visible but disabled and marked inactive.
- Popup data comes from backend map points when present.
- The page has its own controls and does not consume global sidebar location/year/month values.

#### `/gecmis`

- Province choices are a hard-coded four-item tab list.
- Every chart is based on the deterministic `mockTimeSeries()` generator.
- “Tarih Aralığı: 2015 — 2024” is styled as a button but has no handler.
- Annual fire count is derived by counting synthetic monthly values greater than 60; it is not observed fire-count data.

#### `/aciklanabilirlik`

- All four top buttons have no handlers.
- The same mock fire importance list is repeated for Antalya, Çanakkale, and Adana.
- The 82% confidence value and progress bar are fixed.
- No real model coefficients, SHAP values, permutation importance, or confidence interval is requested from the backend.

#### `/senaryo`

- Slider and preset interactions work locally.
- The baseline is generated by `mockFirePrediction()`.
- The scenario result is calculated with a handwritten formula:
  temperature anomaly, rainfall change, and drought stress are added to the mock baseline using fixed coefficients.
- No trained model, feature pipeline, or scenario endpoint is called.

#### `/disa-aktar`

- Checkboxes and template selection only change local UI state.
- CSV and PDF buttons have no handlers.
- Copy works, but copies a non-existing `/api/v1/risk-summary` example with a fictional bearer token contract.

## 3. Sidebar/global control inventory

Global state is owned by `frontend/src/components/providers/RegionContext.tsx`. The sidebar is rendered by `frontend/src/components/layout/SideBar.tsx`.

| Visible control | State owner/source | Pages that consume it | Backend call triggered? | Current behavior and risk |
|---|---|---|---|---|
| İl dropdown | `RegionContext.il`; hard-coded `ILLER` | `/kuraklik`, `/entegre`, `/senaryo` | No direct call | Does not control `/yangin` or `/harita`; may appear global while real pages use separate state |
| Havza dropdown | `RegionContext.havza`; hard-coded `HAVZALAR` | `/kuraklik`, `/entegre` | No direct call | Used only by mock/legacy pages |
| Yıl dropdown | `RegionContext.yil`; hard-coded 2018–2024 | `/kuraklik`, `/entegre` | No direct call | Does not control real wildfire pages; conflicts visually with availability-driven 2026 demo |
| Ay dropdown | `RegionContext.ay`; hard-coded month names | `/entegre`, `/senaryo` | No direct call | Does not control real wildfire pages |
| Model target radio group | `RegionContext.modelHedefi` | No current prediction page uses the selected value in a real request | No | Only `Fire_Occurrence_1_0` is supported by the real artifact |
| `Fire_Occurrence_1_0` | Same | Sidebar/global display | No | Supported real target |
| `Large_Fire_1_0` | Same | Legacy/mock context only | No | Disabled on `/yangin` and `/harita`; selectable elsewhere despite no real implementation |
| `Burned_Area_Regime` | Same | Legacy/mock context only | No | Disabled on `/yangin` and `/harita`; selectable elsewhere despite no real implementation |
| `F12_Critical_Fill_Risk_1_0` | Same | Legacy/mock context only | No | Disabled on `/yangin` and `/harita`; no real current backend model connection |
| Sıcaklık anomalisi slider | `RegionContext.sicaklikAnomalisi` | `/senaryo` | No | Disabled outside `/senaryo`; feeds local formula only |
| Yağış değişimi slider | `RegionContext.yagisDegisimi` | `/senaryo` | No | Disabled outside `/senaryo`; feeds local formula only |
| Kuraklık stresi slider | `RegionContext.kurakStresi` | `/senaryo` | No | Disabled outside `/senaryo`; feeds local formula only |
| Dark mode toggle | `next-themes` in `ThemeToggle` | All pages | No | Works as a display preference |
| Language badge `Dil: TR` | `TopBar` static badge | All pages | No | Informational only; it is not a language selector |
| Version badge `v0.1 — Tez Sürümü` | `TopBar` static badge | All pages | No | Informational only |
| Mobile menu button | Radix Sheet in `TopBar` | Small screens | No | Opens the sidebar and works locally |

### Global-control consistency risks

- `/yangin` and `/harita` deliberately use independent availability-driven controls, but the always-visible sidebar can imply that its selections affect those pages.
- The global year list cannot represent the real 2026 wildfire demo.
- Unsupported target options remain selectable on routes other than `/yangin` and `/harita`.
- Changing global controls never automatically triggers an API request. Only explicit page buttons call backend endpoints.

## 4. Button/action inventory

| Page/component | Visible action | Handler / effect | Endpoint | Works? | Demo recommendation |
|---|---|---|---|---|---|
| `/` | Kuraklık Modülüne Git | TanStack link to `/kuraklik` | None | Yes | Keep |
| `/` | Yangın Modülüne Git | TanStack link to `/yangin` | None | Yes | Keep |
| `/kuraklik` | Kuraklık Tahmini Çalıştır | Regenerates local deterministic mock | None | Local only | Label as prototype or postpone |
| `/kuraklik` | Önemli Değişkenleri Göster | No handler | None | No | Disable/hide before demo |
| `/kuraklik` | Geçmiş Karşılaştırma | No handler | None | No | Disable/hide before demo |
| `/kuraklik` | Sonucu Dışa Aktar | No handler | None | No | Disable/hide before demo |
| `/yangin` | Mevcut Konumumu Kullan | Browser geolocation fills latitude/longitude | None until prediction submit | Yes, subject to browser permission | Keep |
| `/yangin` | 3 Aylık Tahmini Çalıştır | Submits province/address/location flow | Wildfire prediction endpoint selected by input tab | Yes | P0 demo action |
| `/entegre` | Birleşik Risk Değerlendirmesi | Calls legacy combined service | `POST /predict/combined` | Technically works, output is legacy/mock | Do not present as real integrated inference |
| `/entegre` | Rapor Oluştur | Calls mock report service after combined result | `POST /report/generate` | Technically works, report is mock | Hide/label mock until B18 |
| `/entegre` | Kuraklık vs Yangın Sürücülerini Karşılaştır | No handler | None | No | Disable/hide |
| `/entegre` | Etkileşim Görünümü | No handler | None | No | Disable/hide |
| `/harita` | Haritayı Güncelle | Submits selected year/month/mode | `POST /predict/forest-fire/map` | Yes | P0 demo action |
| `/harita` | Include unavailable checkbox | Changes request detail flag | Same map endpoint on submit | Yes | Keep |
| `/gecmis` | Tarih Aralığı: 2015 — 2024 | No handler | None | No | Render as text or implement later |
| `/aciklanabilirlik` | Mevcut Tahmin İçin Önemli Değişkenler | No handler | None | No | Hide/disable |
| `/aciklanabilirlik` | SHAP Görünümü | No handler | None | No | Hide/disable |
| `/aciklanabilirlik` | Bölgeler Arası Karşılaştırma | No handler | None | No | Hide/disable |
| `/aciklanabilirlik` | Model Güveni | No handler | None | No | Hide/disable |
| `/senaryo` | Sıcaklığı Artır (+2°C) | Changes local slider state | None | Yes, local only | Label illustrative |
| `/senaryo` | Yağışı Azalt (-30%) | Changes local slider state | None | Yes, local only | Label illustrative |
| `/senaryo` | Kuraklık Yılını Simüle Et | Sets three local values | None | Yes, local only | Label illustrative |
| `/senaryo` | Senaryoyu Sıfırla | Resets three local values | None | Yes | Keep if page remains visible |
| `/disa-aktar` | CSV Olarak İndir | No handler | None | No | Disable/hide |
| `/disa-aktar` | PDF Oluştur | No handler | None | No | Disable/hide |
| `/disa-aktar` | Kopyala | Copies static API sample | None | Yes | Remove or replace invalid API example |
| `TopBar` | Navigation links | Route navigation | None | Yes | Keep |
| `TopBar` | Mobile menu | Opens sidebar sheet | None | Yes | Keep |
| `ThemeToggle` | Koyu Tema | Changes local theme | None | Yes | Keep |
| Root error page | Try again | Invalidates router and resets error | None | Yes | Keep |
| Root error page | Go home | Navigates to `/` | None | Yes | Keep |

Clear no-op count: 12 visible buttons.

## 5. Output/chart/map inventory

| Page | Output element | Example/current display | Source classification | Selection-linked? | Thesis relevance | Recommended action |
|---|---|---|---|---|---|---|
| `/` | Model cards | Drought, wildfire, integrated risk descriptions | Static constant | No | Medium | Keep as overview after wording review |
| `/` | Model flow diagram | Kuraklık → Yangın → Entegre | Static constant | No | Medium | Do not imply all stages are production-connected |
| `/` | Turkey risk preview | Ten colored city markers | Hard-coded local markers | No | High visual impact | Label preview/sample or replace later |
| `/kuraklik` | Critical fill risk gauge | Seeded probability | Local mock | Basin/year linked by seed | High | Must not be claimed as real |
| `/kuraklik` | Binary drought class | `F12_Kritik_Doluluk_Riski` | Local mock | Basin/year linked by seed | High | Requires real drought integration |
| `/kuraklik` | Important variable tables | Fixed values/importances | Local mock | Mostly not selection-specific | High | Remove SHAP implication until real |
| `/kuraklik` | Historical line chart | Synthetic yearly average | Local synthetic | Province linked by seed | Medium | Label synthetic or replace |
| `/yangin` | Three monthly gauges/cards | Real probability and score or explicit mock fields | Real/mock backend | Yes | Critical | Demo-safe in real mode |
| `/yangin` | Model decision | Binary class at threshold 0.4 | Real backend in real mode | Yes | Critical | Demo-safe |
| `/yangin` | Feature/model metadata | 48 features, mode, persistence | Backend | Yes | High | Demo-safe |
| `/yangin` | Resolved location | Province and resolution explanation | Backend response | Yes | High | Demo-safe |
| `/entegre` | Drought/fire gauges | Local mock before request; legacy mock after request | Mixed local/legacy mock | Partially | Critical | High-risk; postpone or clearly label |
| `/entegre` | Combined scenario badge | Client rule based on two probabilities | Client-derived from mock/legacy values | Partially | High | Not a trained integrated model |
| `/entegre` | Backend model result card | Risk labels, large-fire probability, burned-area regime | Legacy mock backend/local files | Yes to legacy request | High | Must not be called B11 real wildfire |
| `/entegre` | Driver radar chart | Fixed six-axis values | Static constant | No | Medium | Hide or label illustrative |
| `/entegre` | Decision support report | Mock English report content | Mock backend | Input metadata only | High | Postpone to B18 |
| `/harita` | Province markers | Backend coordinates and model outputs | Real/mock backend | Yes | Critical | Demo-safe in real mode |
| `/harita` | Marker popup | Probability, score, category, binary, threshold, flags | Real/mock backend | Yes | Critical | Demo-safe |
| `/harita` | Point/skipped counts | Backend response | Real backend utility | Yes | Medium | Demo-safe |
| `/harita` | Legend | Client risk colors | Client display mapping | Indirectly | Medium | Keep |
| `/gecmis` | Burned-area line chart | Synthetic monthly values | Local synthetic | Province tab linked by seed | High | Replace with observed data before claim |
| `/gecmis` | Annual fire-count bar chart | Count of synthetic values > 60 | Client-derived synthetic | Province tab linked | High | Particularly misleading; not observed fire count |
| `/gecmis` | Drought anomaly area chart | Synthetic transformation | Client-derived synthetic | Province tab linked | High | Replace or label prototype |
| `/aciklanabilirlik` | Feature importance bars | Fixed mock importance percentages | Local mock | No meaningful selection link | Critical | Do not call SHAP/current-model explanation |
| `/aciklanabilirlik` | Province comparison | Same fire values repeated for three cities | Local mock | No | High | Hide until real comparison exists |
| `/aciklanabilirlik` | 82% model confidence | Fixed constant | Static constant | No | Critical | Remove before demo |
| `/senaryo` | Baseline probability | Seeded mock fire prediction | Local mock | Province/month linked by seed | High | Not real |
| `/senaryo` | Scenario probability | Handcrafted formula | Client-derived | Yes to sliders | High | Label illustrative; no scientific inference claim |
| `/senaryo` | Comparison table/summary | Difference from local mock baseline | Client-derived | Yes | Medium | Same limitation |
| `/disa-aktar` | CSV selection | Local checkbox state | Static/local | No backend relation | Low | Implement later |
| `/disa-aktar` | PDF template | Local select state | Static/local | No backend relation | Low | Implement in B18 if retained |
| `/disa-aktar` | Risk API example | Fictional `/api/v1/risk-summary` | Static invalid example | No | High | Remove or replace before demo |

## 6. Frontend API client inventory

`frontend/src/lib/api.ts` centralizes the API base URL and JSON request/error handling.

| Function | Method and endpoint | Used by | Main request | Expected response | Backend exists? | Reality |
|---|---|---|---|---|---|---|
| `getHealth` | `GET /health` | Unused | None | Status/service | Yes | Utility/system |
| `getRegions` | `GET /metadata/regions` | Unused | None | Region list | Yes | Static/local metadata |
| `getYears` | `GET /metadata/years` | Unused | None | Year list | Yes | Static metadata; not wildfire availability |
| `getMonths` | `GET /metadata/months` | Unused | None | Month list | Yes | Static metadata |
| `predictCombined` | `POST /predict/combined` | `/entegre` | Province, basin, year, month | Drought, wildfire, factors, summary, local data | Yes | Legacy mock/local-file flow |
| `generateReport` | `POST /report/generate` | `/entegre` | Province, basin, year, month, plus undeclared `prediction_result` | Report fields/text | Yes | Explicit mock report |
| `getWildfireAvailability` | `GET /predict/forest-fire/availability` | `/yangin`, `/harita` | Optional year query | Years, months, cities, coordinates/drought flags | Yes | Real read-only availability |
| `predictWildfireByProvince` | `POST /predict/forest-fire/next-3-months` | `/yangin` | Province, start year/month, mode | Three monthly real/mock results | Yes | Controlled real/mock |
| `predictWildfireByLocation` | `POST /predict/forest-fire/by-location` | `/yangin` | Latitude, longitude, start year/month, mode | Resolved location plus prediction | Yes | Controlled real/mock |
| `predictWildfireByAddress` | `POST /predict/forest-fire/by-address` | `/yangin` | Address, start year/month, mode | Province-level resolution plus prediction | Yes | Controlled real/mock |
| `predictWildfireMap` | `POST /predict/forest-fire/map` | `/harita` | Year, month, include-unavailable, mode | Map points and skipped cities | Yes | Controlled real/mock |

### Unused API helpers

- `getHealth`
- `getRegions`
- `getYears`
- `getMonths`

### Backend endpoints not directly used by the frontend

- `GET /`
- `GET /health`
- `GET /docs`
- `GET /openapi.json`
- `GET /redoc`
- `POST /location/resolve`
- `POST /location/resolve-address`
- `GET /metadata/regions`
- `GET /metadata/years`
- `GET /metadata/months`

The standalone location endpoints do not need direct page calls while the wildfire `/by-location` and `/by-address` wrappers already perform resolution and prediction together.

### Non-existing endpoint shown by the frontend

- `/api/v1/risk-summary` is displayed and copied by `/disa-aktar`, but no matching backend route exists.

## 7. Backend endpoint usage reality

| Backend endpoint | Classification | Frontend use | User-facing in final demo? | Misleading-claim risk | Recommended action |
|---|---|---|---|---|---|
| `GET /` | System status | No | No | Low | Developer/system only |
| `GET /health` | Health utility | No | No | Low | Developer/system only |
| `GET /docs` | Swagger developer UI | No normal UI use | Optional technical demo | Low | Developer-only |
| `GET /openapi.json` | Generated API contract | No | No | Low | Developer-only |
| `GET /redoc` | Generated API docs | No | No | Low | Developer-only |
| `POST /location/resolve` | Read-only coordinate utility | No direct use | Not necessary | Low | Keep as utility |
| `POST /location/resolve-address` | Province-level local address utility | No direct use | Not necessary | Medium if called exact geocoding | Keep wording province-level |
| `GET /metadata/regions` | Local metadata utility | No | No | Medium due stale/static scope | Reassess if global sidebar becomes dynamic |
| `GET /metadata/years` | Static metadata utility | No | No | High if confused with wildfire availability | Do not use for wildfire period controls |
| `GET /metadata/months` | Static metadata utility | No | No | Low | Optional generic UI metadata |
| `GET /predict/forest-fire/availability` | Real read-only availability | `/yangin`, `/harita` | Yes | Low | Keep |
| `POST /predict/forest-fire/next-3-months` | Controlled real/mock LR inference | `/yangin` | Yes | Low when flags are displayed | Keep |
| `POST /predict/forest-fire/by-location` | Location wrapper plus controlled inference | `/yangin` | Yes | Low | Keep |
| `POST /predict/forest-fire/by-address` | Province-name address wrapper plus controlled inference | `/yangin` | Yes | Medium if described as exact geocoding | Keep current warning |
| `POST /predict/forest-fire/map` | Controlled real/mock map inference | `/harita` | Yes | Low when mode is explicit | Keep |
| `POST /predict/combined` | Legacy local-file mock pipeline | `/entegre` | Not as real model output | Very high | Decide in B17 |
| `POST /report/generate` | Explicit mock report generator | `/entegre` | Not as final report | Very high | Decide in B18 |

## 8. Potentially misleading UI elements

### High-risk misleading UI items

| Item | Why it is risky | Evidence | Required disposition |
|---|---|---|---|
| `/kuraklik` probability and binary risk | Looks like a model result but is generated locally | `mockDroughtPrediction()` | Real integration or prominent prototype label |
| `/kuraklik` “SHAP-benzeri” variables | Looks like explainability output | Fixed mock feature list | Remove SHAP implication until computed |
| `/entegre` gauges and “Backend Model Sonuçları” | Backend call can be mistaken for real B11 wildfire inference | Legacy fixed model boxes and demo score mapping | Do not demo as real; decide in B17 |
| `/entegre` report | User can generate a report that explicitly contains placeholder claims | `ReportService` mock text | Do not demo as final; decide in B18 |
| `/gecmis` historical charts | Titles imply observed burned area/fire counts, but data is synthetic | `mockTimeSeries()` and client derivations | Replace or label synthetic |
| `/aciklanabilirlik` feature importance | UI implies current model explanation | `mockFeatureImportance()` | Hide until real explanation is implemented |
| `/aciklanabilirlik` 82% confidence | Fixed number presented as statistical confidence | Hard-coded `Progress value={82}` | Remove before advisor demo |
| `/senaryo` probability | Looks scientific but uses handwritten coefficients over a mock baseline | Client-side `delta` formula | Label illustrative or hide |
| `/disa-aktar` CSV/PDF | Buttons look functional but have no handlers | No `onClick` | Disable or hide |
| `/disa-aktar` API example | Copies an endpoint that does not exist | `/api/v1/risk-summary` | Remove or replace |
| Home-page risk map | Looks like a national risk result | Hard-coded `TURKEY_CITIES` | Label “örnek önizleme” or replace |
| Home-page wildfire feature description | Mentions NDVI as a model input although current 48-feature artifact does not include it | Static page copy vs B5.3 feature list | Correct in cleanup phase |
| Global year selector | Shows 2018–2024 while real wildfire UI uses 2026 availability | Hard-coded `YILLAR` | Clarify scope or hide on independent pages |
| Global model targets | Unsupported targets remain selectable outside real wildfire routes | Hard-coded `MODEL_HEDEFLERI` | Disable globally or scope controls to implemented modules |
| “Dil: TR” badge | Can look like an interactive language option | Static badge | Keep only as status or implement language selection |

## 9. Demo-safe pages and flows

### Recommended advisor demo flow

1. Open `/yangin`.
2. Confirm model mode is `Gerçek model`.
3. Select province mode, Antalya, 2026, June.
4. Run “3 Aylık Tahmini Çalıştır”.
5. Show the three monthly outputs and explicitly point out:
   - real model flag,
   - probability and score,
   - binary decision at threshold 0.4,
   - feature count 48,
   - prediction is not persisted.
6. Optionally demonstrate address and coordinate resolution, while stating that address input resolves at province level.
7. Open `/harita`.
8. Select 2026, June, real mode and update the map.
9. Open an Antalya marker popup and show the same model metadata and risk fields.
10. Mention skipped cities and availability are backend-driven.

Demo-safe:

- `/yangin`, with backend real inference enabled.
- `/harita`, with backend real inference enabled.
- `/`, only as navigation and project introduction after explaining that its preview map is static.

Avoid in the real-model demonstration:

- `/kuraklik`
- `/entegre`
- `/gecmis`
- `/aciklanabilirlik`
- `/senaryo`
- `/disa-aktar`

## 10. Pages/features requiring implementation before claiming thesis fulfillment

| Feature/page | Current gap | Needed before a real claim | Suggested phase |
|---|---|---|---|
| Drought prediction `/kuraklik` | Local mock only | Connect authoritative drought model/result source and real explainable inputs | Future drought integration |
| Integrated risk `/entegre` | Legacy mock/local-file pipeline | Define integration semantics and use real wildfire output only after explicit design | B17 |
| Report generation | Mock text and does not consume submitted prediction result | Define report contract, verified data sources, export format | B18 |
| Historical analysis `/gecmis` | Synthetic time series | Connect observed historical datasets with provenance | Future data phase |
| Explainability `/aciklanabilirlik` | Mock values and fixed confidence | Compute model-specific coefficients/SHAP/permutation output and define confidence meaning | Future explainability phase |
| Scenario testing `/senaryo` | Handcrafted local formula | Define scientifically valid scenario transformation and controlled model invocation | Future scenario phase |
| Export `/disa-aktar` | No CSV/PDF implementation | Connect only to verified prediction/report data; remove invalid API example | B18 or later |
| Home preview | Static markers and partially outdated model copy | Label preview, update feature wording, optionally use availability/map endpoint | B16 cleanup |
| Global sidebar | Scope mismatch with real wildfire controls | Clarify per-module ownership or make controls route-aware | B16 cleanup |

## 11. Recommended next actions

### P0 — Advisor-demo safety

- Keep `/yangin` and `/harita` as the primary demonstration routes.
- Add clear prototype/static labels or temporarily de-emphasize pages that look real but are not.
- Remove or disable the twelve no-op actions.
- Clarify that sidebar controls do not drive the real wildfire pages.
- Correct the home-page NDVI statement and static-map presentation.

### P1 — B16 frontend cleanup

- Resolve visible text encoding/formatting issues if they reproduce in the browser.
- Make page-level model mode and real-output labels visually consistent.
- Scope the global target selector to supported modules.
- Decide whether static/unfinished navigation items should be marked “yakında” or hidden for the advisor demo.

### P2 — B17 integrated-risk decision

- Audit the thesis requirement for integrated risk.
- Define whether `/predict/combined` should consume the B11 real wildfire result.
- Do not reuse the current legacy probability fields as if they were B11 outputs.

### P3 — B18 report/export decision

- Define whether reports include real wildfire outputs.
- Align frontend and backend report request schemas.
- Implement CSV/PDF only after source data and persistence/export rules are explicit.
- Remove the non-existing risk-summary API example.

### P4 — Project-wide hygiene

- Address existing CRLF/Prettier lint debt separately.
- Review static metadata endpoints and hard-coded sidebar lists.
- Add route-level tests for the two demo-critical real flows.

## Pending thesis document comparison

The thesis document was not identified as an authoritative source during this frontend/backend code audit. After it is supplied or located, every promised capability should be compared against the implementation without inferring requirements from UI labels alone.

| Thesis-promised feature | Frontend page/component | Backend endpoint/data source | Current implementation status | Gap | Recommended action | Priority |
|---|---|---|---|---|---|---|
|  |  |  |  |  |  |  |

## Audit scope and non-modification statement

This phase inspected frontend and backend source files and added documentation only. It did not change runtime code, endpoint behavior, prediction logic, model configuration, database schema, or persistence behavior.
