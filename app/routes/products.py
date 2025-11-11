from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.product import Product
from app.schemas.product_schema import ProductOut

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("/", response_model=list[ProductOut])
async def list_public_products(
    category_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """
    List all products.
    Optionally filter by category_id.
    """
    query = select(Product).options(selectinload(Product.category))
    if category_id is not None:
        query = query.where(Product.category_id == category_id)

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    """
    Get a single product by ID.
    Includes category info.
    """
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.id == product_id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
