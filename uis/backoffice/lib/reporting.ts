import { authFetch, readApiResponse } from "@/lib/auth";

export type MonthlyClinicSupplyRow = {
  clinic_id: string;
  country: "US" | "UK";
  total_supply_cost: number;
  supply_consumption_count: number;
  critical_stockout_count: number;
  expiry_risk_count: number;
  currency: "USD" | "GBP";
};

export type MonthlyClinicSupplyReport = {
  month_start: string;
  clinics: MonthlyClinicSupplyRow[];
};

export async function getMonthlyClinicSupplyReport(monthStart?: string): Promise<MonthlyClinicSupplyReport> {
  const query = monthStart ? `?month_start=${encodeURIComponent(monthStart)}` : "";
  const response = await authFetch(`/reporting/monthly-clinic-supply-performance${query}`);
  return readApiResponse<MonthlyClinicSupplyReport>(
    response,
    "Unable to load monthly supply reporting. Check your connection and try again.",
  );
}
