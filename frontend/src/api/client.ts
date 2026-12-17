export type User = {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
};

export type WeeklyFileRead = {
  id: string;
  week_iso: string;
  version: number;
  status: string;
  original_filename: string;
  file_size_bytes: number;
  uploaded_at: string;
  processed_at: string | null;
  validation_errors: unknown;
};

export type WeeklyUploadResponse = {
  weekly_file: WeeklyFileRead;
  line_count: number;
  order_count: number;
  cash_days: number;
};

export type ModelInfo = {
  model_id: string;
  version: number;
  target: string;
  features: string[];
  alpha: number;
  delta: number;
  trained_until: string | null;
  validation_total_cost: number | null;
};

export type PredictionResponse = {
  week_iso: string;
  target_week_iso: string;
  target: string;
  cash_projection: number;
  model_id: string;
  model_version: number;
  generated_at: string;
};

export type PlanItem = {
  id: string;
  raw_order_id: string;
  external_order_id: string;
  action: "comprar" | "financiar" | "postergar";
  cost: number;
  sale_amount: number;
  margin: number;
  selected: boolean;
  reason: string | null;
};

export type PurchasePlan = {
  id: string;
  feature_week_iso: string;
  target_week_iso: string;
  weekly_file_id: string;
  cash_projection: number;
  sobrecosto_estimado: number;
  margen_no_realizado_estimado: number;
  costo_total_estimado: number;
  nivel_atencion: number | null;
  status: string;
  model_version: number;
  created_by: string;
  created_at: string;
  updated_at: string;
  items: PlanItem[];
};

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const TOKEN_KEY = "dfl_access_token";

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly detail?: unknown,
  ) {
    super(message);
  }
}

export function getToken(): string | null {
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  window.localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getToken();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });
  if (!response.ok) {
    let detail: unknown = null;
    try {
      detail = await response.json();
    } catch {
      detail = null;
    }
    throw new ApiError(
      errorMessage(detail) ?? `API respondió con estado ${response.status}`,
      response.status,
      detail,
    );
  }
  return response.json() as Promise<T>;
}

function errorMessage(detail: unknown): string | null {
  if (typeof detail === "string") {
    return detail;
  }
  if (detail && typeof detail === "object" && "detail" in detail) {
    const value = (detail as { detail?: unknown }).detail;
    if (typeof value === "string") {
      return value;
    }
    if (Array.isArray(value)) {
      return value.join(" ");
    }
  }
  return null;
}

export async function login(
  username: string,
  password: string,
): Promise<{ access_token: string; user: User }> {
  return request("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export async function getMe(): Promise<User> {
  return request("/api/v1/auth/me");
}

export async function getActiveModel(): Promise<ModelInfo> {
  return request("/api/v1/models/active");
}

export async function uploadWeeklyFile(
  weekIso: string,
  file: File,
): Promise<WeeklyUploadResponse> {
  const body = new FormData();
  body.append("week_iso", weekIso);
  body.append("file", file);
  return request("/api/v1/weekly-files", { method: "POST", body });
}

export async function predictCash(
  weekIso: string,
): Promise<PredictionResponse> {
  return request(`/api/v1/weeks/${weekIso}/predict-cash`, {
    method: "POST",
  });
}

export async function generatePlan(
  featureWeekIso: string,
): Promise<PurchasePlan> {
  return request("/api/v1/plans", {
    method: "POST",
    body: JSON.stringify({ feature_week_iso: featureWeekIso }),
  });
}

export async function decidePlan(
  planId: string,
  decision: "approved" | "adjusted" | "rejected",
  comment?: string,
): Promise<PurchasePlan> {
  return request(`/api/v1/plans/${planId}/decisions`, {
    method: "POST",
    body: JSON.stringify({ decision, comment }),
  });
}

export async function downloadTemplate(): Promise<Blob> {
  const token = getToken();
  const response = await fetch(`${API_BASE_URL}/api/v1/weekly-files/template`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!response.ok) {
    throw new ApiError("No se pudo descargar la plantilla", response.status);
  }
  return response.blob();
}
