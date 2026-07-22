import type { SourceIntent, SourceIntentOffer } from "../../types";

export const OFFER_LABELS: Record<SourceIntentOffer, string> = {
  website: "Website",
  mobile_app: "Mobile app",
  web_app: "Web app",
  custom_software: "Custom software",
  chatbot_ai: "Chatbot / AI",
  automation_integration: "Automation / integration",
  modernization: "Modernization",
  delivery_partnership: "Delivery partnership",
  unknown: "Needs review",
};

export const FRESHNESS_LABELS: Record<SourceIntent["freshness_status"], string> = {
  hot: "Hot · 7 days",
  fresh: "Fresh · 30 days",
  recent: "Recent · 60 days",
  date_unverified: "Date unverified",
  stale: "Stale",
  expired: "Deadline passed",
};

export function titleCase(value: string): string {
  return value.replace(/_/g, " ").replace(/\b\w/g, letter => letter.toUpperCase());
}

export function formatDate(value: string): string {
  if (!value) return "Date unknown";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(date);
}

export function budgetLabel(intent: SourceIntent): string {
  return intent.budget_text || "Budget not stated";
}
