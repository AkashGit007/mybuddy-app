from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.deps import get_brand, get_current_user, get_db, get_membership
from app.models import Brand, BrandBrief, Membership, User, Workspace, utcnow
from app.money import from_minor_units, to_minor_units
from app.schemas import (
    BrandCreate,
    BrandOut,
    BriefIn,
    BriefOut,
    WorkspaceCreate,
    WorkspaceOut,
)

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("", response_model=list[WorkspaceOut])
def list_workspaces(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[WorkspaceOut]:
    rows = db.execute(
        select(Workspace, Membership.role)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user.id)
        .order_by(Workspace.created_at)
    ).all()
    return [WorkspaceOut(id=w.id, name=w.name, role=role) for w, role in rows]


@router.post("", response_model=WorkspaceOut, status_code=201)
def create_workspace(
    body: WorkspaceCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkspaceOut:
    workspace = Workspace(name=body.name)
    db.add(workspace)
    db.flush()
    db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner"))
    db.commit()
    return WorkspaceOut(id=workspace.id, name=workspace.name, role="owner")


@router.get("/{workspace_id}/brands", response_model=list[BrandOut])
def list_brands(
    membership: Membership = Depends(get_membership), db: Session = Depends(get_db)
) -> list[Brand]:
    return list(
        db.scalars(
            select(Brand)
            .where(Brand.workspace_id == membership.workspace_id)
            .order_by(Brand.created_at)
        )
    )


@router.post("/{workspace_id}/brands", response_model=BrandOut, status_code=201)
def create_brand(
    body: BrandCreate,
    membership: Membership = Depends(get_membership),
    db: Session = Depends(get_db),
) -> Brand:
    brand = Brand(
        workspace_id=membership.workspace_id, name=body.name, category=body.category
    )
    db.add(brand)
    db.commit()
    return brand


def brief_to_out(brief: BrandBrief) -> BriefOut:
    return BriefOut(
        id=brief.id,
        brand_id=brief.brand_id,
        product_category=brief.product_category,
        audience_gender=brief.audience_gender,
        audience_age_min=brief.audience_age_min,
        audience_age_max=brief.audience_age_max,
        audience_region=brief.audience_region,
        price_tier=brief.price_tier,
        budget_amount=from_minor_units(brief.budget_minor),
        budget_currency=brief.budget_currency,
        launch_target=brief.launch_target,
        style_keywords=list(brief.style_keywords),
        notes=brief.notes,
        updated_at=brief.updated_at,
    )


@router.get("/{workspace_id}/brands/{brand_id}", response_model=BrandOut)
def get_brand_detail(brand: Brand = Depends(get_brand)) -> Brand:
    return brand


@router.get("/{workspace_id}/brands/{brand_id}/brief", response_model=BriefOut)
def get_brief(brand: Brand = Depends(get_brand), db: Session = Depends(get_db)) -> BriefOut:
    brief = db.scalar(select(BrandBrief).where(BrandBrief.brand_id == brand.id))
    if brief is None:
        raise HTTPException(status_code=404, detail="No brief yet for this brand")
    return brief_to_out(brief)


@router.put("/{workspace_id}/brands/{brand_id}/brief", response_model=BriefOut)
def save_brief(
    body: BriefIn, brand: Brand = Depends(get_brand), db: Session = Depends(get_db)
) -> BriefOut:
    values = body.model_dump(exclude={"budget_amount"})
    values["budget_minor"] = to_minor_units(body.budget_amount)

    brief = db.scalar(select(BrandBrief).where(BrandBrief.brand_id == brand.id))
    if brief is None:
        brief = BrandBrief(workspace_id=brand.workspace_id, brand_id=brand.id, **values)
        db.add(brief)
    else:
        for key, value in values.items():
            setattr(brief, key, value)
        brief.updated_at = utcnow()
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Brief was saved at the same time; retry") from None
    return brief_to_out(brief)
