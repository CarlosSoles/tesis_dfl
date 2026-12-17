export type User = {
  id: string;
  username: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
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
  registry_id: string | null;
  model_id: string;
  version: number;
  target: string;
  features: string[];
  alpha: number;
  delta: number;
  trained_until: string | null;
  validation_total_cost: number | null;
};

export type ModelVersion = {
  id: string;
  model_id: string;
  version: number;
  path: string;
  checksum: string;
  target: string;
  alpha: number | null;
  delta: number | null;
  trained_until: string | null;
  validation_total_cost: number | null;
  is_active: boolean;
  created_at: string;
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

export type PredictionHistory = {
  id: string;
  feature_week_iso: string;
  target_week_iso: string;
  target: string;
  cash_projection: number;
  model_id: string;
  model_version: number;
  created_by: string;
  created_at: string;
};

export type PlanningContext = {
  feature_week_iso: string;
  target_week_iso: string;
  features_available: boolean;
  target_file_available: boolean;
  target_order_count: number;
  model_id: string | null;
  model_version: number | null;
};

export type PlanAction = "comprar" | "financiar" | "postergar";

export type PlanItem = {
  id: string;
  raw_order_id: string;
  external_order_id: string;
  original_action: PlanAction | null;
  action: PlanAction;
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
  original_sobrecosto_estimado: number | null;
  original_margen_no_realizado_estimado: number | null;
  original_costo_total_estimado: number | null;
  original_nivel_atencion: number | null;
  adjusted_at: string | null;
  status: string;
  model_version: number;
  created_by: string;
  created_at: string;
  updated_at: string;
  items: PlanItem[];
};

export type PurchasePlanSummary = Omit<PurchasePlan, "items">;

export type AuditLog = {
  id: string;
  user_id: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  details: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
};

export type UserCreateInput = {
  username: string;
  email: string;
  full_name: string;
  password: string;
  role: string;
  is_active: boolean;
};

export type UserUpdateInput = {
  email?: string;
  full_name?: string;
  role?: string;
  is_active?: boolean;
};
