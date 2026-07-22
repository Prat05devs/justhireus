export type { ApiFetch, ContactLookup, FormReadResult, GraphStats, KeywordCoverage, Lead } from "../types";

export type WSMessage =
  | { type: "heartbeat"; status: string; beat: number; uptime_seconds: number; timestamp: string }
  | { type: "agent"; event?: string; msg?: string; job_id?: string; [key: string]: unknown }
  | { type: "LEAD_UPDATED"; data: import("../types").Lead }
  | { type: "HOT_X_LEAD"; data: import("../types").Lead }
  | {
      type: `${"ACCOUNT" | "OPPORTUNITY" | "CONTACT" | "CASE_STUDY" | "AGENCY_PROFILE" | "INTERACTION" | "SUPPRESSION" | "CAMPAIGN" | "WEBSITE_AUDIT"}_${string}`;
      data?: Record<string, unknown>;
    };
