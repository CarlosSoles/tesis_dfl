import { request } from "./client";
import type {
  AuditLog,
  ModelVersion,
  PlanningContext,
  PredictionHistory,
  PurchasePlan,
  PurchasePlanSummary,
  User,
  UserCreateInput,
  UserUpdateInput,
  WeeklyFileRead,
} from "./types";

export async function getModels(): Promise<ModelVersion[]> {
  return request("/api/v1/models");
}

export async function activateModel(recordId: string): Promise<ModelVersion> {
  return request(`/api/v1/models/${recordId}/activate`, { method: "POST" });
}

export async function listWeeklyFiles(limit = 50): Promise<WeeklyFileRead[]> {
  return request(`/api/v1/weekly-files?limit=${limit}`);
}

export async function getPredictionHistory(limit = 50): Promise<PredictionHistory[]> {
  return request(`/api/v1/predictions?limit=${limit}`);
}

export async function getPlanningContext(weekIso: string): Promise<PlanningContext> {
  return request(`/api/v1/weeks/${weekIso}/planning-context`);
}

export async function listPlans(): Promise<PurchasePlanSummary[]> {
  return request("/api/v1/plans?limit=50");
}

export async function getPlan(planId: string): Promise<PurchasePlan> {
  return request(`/api/v1/plans/${planId}`);
}

export async function adjustPlan(
  planId: string,
  items: Array<{ item_id: string; action: string }>,
): Promise<PurchasePlan> {
  return request(`/api/v1/plans/${planId}/items`, {
    method: "PATCH",
    body: JSON.stringify({ items }),
  });
}

export async function listUsers(): Promise<User[]> {
  return request("/api/v1/users");
}

export async function createUser(payload: UserCreateInput): Promise<User> {
  return request("/api/v1/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateUser(userId: string, payload: UserUpdateInput): Promise<User> {
  return request(`/api/v1/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function resetUserPassword(userId: string, password: string): Promise<User> {
  return request(`/api/v1/users/${userId}/reset-password`, {
    method: "POST",
    body: JSON.stringify({ password }),
  });
}

export async function listAuditLogs(limit = 100): Promise<AuditLog[]> {
  return request(`/api/v1/audit-logs?limit=${limit}`);
}
