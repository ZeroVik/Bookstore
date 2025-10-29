from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database import get_db
from app.models.product import Product
from app.schemas.product_schema import ProductCreate, ProductUpdate, ProductOut
from app.auth_utils import admin_required
import os, shutil

router = APIRouter(prefix="/admin/products", tags=["Admin Products"])

UPLOAD_DIR = "public/uploads/products"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/", dependencies=[Depends(admin_required)], response_model=ProductOut)
async def add_product(
    name: str = Form(...),
    description: str = Form(""),
    price: float = Form(...),
    stock: int = Form(...),
    type: str = Form("general"),
    category_id: int = Form(None),
    image: UploadFile = File(None),
    db: AsyncSession = Depends(get_db),
):
    image_url = None
    if image:
        path = os.path.join(UPLOAD_DIR, image.filename)
        with open(path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)
        image_url = f"/{path.replace(os.sep, '/')}"

    entity = Product(
        name=name,
        description=description,
        price=price,
        stock=stock,
        type=type,
        category_id=category_id,
        image_url=image_url,
    )
    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    return entity

@router.get("/", dependencies=[Depends(admin_required)], response_model=list[ProductOut])
async def list_products(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product))
    return result.scalars().all()

@router.patch("/{product_id}", dependencies=[Depends(admin_required)], response_model=ProductOut)
async def update_product(product_id: int, payload: ProductUpdate, db: AsyncSession = Depends(get_db)):
    entity = await db.get(Product, product_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Product not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(entity, k, v)

    await db.commit()
    await db.refresh(entity)
    return entity

@router.delete("/{product_id}", dependencies=[Depends(admin_required)])
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db)):
    entity = await db.get(Product, product_id)
    if not entity:
        raise HTTPException(status_code=404, detail="Product not found")
    await db.delete(entity)
    await db.commit()
    return {"message": "Product deleted"}
