const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

type HttpMethod = "GET" | "POST";

interface ApiRequestOptions<TBody> {
  method?: HttpMethod;
  body?: TBody;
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

    if (errorText) {
      try {
        const errorBody = JSON.parse(errorText);
        if (typeof errorBody?.detail === "string") {
          errorMessage = errorBody.detail;
        } else {
          errorMessage = errorText;
        }
      } catch {
        errorMessage = errorText;
      }
    }

    throw new Error(errorMessage);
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

export interface CombinedPredictionResponse {
  input: CombinedPredictionRequest;
  drought: DroughtPredictionResult;
  wildfire: WildfirePredictionResult;
  main_factors: string[];
  summary: string;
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
