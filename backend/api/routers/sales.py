from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from api.dependencies import get_sales_service
from api.rate_limit import RateLimiter, require_rate_limit
from core.errors import DiscoveryError
from contracts.sales import (
    AccountCreate,
    AccountUpdate,
    AgencyProfileUpsert,
    CampaignCreate,
    CampaignDiscoverRequest,
    CampaignUpdate,
    CaseStudyCreate,
    ContactCreate,
    ContactUpdate,
    InteractionCreate,
    IntentPasteImport,
    IntentRecordsImport,
    GooglePlacesSettingsUpdate,
    OpportunityCreate,
    OpportunityStageUpdate,
    OpportunityUpdate,
    SignalCreate,
    SAMOpportunityScanRequest,
    SAMSettingsUpdate,
    TEDOpportunityScanRequest,
    WordPressJobsScanRequest,
    SourceIntentPromote,
    SourceIntentUpdate,
    SuppressionCreate,
    WebsiteAuditRequest,
)
from sales.service import SalesService


router = APIRouter(prefix="/api/v1/sales", tags=["sales"])
_places_limiter = RateLimiter(10, 60)
_audit_limiter = RateLimiter(6, 60)
_sam_limiter = RateLimiter(4, 60)
_ted_limiter = RateLimiter(4, 60)
_wordpress_jobs_limiter = RateLimiter(4, 60)


def _dump(body, *, exclude_none: bool = False) -> dict:
    return body.model_dump(exclude_none=exclude_none)


def _not_found(value, label: str):
    if value is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return value


async def _translate(call):
    try:
        return await call
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except DiscoveryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/agency-profile/{agency_id}")
async def get_agency_profile(agency_id: str = "default", service: SalesService = Depends(get_sales_service)):
    return _not_found(await service.get_agency_profile(agency_id), "Agency profile")


@router.put("/agency-profile", status_code=status.HTTP_200_OK)
async def save_agency_profile(body: AgencyProfileUpsert, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.save_agency_profile(_dump(body)))


@router.get("/case-studies")
async def list_case_studies(agency_id: str = "default", service: SalesService = Depends(get_sales_service)):
    return await service.list_case_studies(agency_id)


@router.post("/case-studies", status_code=status.HTTP_201_CREATED)
async def create_case_study(body: CaseStudyCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_case_study(_dump(body)))


@router.get("/accounts")
async def list_accounts(
    country: str = "",
    account_status: str = Query(default="", alias="status"),
    limit: int = Query(default=200, ge=1, le=1000),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_accounts(country=country, status=account_status, limit=limit)


@router.post("/accounts", status_code=status.HTTP_201_CREATED)
async def create_account(body: AccountCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_account(_dump(body)))


@router.get("/accounts/{account_id}")
async def get_account(account_id: str, service: SalesService = Depends(get_sales_service)):
    return _not_found(await service.get_account(account_id), "Account")


@router.patch("/accounts/{account_id}")
async def update_account(account_id: str, body: AccountUpdate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.update_account(account_id, _dump(body, exclude_none=True)))


@router.get("/accounts/{account_id}/contacts")
async def list_contacts(account_id: str, service: SalesService = Depends(get_sales_service)):
    _not_found(await service.get_account(account_id), "Account")
    return await service.list_contacts(account_id)


@router.post("/contacts", status_code=status.HTTP_201_CREATED)
async def create_contact(body: ContactCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_contact(_dump(body)))


@router.get("/contacts/{contact_id}")
async def get_contact(contact_id: str, service: SalesService = Depends(get_sales_service)):
    return _not_found(await service.get_contact(contact_id), "Contact")


@router.patch("/contacts/{contact_id}")
async def update_contact(contact_id: str, body: ContactUpdate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.update_contact(contact_id, _dump(body, exclude_none=True)))


@router.get("/opportunities")
async def list_opportunities(
    stage: str = "",
    account_id: str = "",
    limit: int = Query(default=200, ge=1, le=1000),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_opportunities(stage=stage, account_id=account_id, limit=limit)


@router.post("/opportunities", status_code=status.HTTP_201_CREATED)
async def create_opportunity(body: OpportunityCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_opportunity(_dump(body)))


@router.get("/opportunities/{opportunity_id}")
async def get_opportunity(opportunity_id: str, service: SalesService = Depends(get_sales_service)):
    return _not_found(await service.get_opportunity(opportunity_id), "Opportunity")


@router.patch("/opportunities/{opportunity_id}")
async def update_opportunity(
    opportunity_id: str,
    body: OpportunityUpdate,
    service: SalesService = Depends(get_sales_service),
):
    return await _translate(service.update_opportunity(opportunity_id, _dump(body, exclude_none=True)))


@router.put("/opportunities/{opportunity_id}/stage")
async def update_opportunity_stage(
    opportunity_id: str,
    body: OpportunityStageUpdate,
    service: SalesService = Depends(get_sales_service),
):
    return await _translate(service.set_opportunity_stage(opportunity_id, body.stage, body.reason))


@router.get("/accounts/{account_id}/signals")
async def list_signals(account_id: str, service: SalesService = Depends(get_sales_service)):
    _not_found(await service.get_account(account_id), "Account")
    return await service.list_signals(account_id)


@router.post("/signals", status_code=status.HTTP_201_CREATED)
async def create_signal(body: SignalCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_signal(_dump(body)))


@router.get("/opportunities/{opportunity_id}/interactions")
async def list_interactions(opportunity_id: str, service: SalesService = Depends(get_sales_service)):
    _not_found(await service.get_opportunity(opportunity_id), "Opportunity")
    return await service.list_interactions(opportunity_id)


@router.post("/interactions", status_code=status.HTTP_201_CREATED)
async def create_interaction(body: InteractionCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_interaction(_dump(body)))


@router.get("/suppressions")
async def list_suppressions(service: SalesService = Depends(get_sales_service)):
    return await service.list_suppressions()


@router.post("/suppressions", status_code=status.HTTP_201_CREATED)
async def create_suppression(body: SuppressionCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_suppression(_dump(body)))


@router.get("/activity")
async def list_activity(
    limit: int = Query(default=200, ge=1, le=1000),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_activity(limit)


@router.get("/campaigns")
async def list_campaigns(
    campaign_status: str = Query(default="", alias="status"),
    limit: int = Query(default=200, ge=1, le=1000),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_campaigns(status=campaign_status, limit=limit)


@router.post("/campaigns", status_code=status.HTTP_201_CREATED)
async def create_campaign(body: CampaignCreate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.create_campaign(_dump(body)))


@router.get("/campaigns/{campaign_id}")
async def get_campaign(campaign_id: str, service: SalesService = Depends(get_sales_service)):
    return _not_found(await service.get_campaign(campaign_id), "Campaign")


@router.patch("/campaigns/{campaign_id}")
async def update_campaign(campaign_id: str, body: CampaignUpdate, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.update_campaign(campaign_id, _dump(body, exclude_none=True)))


@router.get("/providers/google-places")
async def google_places_status(service: SalesService = Depends(get_sales_service)):
    return await service.google_places_status()


@router.put("/providers/google-places")
async def save_google_places_key(body: GooglePlacesSettingsUpdate, service: SalesService = Depends(get_sales_service)):
    return await service.save_google_places_key(body.api_key)


@router.post("/campaigns/{campaign_id}/discover")
async def discover_campaign(
    campaign_id: str,
    body: CampaignDiscoverRequest,
    service: SalesService = Depends(get_sales_service),
):
    require_rate_limit(_places_limiter, campaign_id)
    return await _translate(service.discover_campaign(campaign_id, max_results=body.max_results))


@router.get("/audits")
async def list_website_audits(
    account_id: str = "",
    campaign_id: str = "",
    limit: int = Query(default=200, ge=1, le=1000),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_website_audits(account_id=account_id, campaign_id=campaign_id, limit=limit)


@router.post("/accounts/{account_id}/audits", status_code=status.HTTP_201_CREATED)
async def audit_account_website(
    account_id: str,
    body: WebsiteAuditRequest,
    service: SalesService = Depends(get_sales_service),
):
    require_rate_limit(_audit_limiter, account_id)
    return await _translate(service.audit_account_website(account_id, campaign_id=body.campaign_id, url=body.url))


@router.get("/events/{entity_type}/{entity_id}")
async def list_events(entity_type: str, entity_id: str, service: SalesService = Depends(get_sales_service)):
    return await service.list_events(entity_type, entity_id)


@router.get("/import-batches")
async def list_import_batches(
    limit: int = Query(default=100, ge=1, le=500),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_import_batches(limit)


@router.post("/imports/records", status_code=status.HTTP_201_CREATED)
async def import_intent_records(body: IntentRecordsImport, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.import_intent_records(
        source_name=body.source_name,
        records=body.records,
        original_filename=body.original_filename,
    ))


@router.post("/imports/paste", status_code=status.HTTP_201_CREATED)
async def import_intent_paste(body: IntentPasteImport, service: SalesService = Depends(get_sales_service)):
    return await _translate(service.import_intent_paste(source_name=body.source_name, text=body.text))


@router.post("/imports/file", status_code=status.HTTP_201_CREATED)
async def import_intent_file(
    source_name: str = Form(default="user_import", min_length=1, max_length=200),
    file: UploadFile = File(...),
    service: SalesService = Depends(get_sales_service),
):
    content = await file.read(5 * 1024 * 1024 + 1)
    return await _translate(service.import_intent_file(
        source_name=source_name,
        filename=file.filename or "import.txt",
        content=content,
    ))


@router.get("/source-intents")
async def list_source_intents(
    review_status: str = Query(default="", alias="status"),
    primary_offer: str = Query(default="", alias="offer"),
    limit: int = Query(default=500, ge=1, le=1000),
    service: SalesService = Depends(get_sales_service),
):
    return await service.list_source_intents(review_status=review_status, primary_offer=primary_offer, limit=limit)


@router.get("/source-intents/{intent_id}")
async def get_source_intent(intent_id: str, service: SalesService = Depends(get_sales_service)):
    return _not_found(await service.get_source_intent(intent_id), "Source intent")


@router.patch("/source-intents/{intent_id}")
async def update_source_intent(
    intent_id: str,
    body: SourceIntentUpdate,
    service: SalesService = Depends(get_sales_service),
):
    return await _translate(service.update_source_intent(intent_id, _dump(body, exclude_none=True)))


@router.post("/source-intents/{intent_id}/promote")
async def promote_source_intent(
    intent_id: str,
    body: SourceIntentPromote,
    service: SalesService = Depends(get_sales_service),
):
    return await _translate(service.promote_source_intent(intent_id, _dump(body)))


@router.get("/providers/sam-gov")
async def sam_status(service: SalesService = Depends(get_sales_service)):
    return await service.sam_status()


@router.put("/providers/sam-gov")
async def save_sam_key(body: SAMSettingsUpdate, service: SalesService = Depends(get_sales_service)):
    return await service.save_sam_key(body.api_key)


@router.post("/sources/sam-gov/scan", status_code=status.HTTP_201_CREATED)
async def scan_sam_opportunities(
    body: SAMOpportunityScanRequest,
    service: SalesService = Depends(get_sales_service),
):
    require_rate_limit(_sam_limiter, "sam.gov")
    return await _translate(service.scan_sam_opportunities(days=body.days, max_results=body.max_results))


@router.post("/sources/eu-ted/scan", status_code=status.HTTP_201_CREATED)
async def scan_ted_opportunities(
    body: TEDOpportunityScanRequest,
    service: SalesService = Depends(get_sales_service),
):
    require_rate_limit(_ted_limiter, "eu-ted")
    return await _translate(service.scan_ted_opportunities(days=body.days, max_results=body.max_results))


@router.post("/sources/wordpress-jobs/scan", status_code=status.HTTP_201_CREATED)
async def scan_wordpress_jobs(
    body: WordPressJobsScanRequest,
    service: SalesService = Depends(get_sales_service),
):
    require_rate_limit(_wordpress_jobs_limiter, "wordpress-jobs")
    return await _translate(service.scan_wordpress_jobs(max_results=body.max_results))
