from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costing import CostSheetIn, calculate
from app.deps import get_brand, get_db
from app.models import Brand, BrandBrief, CostSheet
from app.money import to_minor_units

router = APIRouter(prefix="/workspaces", tags=["costing"])
PATH = "/{workspace_id}/brands/{brand_id}/costing"


def _out(data: CostSheetIn, brand: Brand, db: Session) -> dict:
    result = calculate(data)
    brief = db.scalar(select(BrandBrief).where(BrandBrief.brand_id == brand.id))
    within = None  # unknown without a brief in the same currency
    if brief and brief.budget_currency == data.currency:
        within = to_minor_units(Decimal(result["total_run_cost"])) <= brief.budget_minor
    return {"input": data.model_dump(mode="json"), "result": {**result, "within_budget": within}}


@router.get(PATH)
def get_costing(brand: Brand = Depends(get_brand), db: Session = Depends(get_db)) -> dict:
    row = db.get(CostSheet, brand.id)
    if row is None:
        raise HTTPException(status_code=404, detail="No cost sheet yet for this brand")
    return _out(CostSheetIn.model_validate(row.data), brand, db)


@router.put(PATH)
def save_costing(
    body: CostSheetIn, brand: Brand = Depends(get_brand), db: Session = Depends(get_db)
) -> dict:
    row = db.get(CostSheet, brand.id) or CostSheet(brand_id=brand.id, workspace_id=brand.workspace_id)
    row.data = body.model_dump(mode="json")
    db.add(row)
    db.commit()
    return _out(body, brand, db)
