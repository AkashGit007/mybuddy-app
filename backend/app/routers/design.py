"""Design specification written by the founder. One per brand."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.deps import get_brand, get_db
from app.models import Brand, DesignSpec

router = APIRouter(prefix="/workspaces", tags=["design"])
PATH = "/{workspace_id}/brands/{brand_id}/design"


class DesignIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    product_name: str = Field(min_length=1, max_length=120)
    fabric: str = Field(min_length=1, max_length=200)
    colours: str = Field(min_length=1, max_length=200)
    sizes: str = Field(min_length=1, max_length=200)
    measurements: str = Field(default="", max_length=3000)
    construction_notes: str = Field(default="", max_length=3000)


@router.get(PATH)
def get_design(brand: Brand = Depends(get_brand), db: Session = Depends(get_db)) -> dict:
    row = db.get(DesignSpec, brand.id)
    if row is None:
        raise HTTPException(status_code=404, detail="No design yet for this brand")
    return row.data


@router.put(PATH)
def save_design(
    body: DesignIn, brand: Brand = Depends(get_brand), db: Session = Depends(get_db)
) -> dict:
    row = db.get(DesignSpec, brand.id) or DesignSpec(brand_id=brand.id, workspace_id=brand.workspace_id)
    row.data = body.model_dump()
    db.add(row)
    db.commit()
    return row.data
