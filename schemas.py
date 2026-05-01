from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
import enum

class CategoryEnum(str, enum.Enum):
    carpet = "carpet"
    embroidery = "embroidery"

class OrderStatusEnum(str, enum.Enum):
    new = "new"
    processing = "processing"
    ready = "ready"
    delivered = "delivered"
    cancelled = "cancelled"

# ── PRODUCT ──────────────────────────────────────────────
class Product(Base):
    __tablename__ = "products"

    id          = Column(Integer, primary_key=True, index=True)
    sku         = Column(String(50), unique=True, index=True)
    category    = Column(Enum(CategoryEnum), nullable=False, index=True)

    # Multilingual names
    name_uz     = Column(String(200), nullable=False)
    name_ru     = Column(String(200), nullable=False)
    name_en     = Column(String(200), nullable=False)

    # Multilingual meta
    meta_uz     = Column(String(300))
    meta_ru     = Column(String(300))
    meta_en     = Column(String(300))

    price_usd   = Column(Float, nullable=False)
    tag         = Column(String(50), default="")          # "new", "top", ""
    image_url   = Column(String(500), default="")
    is_active   = Column(Boolean, default=True)

    created_at  = Column(DateTime(timezone=True), server_default=func.now())
    updated_at  = Column(DateTime(timezone=True), onupdate=func.now())

    # Relations
    videos      = relationship("ProductVideo", back_populates="product", cascade="all, delete-orphan")
    orders      = relationship("OrderItem", back_populates="product")

    def __repr__(self):
        return f"<Product {self.sku}: {self.name_en}>"

# ── PRODUCT VIDEOS ───────────────────────────────────────
class ProductVideo(Base):
    __tablename__ = "product_videos"

    id          = Column(Integer, primary_key=True, index=True)
    product_id  = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    youtube_url = Column(String(500), nullable=False)
    youtube_id  = Column(String(20))                      # extracted video ID
    title       = Column(String(200), default="")
    sort_order  = Column(Integer, default=0)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())

    product     = relationship("Product", back_populates="videos")

    def __repr__(self):
        return f"<Video {self.youtube_id} for Product {self.product_id}>"

# ── ORDER ─────────────────────────────────────────────────
class Order(Base):
    __tablename__ = "orders"

    id              = Column(Integer, primary_key=True, index=True)
    order_number    = Column(String(20), unique=True, index=True)
    customer_name   = Column(String(150), nullable=False)
    customer_phone  = Column(String(30), nullable=False)
    customer_email  = Column(String(150), default="")
    product_type    = Column(String(100))
    custom_size     = Column(String(100))
    comment         = Column(Text, default="")
    status          = Column(Enum(OrderStatusEnum), default=OrderStatusEnum.new, index=True)
    ai_analysis     = Column(Text, default="")            # AI generated response
    total_usd       = Column(Float, default=0)
    created_at      = Column(DateTime(timezone=True), server_default=func.now())
    updated_at      = Column(DateTime(timezone=True), onupdate=func.now())

    items           = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order {self.order_number}: {self.customer_name}>"

# ── ORDER ITEMS ───────────────────────────────────────────
class OrderItem(Base):
    __tablename__ = "order_items"

    id          = Column(Integer, primary_key=True, index=True)
    order_id    = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    product_id  = Column(Integer, ForeignKey("products.id"), nullable=True)
    name        = Column(String(200))
    quantity    = Column(Integer, default=1)
    price_usd   = Column(Float, default=0)

    order       = relationship("Order", back_populates="items")
    product     = relationship("Product", back_populates="orders")
