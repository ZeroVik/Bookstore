from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.product import Product
from app.schemas.product_schema import ProductCreate, ProductUpdate, ProductOut
from app.auth_utils import admin_required
import os
import shutil

router = APIRouter(prefix="/admin/products", tags=["Admin Products"])

# Directory for product images
UPLOAD_DIR = os.path.join("public", "uploads", "products")
os.makedirs(UPLOAD_DIR, exist_ok=True)


# -------------------------------
# ✅ Add a new product
# -------------------------------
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
        # Save uploaded file
        file_path = os.path.join(UPLOAD_DIR, image.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(image.file, buffer)

        # Store relative path accessible by frontend
        image_url = f"/uploads/products/{image.filename}"

    new_product = Product(
        name=name,
        description=description,
        price=price,
        stock=stock,
        type=type,
        category_id=category_id,
        image_url=image_url,
    )
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)

    # Eager-load category to avoid MissingGreenlet error
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.id == new_product.id)
    )
    product_with_category = result.scalars().first()
    return product_with_category


# -------------------------------
# ✅ List all products
# -------------------------------
@router.get("/", dependencies=[Depends(admin_required)], response_model=list[ProductOut])
async def list_products(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Product).options(selectinload(Product.category)))
    products = result.scalars().all()
    return products


# -------------------------------
# ✅ Update product by ID
# -------------------------------
@router.patch("/{product_id}", dependencies=[Depends(admin_required)], response_model=ProductOut)
async def update_product(product_id: int, payload: ProductUpdate, db: AsyncSession = Depends(get_db)):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, key, value)

    await db.commit()
    await db.refresh(product)

    # Eager-load category again for proper serialization
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.id == product_id)
    )
    updated_product = result.scalars().first()
    return updated_product


# -------------------------------
# ✅ Delete product by ID
# -------------------------------
@router.delete("/{product_id}", dependencies=[Depends(admin_required)])
async def delete_product(product_id: int, db: AsyncSession = Depends(get_db)):
    product = await db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    await db.delete(product)
    await db.commit()
    return {"message": "Product deleted"}
