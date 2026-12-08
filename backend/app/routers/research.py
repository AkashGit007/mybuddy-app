import logging
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.deps import get_brand, get_db
from app.models import Brand, BrandBrief, ResearchRun, utcnow
from app.money import from_minor_units
from app.research.providers import (
    ResearchConfigError,
    ResearchError,
    ResearchProvider,
    build_provider,
)
from app.research.schemas import ResearchFindings, ResearchRunOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workspaces", tags=["research"])

RUN_TIMEOUT = timedelta(minutes=10)


def get_research_provider(request: Request) -> ResearchProvider:
    provider = getattr(request.app.state, "research_provider", None)
    if provider is not None:
        return provider
    try:
        return build_provider()
    except ResearchConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None


def run_to_out(run: ResearchRun) -> ResearchRunOut:
    findings = None
    if run.findings:
        try:
            findings = ResearchFindings.model_validate(run.findings)
        except ValidationError:
            findings = None
    return ResearchRunOut(
        id=run.id,
        brand_id=run.brand_id,
        status=run.status,  # type: ignore[arg-type]
        provider_model=run.provider_model,
        findings=findings,
        error=run.error,
        created_at=run.created_at,
        completed_at=run.completed_at,
    )


def is_stale(run: ResearchRun) -> bool:
    created = run.created_at
    if created.tzinfo is None:  # SQLite returns naive datetimes; they are UTC
        created = created.replace(tzinfo=utcnow().tzinfo)
    return run.status == "running" and utcnow() - created > RUN_TIMEOUT


def expire_stale(db: Session, run: ResearchRun) -> None:
    run.status = "failed"
    run.error = "The research timed out. Please try again."
    run.completed_at = utcnow()
    db.commit()


def brief_for_research(brand: Brand, brief: BrandBrief) -> dict[str, Any]:
    return {
        "brand_name": brand.name,
        "product_category": brief.product_category,
        "audience_gender": brief.audience_gender,
        "audience_age_range": f"{brief.audience_age_min} to {brief.audience_age_max}",
        "audience_region": brief.audience_region,
        "price_tier": brief.price_tier,
        "launch_budget": f"{from_minor_units(brief.budget_minor)} {brief.budget_currency}",
        "launch_target": brief.launch_target,
        "style_keywords": ", ".join(brief.style_keywords),
        "notes": brief.notes,
    }


def execute_run(
    session_factory: sessionmaker[Session],
    run_id: Any,
    provider: ResearchProvider,
    brief: dict[str, Any],
) -> None:
    status, findings, error = "succeeded", None, None
    try:
        findings = provider.research(brief)
    except ResearchError as exc:
        status, error = "failed", str(exc)
    except Exception:  # noqa: BLE001 - never leak provider internals to the user
        logger.exception("Research run %s failed unexpectedly", run_id)
        status, error = "failed", "Research failed unexpectedly. Please try again."

    with session_factory() as db:
        run = db.get(ResearchRun, run_id)
        if run is None:
            return
        run.status = status
        run.findings = findings.model_dump(mode="json") if findings else None
        run.error = error
        run.provider_model = getattr(provider, "model_name", None)
        run.completed_at = utcnow()
        db.commit()


@router.post("/{workspace_id}/brands/{brand_id}/research", response_model=ResearchRunOut, status_code=202)
def start_research(
    request: Request,
    background: BackgroundTasks,
    brand: Brand = Depends(get_brand),
    db: Session = Depends(get_db),
    provider: ResearchProvider = Depends(get_research_provider),
) -> ResearchRunOut:
    brief = db.scalar(select(BrandBrief).where(BrandBrief.brand_id == brand.id))
    if brief is None:
        raise HTTPException(status_code=409, detail="Save the brief before running research")

    running = db.scalars(
        select(ResearchRun).where(ResearchRun.brand_id == brand.id, ResearchRun.status == "running")
    ).all()
    for existing in running:
        if is_stale(existing):
            expire_stale(db, existing)
        else:
            raise HTTPException(status_code=409, detail="Research is already running for this brand")

    run = ResearchRun(workspace_id=brand.workspace_id, brand_id=brand.id, status="running")
    db.add(run)
    db.commit()

    background.add_task(
        execute_run, request.app.state.session_factory, run.id, provider, brief_for_research(brand, brief)
    )
    return run_to_out(run)


@router.get("/{workspace_id}/brands/{brand_id}/research", response_model=ResearchRunOut)
def latest_research(brand: Brand = Depends(get_brand), db: Session = Depends(get_db)) -> ResearchRunOut:
    run = db.scalar(
        select(ResearchRun)
        .where(ResearchRun.brand_id == brand.id)
        .order_by(ResearchRun.created_at.desc())
        .limit(1)
    )
    if run is None:
        raise HTTPException(status_code=404, detail="No research yet for this brand")
    if is_stale(run):
        expire_stale(db, run)
    return run_to_out(run)
