from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.cart import CartItem
from app.models.product import Product
from app.schemas.cart_schema import CartItemCreate, CartItemUpdate, CartItemOut
from app.auth_utils import get_current_user
from sqlalchemy import text

router = APIRouter(prefix="/cart", tags=["Cart"])


# -------------------------------
# ✅ Add product to cart
# -------------------------------
@router.post("/", response_model=CartItemOut)
async def add_to_cart(
    payload: CartItemCreate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    # Check product
    result = await db.execute(select(Product).where(Product.id == payload.product_id))
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Check if item exists
    result = await db.execute(
        select(CartItem).where(
            CartItem.user_id == user["id"],
            CartItem.product_id == payload.product_id,
        )
    )
    existing_item = result.scalar_one_or_none()

    if existing_item:
        existing_item.quantity += payload.quantity
        existing_item.total_price = existing_item.quantity * product.price
    else:
        new_item = CartItem(
            user_id=user["id"],
            product_id=payload.product_id,
            quantity=payload.quantity,
            total_price=product.price * payload.quantity,
        )
        db.add(new_item)

    await db.commit()

    # ✅ Eager-load product + category
    result = await db.execute(
        select(CartItem)
        .options(
            selectinload(CartItem.product).selectinload(Product.category)
        )
        .where(
            CartItem.user_id == user["id"],
            CartItem.product_id == payload.product_id,
        )
    )
    item = result.scalar_one_or_none()
    return item


# -------------------------------
# ✅ Get user's cart
# -------------------------------
@router.get("/", response_model=list[CartItemOut])
async def get_cart(db: AsyncSession = Depends(get_db), user=Depends(get_current_user)):
    result = await db.execute(
        select(CartItem)
        .options(
            selectinload(CartItem.product).selectinload(Product.category)
        )
        .where(CartItem.user_id == user["id"])
    )
    return result.scalars().all()


# -------------------------------
# ✅ Update quantity
# -------------------------------
@router.patch("/{item_id}", response_model=CartItemOut)
async def update_cart_item(
    item_id: int,
    payload: CartItemUpdate,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    item = await db.get(CartItem, item_id)
    if not item or item.user_id != user["id"]:
        raise HTTPException(status_code=404, detail="Item not found")

    product = await db.get(Product, item.product_id)
    item.quantity = payload.quantity
    item.total_price = product.price * payload.quantity

    await db.commit()

    result = await db.execute(
        select(CartItem)
        .options(
            selectinload(CartItem.product).selectinload(Product.category)
        )
        .where(CartItem.id == item_id)
    )
    return result.scalar_one_or_none()


# -------------------------------
# ✅ Remove item
# -------------------------------
@router.delete("/{item_id}")
async def remove_cart_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
    user=Depends(get_current_user),
):
    item = await db.get(CartItem, item_id)
    if not item or item.user_id != user["id"]:
        raise HTTPException(status_code=404, detail="Item not found")

    await db.delete(item)
    await db.commit()
    return {"message": "Item removed"}


# -------------------------------
# ✅ Clear cart
# -------------------------------
@router.delete("/")
async def clear_cart(db: AsyncSession = Depends(get_db), user=Depends(get_current_user)):
    await db.execute(
        text("DELETE FROM cart_items WHERE user_id = :uid"),
        {"uid": user["id"]},
    )
    await db.commit()
    return {"message": "Cart cleared"}