from pydantic import BaseModel
from typing import Optional

from app.schemas.category_schema import CategoryOut


class ProductBase(BaseModel):
    name: str
    description: Optional[str] = None
    category_id: Optional[int] = None
    price: float
    stock: int
    type: str
    image_url: Optional[str] = None

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    price: Optional[float] = None
    stock: Optional[int] = None
    type: Optional[str] = None
    image_url: Optional[str] = None

class ProductOut(ProductBase):
    id: int
    category: Optional[CategoryOut] = None
    class Config:
        from_attributes = True
