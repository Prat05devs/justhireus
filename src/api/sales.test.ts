import { describe, expect, it } from "vitest";
import type { AgencyProfile, ApiFetch } from "../types";
import { createSalesAccount, createSalesCampaign, discoverCampaignClients, listSalesActivity, runWebsiteAudit, saveAgencyProfile, saveGooglePlacesKey, scanTEDOpportunities, scanWordPressJobs, updateSalesOpportunity } from "./sales";

const profile: AgencyProfile = {
  agency_id: "default",
  name: "Example Agency",
  summary: "Product engineering partner",
  website: "https://agency.example",
  locations: ["India"],
  time_zones: ["Asia/Kolkata"],
  services: ["Web applications"],
  technologies: ["React", "Python"],
  industries: ["B2B SaaS"],
  preferred_markets: ["United States"],
  minimum_project_value: 10_000,
  preferred_project_value: 25_000,
  currencies: ["USD"],
  delivery_capacity: "Two delivery pods",
  engagement_models: ["Fixed scope"],
  differentiators: ["Senior-led delivery"],
  exclusions: ["Gambling"],
};

describe("sales API", () => {
  it("sends only writable agency-profile fields", async () => {
    let requestBody: Record<string, unknown> = {};
    const api: ApiFetch = async (_path, options) => {
      requestBody = JSON.parse(String(options?.body));
      return new Response(JSON.stringify(profile), { status: 200 });
    };
    const profileWithServerFields = {
      ...profile,
      created_at: "2026-07-13T00:00:00Z",
      updated_at: "2026-07-13T00:00:00Z",
    } as AgencyProfile;

    await saveAgencyProfile(api, profileWithServerFields);

    expect(requestBody).toEqual(profile);
    expect(requestBody).not.toHaveProperty("created_at");
    expect(requestBody).not.toHaveProperty("updated_at");
  });

  it("surfaces backend validation details", async () => {
    const api: ApiFetch = async () => new Response(JSON.stringify({ detail: "domain or website_url is required" }), {
      status: 422,
      headers: { "Content-Type": "application/json" },
    });

    await expect(createSalesAccount(api, { name: "No Domain" })).rejects.toThrow("domain or website_url is required");
  });

  it("loads activity and patches opportunity details through authenticated API fetch", async () => {
    const calls: { path: string; method?: string; body?: unknown }[] = [];
    const api: ApiFetch = async (path, options) => {
      calls.push({ path, method: options?.method, body: options?.body });
      if (path.includes("activity")) return new Response(JSON.stringify([{ event_id: 1, event_type: "account_created" }]), { status: 200 });
      return new Response(JSON.stringify({ opportunity_id: "opp_1", next_action: "Run audit" }), { status: 200 });
    };

    const activity = await listSalesActivity(api);
    await updateSalesOpportunity(api, "opp_1", { next_action: "Run audit" });

    expect(activity[0].event_type).toBe("account_created");
    expect(calls[0].path).toBe("/api/v1/sales/activity?limit=300");
    expect(calls[1]).toMatchObject({ path: "/api/v1/sales/opportunities/opp_1", method: "PATCH" });
    expect(JSON.parse(String(calls[1].body))).toEqual({ next_action: "Run audit" });
  });

  it("creates campaigns and requests versioned website audits", async () => {
    const calls: { path: string; options?: RequestInit & { timeoutMs?: number } }[] = [];
    const api: ApiFetch = async (path, options) => {
      calls.push({ path, options });
      if (path.includes("campaigns")) return new Response(JSON.stringify({ campaign_id: "campaign_1" }), { status: 201 });
      return new Response(JSON.stringify({ audit_id: "audit_1", version: 1, status: "completed" }), { status: 201 });
    };

    await createSalesCampaign(api, { name: "US campaign", countries: ["United States"] });
    const audit = await runWebsiteAudit(api, "acct_1", "campaign_1");

    expect(calls[0].path).toBe("/api/v1/sales/campaigns");
    expect(calls[0].options?.method).toBe("POST");
    expect(calls[1].path).toBe("/api/v1/sales/accounts/acct_1/audits");
    expect(JSON.parse(String(calls[1].options?.body))).toEqual({ campaign_id: "campaign_1" });
    expect(calls[1].options?.timeoutMs).toBe(120000);
    expect(audit.version).toBe(1);
  });

  it("keeps the Places key in a settings request and returns transient discovery results", async () => {
    const calls: { path: string; body?: unknown; timeoutMs?: number }[] = [];
    const api: ApiFetch = async (path, options) => {
      calls.push({ path, body: options?.body, timeoutMs: options?.timeoutMs });
      if (path.includes("providers")) return new Response(JSON.stringify({ configured: true, source: "local_settings" }), { status: 200 });
      return new Response(JSON.stringify({ provider: "google_places", campaign_id: "campaign_1", queries: [], results: [], errors: [], transient: true, storage_notice: "Transient" }), { status: 200 });
    };

    await saveGooglePlacesKey(api, "secret-key");
    const discovery = await discoverCampaignClients(api, "campaign_1", 30);

    expect(JSON.parse(String(calls[0].body))).toEqual({ api_key: "secret-key" });
    expect(calls[1]).toMatchObject({ path: "/api/v1/sales/campaigns/campaign_1/discover", timeoutMs: 90000 });
    expect(discovery.transient).toBe(true);
  });

  it("starts an unauthenticated EU TED scan with a bounded request", async () => {
    const calls: { path: string; options?: RequestInit & { timeoutMs?: number } }[] = [];
    const api: ApiFetch = async (path, options) => {
      calls.push({ path, options });
      return new Response(JSON.stringify({
        batch: { accepted_count: 2, duplicate_count: 1, rejected_count: 0 },
        discovery: { provider: "eu-ted", errors: [], query: "PC = 722*", published_from: "20260701", total_notice_count: 3 },
      }), { status: 201 });
    };

    const result = await scanTEDOpportunities(api, 21, 50);

    expect(calls[0].path).toBe("/api/v1/sales/sources/eu-ted/scan");
    expect(calls[0].options?.method).toBe("POST");
    expect(calls[0].options?.timeoutMs).toBe(120000);
    expect(JSON.parse(String(calls[0].options?.body))).toEqual({ days: 21, max_results: 50 });
    expect(result.discovery.provider).toBe("eu-ted");
  });

  it("starts a keyless WordPress Jobs project scan", async () => {
    const calls: { path: string; options?: RequestInit & { timeoutMs?: number } }[] = [];
    const api: ApiFetch = async (path, options) => {
      calls.push({ path, options });
      return new Response(JSON.stringify({
        batch: { accepted_count: 3, duplicate_count: 0, rejected_count: 0 },
        discovery: { provider: "wordpress-jobs", errors: [], feed_url: "https://jobs.wordpress.net/feed/", feed_item_count: 10, project_count: 3 },
      }), { status: 201 });
    };

    const result = await scanWordPressJobs(api, 30);

    expect(calls[0].path).toBe("/api/v1/sales/sources/wordpress-jobs/scan");
    expect(calls[0].options?.method).toBe("POST");
    expect(calls[0].options?.timeoutMs).toBe(120000);
    expect(JSON.parse(String(calls[0].options?.body))).toEqual({ max_results: 30 });
    expect(result.discovery.project_count).toBe(3);
  });
});
