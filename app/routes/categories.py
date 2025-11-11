from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, asc
from app.database import get_db
from app.models.category import Category
from app.schemas.category_schema import CategoryCreate, CategoryOut, CategoryUpdate
from app.auth_utils import admin_required

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.post("/", dependencies=[Depends(admin_required)], response_model=CategoryOut)
async def add_category(payload: CategoryCreate, db: AsyncSession = Depends(get_db)):
    exists = await db.execute(select(Category).where(Category.name == payload.name))
    if exists.scalars().first():
        raise HTTPException(status_code=400, detail="Category name already exists")
    cat = Category(name=payload.name, description=payload.description)
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return cat

@router.get("/", response_model=list[CategoryOut])
async def list_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Category).order_by(asc(Category.name)))
    return result.scalars().all()

@router.patch("/{category_id}", dependencies=[Depends(admin_required)], response_model=CategoryOut)
async def update_category(category_id: int, payload: CategoryUpdate, db: AsyncSession = Depends(get_db)):
    cat = await db.get(Category, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")

    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(cat, k, v)

    await db.commit()
    await db.refresh(cat)
    return cat

@router.delete("/{category_id}", dependencies=[Depends(admin_required)])
async def delete_category(category_id: int, db: AsyncSession = Depends(get_db)):
    cat = await db.get(Category, category_id)
    if not cat:
        raise HTTPException(status_code=404, detail="Category not found")
    await db.delete(cat)
    await db.commit()
    return {"message": "Category deleted"}
