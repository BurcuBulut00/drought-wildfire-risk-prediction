const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

type HttpMethod = "GET" | "POST";

interface ApiRequestOptions<TBody> {
  method?: HttpMethod;
  body?: TBody;
}

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly detail?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function apiRequest<TResponse, TBody = unknown>(
  endpoint: string,
  options: ApiRequestOptions<TBody> = {},
): Promise<TResponse> {
  const { method = "GET", body } = options;

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method,
    headers: {
      "Content-Type": "application/json",
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (!response.ok) {
    let errorMessage = `Backend request failed: ${response.status} ${response.statusText}`;
    const errorText = await response.text();
    let errorDetail: unknown = errorText || undefined;

    if (errorText) {
      try {
        const errorBody = JSON.parse(errorText);
        errorDetail = errorBody?.detail ?? errorBody;
        if (typeof errorBody?.detail === "string") {
          errorMessage = errorBody.detail;
        } else if (Array.isArray(errorBody?.detail)) {
          errorMessage = errorBody.detail
            .map((item: { msg?: string }) => item?.msg)
            .filter(Boolean)
            .join(" ");
        } else {
          errorMessage = errorText;
        }
      } catch {
        errorMessage = errorText;
      }
    }

    throw new ApiError(response.status, errorMessage, errorDetail);
  }

  return response.json() as Promise<TResponse>;
}

export interface CombinedPredictionRequest {
  province: string;
  basin: string;
  year: number;
  month: number;
}

export interface DroughtPredictionResult {
  risk_score: number;
  risk_label: string;
  target: string;
}

export interface WildfirePredictionResult {
  fire_occurrence_probability: number;
  large_fire_probability: number;
  burned_area_regime: string;
  risk_level: string;
}

export type LocalFeatureValue = string | number | boolean | null;

export interface LocalRegionData {
  region_id: string;
  province: string;
  basin: string;
  geographic_region: string;
  latitude: number;
  longitude: number;
}

export interface LocalFeaturesUsed {
  drought: Record<string, LocalFeatureValue>;
  wildfire: Record<string, LocalFeatureValue>;
}

export interface CombinedPredictionResponse {
  input: CombinedPredictionRequest;
  drought: DroughtPredictionResult;
  wildfire: WildfirePredictionResult;
  main_factors: string[];
  summary: string;
  data_source?: string | null;
  region?: LocalRegionData | null;
  features_used?: LocalFeaturesUsed | null;
}

export interface RegionItem {
  province: string;
  basin: string;
  lat: number;
  lng: number;
}

interface RegionsResponse {
  regions: RegionItem[];
}

export interface YearsResponse {
  years: number[];
}

export interface MonthItem {
  value: number;
  name: string;
}

export interface MonthsResponse {
  months: MonthItem[];
}

export interface HealthResponse {
  status: string;
  service?: string;
  message?: string;
  version?: string;
}

export interface ReportGenerateRequest {
  province: string;
  basin: string;
  year: number;
  month: number;
  prediction_result?: CombinedPredictionResponse;
}

export interface ReportGenerateResponse {
  report?: string;
  report_text?: string;
  summary?: string;
  [key: string]: unknown;
}

export type WildfireModelMode = "mock" | "real";

const configuredWildfireModelMode = import.meta.env.VITE_WILDFIRE_MODEL_MODE?.toLowerCase();

export const DEFAULT_WILDFIRE_MODEL_MODE: WildfireModelMode =
  configuredWildfireModelMode === "mock" || configuredWildfireModelMode === "real"
    ? configuredWildfireModelMode
    : "real";

export interface WildfireAvailabilityCity {
  il: string;
  has_coordinates: boolean;
  latitude: number | null;
  longitude: number | null;
  available_months: number[];
  has_drought_result: boolean;
}

export interface WildfireAvailabilityResponse {
  source_tables: string[];
  available_years: number[];
  available_months_by_year: Record<string, number[]>;
  selected_year: number | null;
  available_city_count: number;
  cities: WildfireAvailabilityCity[];
  model_mode: "mock";
  is_real_model_output: false;
  prediction_persisted: false;
  warning: string;
}

export interface WildfirePredictionRequestBase {
  start_year: number;
  start_month: number;
  model_mode?: WildfireModelMode;
}

export interface WildfireByProvinceRequest extends WildfirePredictionRequestBase {
  il: string;
}

export interface WildfireByLocationRequest extends WildfirePredictionRequestBase {
  latitude: number;
  longitude: number;
}

export interface WildfireByAddressRequest extends WildfirePredictionRequestBase {
  address: string;
}

export interface WildfireTargetMonth {
  year: number;
  month: number;
}

interface WildfireMonthlyPredictionBase {
  il: string;
  year: number;
  month: number;
  drought_risk_score: number;
  drought_risk_category: string;
  kuraklik_olasilik_skoru: number;
  kuraklik_sentetik_mi: 0;
  feature_count: number;
  duplicate_count: number | null;
  duplicate_resolution: string | null;
  prediction_persisted: false;
}

export interface WildfireMonthlyMockPrediction extends WildfireMonthlyPredictionBase {
  model_ready: false;
  model_mode: "mock";
  is_real_model_output: false;
  mock_wildfire_risk_score: number;
  mock_risk_category: "MOCK_ONLY";
  message: string;
}

export interface WildfireMonthlyRealPrediction extends WildfireMonthlyPredictionBase {
  model_ready: true;
  model_mode: "real";
  model_name: "LogisticRegression";
  model_target: "Fire_Occurrence_1_0";
  threshold_used: number;
  wildfire_probability: number;
  wildfire_prediction_1_0: 0 | 1;
  wildfire_risk_score: number;
  risk_category: string;
  is_real_model_output: true;
}

export type WildfireMonthlyPrediction =
  | WildfireMonthlyMockPrediction
  | WildfireMonthlyRealPrediction;

export interface WildfireNext3MonthsResponse {
  il: string;
  start_year: number;
  start_month: number;
  target_months: WildfireTargetMonth[];
  results: WildfireMonthlyPrediction[];
  model_mode: WildfireModelMode;
  is_real_model_output: boolean;
  prediction_persisted: false;
  warning: string;
}

export interface WildfireResolvedLocation {
  resolved_il: string;
  latitude: number;
  longitude: number;
  distance_km: number;
  source: "city_coordinates";
}

export interface WildfireResolvedAddress {
  input_type: "address";
  input_address: string;
  resolved_il: string;
  latitude: number;
  longitude: number;
  source: "city_coordinates";
  resolution_method: "province_name_match";
  geocoded_exact_address: false;
  used_city_center_coordinates: true;
  warning: string;
}

export interface WildfireByLocationResponse {
  resolved_location: WildfireResolvedLocation;
  prediction: WildfireNext3MonthsResponse;
}

export interface WildfireByAddressResponse {
  resolved_location: WildfireResolvedAddress;
  prediction: WildfireNext3MonthsResponse;
}

export function getHealth(): Promise<HealthResponse> {
  return apiRequest<HealthResponse>("/health");
}

export async function getRegions(): Promise<RegionItem[]> {
  const response = await apiRequest<RegionsResponse>("/metadata/regions");
  return response.regions;
}

export function getYears(): Promise<YearsResponse> {
  return apiRequest<YearsResponse>("/metadata/years");
}

export function getMonths(): Promise<MonthsResponse> {
  return apiRequest<MonthsResponse>("/metadata/months");
}

export function predictCombined(
  payload: CombinedPredictionRequest,
): Promise<CombinedPredictionResponse> {
  return apiRequest<CombinedPredictionResponse, CombinedPredictionRequest>("/predict/combined", {
    method: "POST",
    body: payload,
  });
}

export function generateReport(payload: ReportGenerateRequest): Promise<ReportGenerateResponse> {
  return apiRequest<ReportGenerateResponse, ReportGenerateRequest>("/report/generate", {
    method: "POST",
    body: payload,
  });
}

export function getWildfireAvailability(year?: number): Promise<WildfireAvailabilityResponse> {
  const query = year === undefined ? "" : `?year=${encodeURIComponent(year)}`;
  return apiRequest<WildfireAvailabilityResponse>(`/predict/forest-fire/availability${query}`);
}

export function predictWildfireByProvince(
  payload: WildfireByProvinceRequest,
): Promise<WildfireNext3MonthsResponse> {
  return apiRequest<WildfireNext3MonthsResponse, WildfireByProvinceRequest>(
    "/predict/forest-fire/next-3-months",
    {
      method: "POST",
      body: {
        ...payload,
        model_mode: payload.model_mode ?? DEFAULT_WILDFIRE_MODEL_MODE,
      },
    },
  );
}

export function predictWildfireByLocation(
  payload: WildfireByLocationRequest,
): Promise<WildfireByLocationResponse> {
  return apiRequest<WildfireByLocationResponse, WildfireByLocationRequest>(
    "/predict/forest-fire/by-location",
    {
      method: "POST",
      body: {
        ...payload,
        model_mode: payload.model_mode ?? DEFAULT_WILDFIRE_MODEL_MODE,
      },
    },
  );
}

export function predictWildfireByAddress(
  payload: WildfireByAddressRequest,
): Promise<WildfireByAddressResponse> {
  return apiRequest<WildfireByAddressResponse, WildfireByAddressRequest>(
    "/predict/forest-fire/by-address",
    {
      method: "POST",
      body: {
        ...payload,
        model_mode: payload.model_mode ?? DEFAULT_WILDFIRE_MODEL_MODE,
      },
    },
  );
}
