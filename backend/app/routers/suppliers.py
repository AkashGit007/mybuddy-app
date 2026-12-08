"""Supplier quotes entered by the founder. Nothing here is generated or looked up by AI."""

import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costing import CostSheetIn
from app.deps import get_brand, get_db
from app.models import Brand, CostSheet, Supplier

router = APIRouter(prefix="/workspaces", tags=["suppliers"])
PATH = "/{workspace_id}/brands/{brand_id}/suppliers"


class SupplierIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    item: str = Field(min_length=1, max_length=80)
    unit_price: Decimal = Field(ge=0, le=Decimal("1000000000"), decimal_places=2)
    currency: str = Field(pattern="^(INR|USD|EUR|GBP)$")
    min_order_quantity: int = Field(ge=1, le=1_000_000)
    source: str = Field(min_length=3, max_length=300)  # where the quote came from


class UseIn(BaseModel):
    quantity: Decimal = Field(gt=0, le=10000, decimal_places=3)


def _out(row: Supplier) -> dict:
    return {"id": str(row.id), **row.data}


def _find(supplier_id: uuid.UUID, brand: Brand, db: Session) -> Supplier:
    row = db.get(Supplier, supplier_id)
    if row is None or row.brand_id != brand.id:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return row


@router.get(PATH)
def list_suppliers(brand: Brand = Depends(get_brand), db: Session = Depends(get_db)) -> list[dict]:
    query = select(Supplier).where(Supplier.brand_id == brand.id).order_by(Supplier.created_at)
    return [_out(row) for row in db.scalars(query)]


@router.post(PATH, status_code=201)
def add_supplier(
    body: SupplierIn, brand: Brand = Depends(get_brand), db: Session = Depends(get_db)
) -> dict:
    row = Supplier(brand_id=brand.id, workspace_id=brand.workspace_id, data=body.model_dump(mode="json"))
    db.add(row)
    db.commit()
    return _out(row)


@router.delete(PATH + "/{supplier_id}")
def delete_supplier(
    supplier_id: uuid.UUID, brand: Brand = Depends(get_brand), db: Session = Depends(get_db)
) -> dict:
    db.delete(_find(supplier_id, brand, db))
    db.commit()
    return {"deleted": True}


@router.post(PATH + "/{supplier_id}/use-in-costing")
def use_in_costing(
    supplier_id: uuid.UUID,
    body: UseIn,
    brand: Brand = Depends(get_brand),
    db: Session = Depends(get_db),
) -> dict:
    quote = _find(supplier_id, brand, db).data
    sheet = db.get(CostSheet, brand.id)
    if sheet is None:
        raise HTTPException(status_code=409, detail="Save a cost sheet first")
    if sheet.data["currency"] != quote["currency"]:
        raise HTTPException(status_code=409, detail="Quote and cost sheet use different currencies")
    name = f"{quote['item']} ({quote['name']})"[:80].strip()
    line = {"name": name, "quantity": str(body.quantity), "unit_cost": quote["unit_price"]}
    lines = [old for old in sheet.data["lines"] if old["name"] != name] + [line]
    try:
        updated = CostSheetIn.model_validate({**sheet.data, "lines": lines})
    except ValidationError:
        raise HTTPException(status_code=409, detail="Cost sheet is full (50 lines)") from None
    sheet.data = updated.model_dump(mode="json")
    db.commit()
    below_minimum = sheet.data["order_quantity"] * body.quantity < quote["min_order_quantity"]
    return {"below_minimum": below_minimum}
