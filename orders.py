from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from models.models import CategoryEnum, OrderStatusEnum
import re

# ── AUTH ─────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    admin_username: str

# ── VIDEO ────────────────────────────────────────────────
class VideoCreate(BaseModel):
    youtube_url: str
    title: Optional[str] = ""
    sort_order: Optional[int] = 0

    @validator("youtube_url")
    def validate_youtube(cls, v):
        pattern = r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})'
        if not re.search(pattern, v):
            raise ValueError("Noto'g'ri YouTube havola")
        return v

class VideoOut(BaseModel):
    id: int
    youtube_url: str
    youtube_id: Optional[str]
    title: str
    sort_order: int
    created_at: datetime

    class Config:
        from_attributes = True

# ── PRODUCT ──────────────────────────────────────────────
class ProductCreate(BaseModel):
    category: CategoryEnum
    name_uz: str = Field(..., min_length=2, max_length=200)
    name_ru: str = Field(..., min_length=2, max_length=200)
    name_en: str = Field(..., min_length=2, max_length=200)
    meta_uz: Optional[str] = ""
    meta_ru: Optional[str] = ""
    meta_en: Optional[str] = ""
    price_usd: float = Field(..., gt=0)
    tag: Optional[str] = ""
    image_url: Optional[str] = ""

class ProductUpdate(BaseModel):
    name_uz: Optional[str] = None
    name_ru: Optional[str] = None
    name_en: Optional[str] = None
    meta_uz: Optional[str] = None
    meta_ru: Optional[str] = None
    meta_en: Optional[str] = None
    price_usd: Optional[float] = None
    tag: Optional[str] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None

class ProductOut(BaseModel):
    id: int
    sku: str
    category: CategoryEnum
    name_uz: str
    name_ru: str
    name_en: str
    meta_uz: Optional[str]
    meta_ru: Optional[str]
    meta_en: Optional[str]
    price_usd: float
    tag: str
    image_url: str
    is_active: bool
    created_at: datetime
    videos: List[VideoOut] = []

    class Config:
        from_attributes = True

# ── ORDER ────────────────────────────────────────────────
class OrderCreate(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=150)
    customer_phone: str = Field(..., min_length=7, max_length=30)
    customer_email: Optional[str] = ""
    product_type: Optional[str] = ""
    custom_size: Optional[str] = ""
    comment: Optional[str] = ""

class OrderUpdate(BaseModel):
    status: Optional[OrderStatusEnum] = None
    ai_analysis: Optional[str] = None
    total_usd: Optional[float] = None

class OrderOut(BaseModel):
    id: int
    order_number: str
    customer_name: str
    customer_phone: str
    customer_email: str
    product_type: str
    custom_size: str
    comment: str
    status: OrderStatusEnum
    ai_analysis: str
    total_usd: float
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

# ── STATS ────────────────────────────────────────────────
class DashboardStats(BaseModel):
    total_products: int
    total_orders: int
    new_orders: int
    processing_orders: int
    delivered_orders: int
    total_revenue: float
