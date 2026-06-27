// Typed client for the FleetMind backend.

export type HealthBand = "healthy" | "aging" | "end_of_life";

export interface AssetSummary {
  id: string;
  name: string;
  vehicle_type: string;
  region: string;
  chemistry: string;
  soh: number; // 0-1
  soh_band: HealthBand;
  rul_days: number;
  rul_efc: number;
  efc_total: number;
  age_days: number;
  dominant_driver: string;
  horizon_capped: boolean;
}

export interface FleetResponse {
  assets: AssetSummary[];
  meta: {
    fleet_size: number;
    fleet_soh_avg: number;
    at_risk_count: number;
    end_of_life_count: number;
  };
}

export interface SohPoint {
  day: number;
  efc: number;
  soh_observed?: number | null;
  soh_true?: number | null;
  soh_predicted?: number | null;
}

export interface AssetDetail {
  summary: AssetSummary;
  fit: { a: number; n: number; rmse: number };
  fade_breakdown: {
    cycle_loss: number;
    calendar_loss: number;
    cycle_share: number | null;
  };
  history: SohPoint[];
  projection: SohPoint[];
  recommendations: string[];
  brief: string;
}

export interface WorkOrder {
  asset_id: string;
  name: string;
  region: string;
  chemistry: string;
  soh: number;
  rul_days: number;
  eol_day: number;
  action: string;
  recommended_start_day: number;
  service_days: number;
  completion_day: number;
  overdue: boolean;
  priority: number;
  driver: string;
}

export interface MaintenanceResponse {
  work_orders: WorkOrder[];
  meta: {
    fleet_size: number;
    scheduled: number;
    overdue: number;
    service_bays: number;
    parts_lead_days: number;
    service_days: number;
    queue_clears_day: number;
    reactive_first_action_day: number;
    predictive_first_warning_day: number;
  };
  plan: string;
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000/api";

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`GET ${path} failed (${res.status})`);
  return res.json();
}

export function fetchFleet(): Promise<FleetResponse> {
  return getJSON<FleetResponse>("/fleet");
}

export function fetchAsset(id: string, brief = false): Promise<AssetDetail> {
  return getJSON<AssetDetail>(`/asset/${id}${brief ? "?brief=true" : ""}`);
}

export function fetchMaintenance(): Promise<MaintenanceResponse> {
  return getJSON<MaintenanceResponse>("/maintenance?plan=true");
}
