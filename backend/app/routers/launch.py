"""Launch readiness. Automatic items come from saved data; manual items are the founder's ticks."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costing import CostSheetIn, calculate
from app.deps import get_brand, get_db
from app.models import Brand, BrandBrief, CostSheet, DesignSpec, LaunchChecks, ResearchRun, Supplier

router = APIRouter(prefix="/workspaces", tags=["launch"])
PATH = "/{workspace_id}/brands/{brand_id}/launch"

MANUAL = {
    "sample_approved": "Product sample approved",
    "legal_checked": "Registration, tax and labelling requirements checked",
    "photos_ready": "Product photos ready",
    "sales_channel": "Sales channel set up",
}


class ChecksIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    done: list[str]


def _items(brand: Brand, db: Session) -> list[dict]:
    def first(model, *extra):
        return db.scalar(select(model).where(model.brand_id == brand.id, *extra).limit(1))

    sheet = first(CostSheet)
    margin = Decimal(calculate(CostSheetIn.model_validate(sheet.data))["unit_margin"]) if sheet else 0
    auto = [
        ("brief", "Brand brief saved", first(BrandBrief) is not None),
        ("research", "Research completed", first(ResearchRun, ResearchRun.status == "succeeded") is not None),
        ("design", "Design specification saved", first(DesignSpec) is not None),
        ("margin", "Cost sheet shows a profit per unit", margin > 0),
        ("quote", "At least one supplier quote recorded", first(Supplier) is not None),
    ]
    saved = db.get(LaunchChecks, brand.id)
    ticked = saved.done if saved else []
    return [{"id": i, "label": label, "done": done, "manual": False} for i, label, done in auto] + [
        {"id": i, "label": label, "done": i in ticked, "manual": True} for i, label in MANUAL.items()
    ]


@router.get(PATH)
def get_launch(brand: Brand = Depends(get_brand), db: Session = Depends(get_db)) -> list[dict]:
    return _items(brand, db)


@router.put(PATH)
def save_launch(
    body: ChecksIn, brand: Brand = Depends(get_brand), db: Session = Depends(get_db)
) -> list[dict]:
    row = db.get(LaunchChecks, brand.id) or LaunchChecks(
        brand_id=brand.id, workspace_id=brand.workspace_id
    )
    row.done = sorted(set(body.done) & MANUAL.keys())  # automatic items cannot be ticked by hand
    db.add(row)
    db.commit()
    return _items(brand, db)
