"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ProductBase(BaseModel):
    """Base product schema with common fields"""
    name: str = Field(..., min_length=1, max_length=255, description="Product name")
    category: str = Field(..., min_length=1, max_length=100, description="Product category")
    quantity: int = Field(..., ge=0, description="Quantity in stock")
    price: float = Field(..., ge=0, description="Unit price")


class ProductCreate(ProductBase):
    """Schema for creating a new product"""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product (all fields optional)"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    category: Optional[str] = Field(None, min_length=1, max_length=100)
    quantity: Optional[int] = Field(None, ge=0)
    price: Optional[float] = Field(None, ge=0)


class ProductResponse(ProductBase):
    """Schema for product response"""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class QuantityUpdate(BaseModel):
    """Schema for updating a single product quantity"""
    product_id: int
    quantity: int = Field(..., ge=0)


class BulkQuantityUpdate(BaseModel):
    """Schema for bulk quantity updates"""
    updates: List[QuantityUpdate] = Field(..., min_length=1)


# ── Added: referenced by inventory.router /bulk/create but was missing ────────
class BulkProductCreate(BaseModel):
    """Schema for bulk product creation"""
    products: List[ProductCreate] = Field(..., min_length=1)


class InventoryStatistics(BaseModel):
    """Schema for inventory statistics"""
    total_products: int = Field(..., description="Total number of products")
    total_quantity: int = Field(..., description="Total units in inventory")
    total_value: float = Field(..., description="Total inventory value")
    average_price: float = Field(..., description="Average product price")
    categories_count: int = Field(..., description="Number of unique categories")
    low_stock_count: int = Field(..., description="Number of products with quantity < 10")


class ErrorResponse(BaseModel):
    """Schema for error responses"""
    detail: str
    status_code: int
