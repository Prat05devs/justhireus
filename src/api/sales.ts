import type {
  AgencyProfile,
  ApiFetch,
  CampaignDiscoveryResult,
  CaseStudy,
  ImportBatch,
  IntentImportResult,
  SalesAccount,
  SalesCampaign,
  SalesContact,
  SalesEvent,
  SalesInteraction,
  SalesOpportunity,
  SourceIntent,
  WebsiteAudit,
} from "../types";

interface SAMDiscoveryMetadata {
  provider: "sam.gov";
  errors: string[];
  queries: string[];
  posted_from: string;
  posted_to: string;
}

interface TEDDiscoveryMetadata {
  provider: "eu-ted";
  errors: string[];
  query: string;
  published_from: string;
  total_notice_count: number | null;
}

interface WordPressDiscoveryMetadata {
  provider: "wordpress-jobs";
  errors: string[];
  feed_url: string;
  feed_item_count: number;
  project_count: number;
}

type IntentScanResult<TDiscovery> = IntentImportResult & { discovery: TDiscovery };

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const detail = await response.json().then(value => value.detail).catch(() => "");
    throw new Error(detail || `Sales API request failed (${response.status})`);
  }
  return response.json() as Promise<T>;
}

export async function listSalesAccounts(api: ApiFetch, signal?: AbortSignal) {
  return readJson<SalesAccount[]>(await api("/api/v1/sales/accounts", { signal }));
}

export async function listSalesOpportunities(api: ApiFetch, signal?: AbortSignal) {
  return readJson<SalesOpportunity[]>(await api("/api/v1/sales/opportunities", { signal }));
}

export async function getAgencyProfile(api: ApiFetch, signal?: AbortSignal) {
  const response = await api("/api/v1/sales/agency-profile/default", { signal });
  if (response.status === 404) return null;
  return readJson<AgencyProfile>(response);
}

export async function listCaseStudies(api: ApiFetch, signal?: AbortSignal) {
  return readJson<CaseStudy[]>(await api("/api/v1/sales/case-studies", { signal }));
}

export async function listSalesActivity(api: ApiFetch, signal?: AbortSignal) {
  return readJson<SalesEvent[]>(await api("/api/v1/sales/activity?limit=300", { signal }));
}

export async function listSalesContacts(api: ApiFetch, accountId: string, signal?: AbortSignal) {
  return readJson<SalesContact[]>(await api(`/api/v1/sales/accounts/${accountId}/contacts`, { signal }));
}

export async function listSalesInteractions(api: ApiFetch, opportunityId: string, signal?: AbortSignal) {
  return readJson<SalesInteraction[]>(await api(`/api/v1/sales/opportunities/${opportunityId}/interactions`, { signal }));
}

export async function listSalesCampaigns(api: ApiFetch, signal?: AbortSignal) {
  return readJson<SalesCampaign[]>(await api("/api/v1/sales/campaigns", { signal }));
}

export async function listWebsiteAudits(api: ApiFetch, signal?: AbortSignal) {
  return readJson<WebsiteAudit[]>(await api("/api/v1/sales/audits?limit=300", { signal }));
}

export async function saveAgencyProfile(api: ApiFetch, profile: AgencyProfile) {
  const payload: AgencyProfile = {
    agency_id: profile.agency_id,
    name: profile.name,
    summary: profile.summary,
    website: profile.website,
    locations: profile.locations,
    time_zones: profile.time_zones,
    services: profile.services,
    technologies: profile.technologies,
    industries: profile.industries,
    preferred_markets: profile.preferred_markets,
    minimum_project_value: profile.minimum_project_value,
    preferred_project_value: profile.preferred_project_value,
    currencies: profile.currencies,
    delivery_capacity: profile.delivery_capacity,
    engagement_models: profile.engagement_models,
    differentiators: profile.differentiators,
    exclusions: profile.exclusions,
  };
  return readJson<AgencyProfile>(await api("/api/v1/sales/agency-profile", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function createCaseStudy(api: ApiFetch, payload: Record<string, unknown>) {
  return readJson<CaseStudy>(await api("/api/v1/sales/case-studies", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function createSalesAccount(api: ApiFetch, payload: Record<string, unknown>) {
  return readJson<SalesAccount & { deduplicated: boolean }>(await api("/api/v1/sales/accounts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function createSalesOpportunity(api: ApiFetch, payload: Record<string, unknown>) {
  return readJson<SalesOpportunity>(await api("/api/v1/sales/opportunities", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function updateSalesOpportunity(api: ApiFetch, opportunityId: string, payload: Record<string, unknown>) {
  return readJson<SalesOpportunity>(await api(`/api/v1/sales/opportunities/${opportunityId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function createSalesContact(api: ApiFetch, payload: Record<string, unknown>) {
  return readJson<SalesContact & { deduplicated: boolean }>(await api("/api/v1/sales/contacts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function createSalesInteraction(api: ApiFetch, payload: Record<string, unknown>) {
  return readJson<SalesInteraction>(await api("/api/v1/sales/interactions", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function createSalesCampaign(api: ApiFetch, payload: Record<string, unknown>) {
  return readJson<SalesCampaign>(await api("/api/v1/sales/campaigns", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function updateSalesCampaign(api: ApiFetch, campaignId: string, payload: Record<string, unknown>) {
  return readJson<SalesCampaign>(await api(`/api/v1/sales/campaigns/${campaignId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function runWebsiteAudit(api: ApiFetch, accountId: string, campaignId = "") {
  return readJson<WebsiteAudit>(await api(`/api/v1/sales/accounts/${accountId}/audits`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ campaign_id: campaignId || null }),
    timeoutMs: 120000,
  }));
}

export async function getGooglePlacesStatus(api: ApiFetch) {
  return readJson<{ configured: boolean; source: string }>(await api("/api/v1/sales/providers/google-places"));
}

export async function saveGooglePlacesKey(api: ApiFetch, apiKey: string) {
  return readJson<{ configured: boolean; source: string }>(await api("/api/v1/sales/providers/google-places", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ api_key: apiKey }),
  }));
}

export async function discoverCampaignClients(api: ApiFetch, campaignId: string, maxResults = 20) {
  return readJson<CampaignDiscoveryResult>(await api(`/api/v1/sales/campaigns/${campaignId}/discover`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ max_results: maxResults }),
    timeoutMs: 90000,
  }));
}

export async function updateOpportunityStage(api: ApiFetch, opportunityId: string, stage: string, reason = "") {
  return readJson<SalesOpportunity>(await api(`/api/v1/sales/opportunities/${opportunityId}/stage`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ stage, reason }),
  }));
}

export async function listSourceIntents(api: ApiFetch, signal?: AbortSignal) {
  return readJson<SourceIntent[]>(await api("/api/v1/sales/source-intents?limit=1000", { signal }));
}

export async function listIntentImportBatches(api: ApiFetch, signal?: AbortSignal) {
  return readJson<ImportBatch[]>(await api("/api/v1/sales/import-batches?limit=100", { signal }));
}

export async function importIntentFile(api: ApiFetch, sourceName: string, file: File) {
  const body = new FormData();
  body.set("source_name", sourceName);
  body.set("file", file);
  return readJson<IntentImportResult>(await api("/api/v1/sales/imports/file", {
    method: "POST",
    body,
    timeoutMs: 60000,
  }));
}

export async function importIntentPaste(api: ApiFetch, sourceName: string, text: string) {
  return readJson<IntentImportResult>(await api("/api/v1/sales/imports/paste", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ source_name: sourceName, text }),
  }));
}

export async function updateSourceIntent(api: ApiFetch, intentId: string, payload: Record<string, unknown>) {
  return readJson<SourceIntent>(await api(`/api/v1/sales/source-intents/${intentId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function promoteSourceIntent(api: ApiFetch, intentId: string, payload: Record<string, unknown>) {
  return readJson<{ intent: SourceIntent; account: SalesAccount; opportunity: SalesOpportunity; deduplicated: boolean }>(await api(`/api/v1/sales/source-intents/${intentId}/promote`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }));
}

export async function getSAMGovStatus(api: ApiFetch) {
  return readJson<{ configured: boolean; source: string }>(await api("/api/v1/sales/providers/sam-gov"));
}

export async function saveSAMGovKey(api: ApiFetch, apiKey: string) {
  return readJson<{ configured: boolean; source: string }>(await api("/api/v1/sales/providers/sam-gov", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ api_key: apiKey }),
  }));
}

export async function scanSAMGovOpportunities(api: ApiFetch, days = 30, maxResults = 80) {
  return readJson<IntentScanResult<SAMDiscoveryMetadata>>(await api("/api/v1/sales/sources/sam-gov/scan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ days, max_results: maxResults }),
    timeoutMs: 120000,
  }));
}

export async function scanTEDOpportunities(api: ApiFetch, days = 30, maxResults = 80) {
  return readJson<IntentScanResult<TEDDiscoveryMetadata>>(await api("/api/v1/sales/sources/eu-ted/scan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ days, max_results: maxResults }),
    timeoutMs: 120000,
  }));
}

export async function scanWordPressJobs(api: ApiFetch, maxResults = 30) {
  return readJson<IntentScanResult<WordPressDiscoveryMetadata>>(await api("/api/v1/sales/sources/wordpress-jobs/scan", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ max_results: maxResults }),
    timeoutMs: 120000,
  }));
}
