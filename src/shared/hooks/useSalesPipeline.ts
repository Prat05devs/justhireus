import { useCallback, useEffect, useState } from "react";
import { getAgencyProfile, listCaseStudies, listSalesAccounts, listSalesActivity, listSalesCampaigns, listSalesOpportunities, listWebsiteAudits } from "../../api/sales";
import { isAbortLikeError } from "../../api/client";
import type { AgencyProfile, ApiFetch, CaseStudy, SalesAccount, SalesCampaign, SalesEvent, SalesOpportunity, WebsiteAudit } from "../../types";

export function useSalesPipeline(api: ApiFetch | null) {
  const [accounts, setAccounts] = useState<SalesAccount[]>([]);
  const [opportunities, setOpportunities] = useState<SalesOpportunity[]>([]);
  const [profile, setProfile] = useState<AgencyProfile | null>(null);
  const [caseStudies, setCaseStudies] = useState<CaseStudy[]>([]);
  const [activity, setActivity] = useState<SalesEvent[]>([]);
  const [campaigns, setCampaigns] = useState<SalesCampaign[]>([]);
  const [audits, setAudits] = useState<WebsiteAudit[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const refresh = useCallback(() => setRefreshKey(value => value + 1), []);

  useEffect(() => {
    if (!api) return;
    let alive = true;
    const controller = new AbortController();
    setLoading(true);
    Promise.all([
      listSalesAccounts(api, controller.signal),
      listSalesOpportunities(api, controller.signal),
      getAgencyProfile(api, controller.signal),
      listCaseStudies(api, controller.signal),
      listSalesActivity(api, controller.signal).catch(() => []),
      listSalesCampaigns(api, controller.signal).catch(() => []),
      listWebsiteAudits(api, controller.signal).catch(() => []),
    ]).then(([nextAccounts, nextOpportunities, nextProfile, nextCaseStudies, nextActivity, nextCampaigns, nextAudits]) => {
      if (!alive) return;
      setAccounts(nextAccounts);
      setOpportunities(nextOpportunities);
      setProfile(nextProfile);
      setCaseStudies(nextCaseStudies);
      setActivity(nextActivity);
      setCampaigns(nextCampaigns);
      setAudits(nextAudits);
      setError(null);
    }).catch(reason => {
      if (!alive || controller.signal.aborted || isAbortLikeError(reason)) return;
      setError(reason instanceof Error ? reason.message : "Could not load sales pipeline");
    }).finally(() => {
      if (alive) setLoading(false);
    });
    const onRefresh = () => refresh();
    window.addEventListener("sales-refresh", onRefresh);
    return () => {
      alive = false;
      controller.abort();
      window.removeEventListener("sales-refresh", onRefresh);
    };
  }, [api, refreshKey, refresh]);

  return { accounts, opportunities, profile, caseStudies, activity, campaigns, audits, loading, error, refresh };
}
