from pydantic import BaseModel
from typing import Optional
from app.schemas.product_schema import ProductOut


class CartItemBase(BaseModel):
    product_id: int
    quantity: int = 1


class CartItemCreate(CartItemBase):
    pass


class CartItemUpdate(BaseModel):
    quantity: int


class CartItemOut(BaseModel):
    id: int
    product: Optional[ProductOut] = None
    quantity: int
    total_price: float

    class Config:
        from_attributes = True
