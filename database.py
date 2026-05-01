from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
from core.database import get_db
from core.security import get_current_admin
from core.config import settings
from models.models import Product, ProductVideo, CategoryEnum
from schemas.schemas import ProductCreate, ProductUpdate, ProductOut, VideoCreate, VideoOut
import re, os, uuid, aiofiles

router = APIRouter(prefix="/api/products", tags=["Products"])

def extract_yt_id(url: str) -> str:
    m = re.search(r'(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})', url)
    return m.group(1) if m else ""

def make_sku(category: str, product_id: int) -> str:
    prefix = "GIL" if category == "carpet" else "KSH"
    return f"{prefix}-{product_id:04d}"

# ── PUBLIC ENDPOINTS ─────────────────────────────────────

@router.get("/", response_model=List[ProductOut])
async def get_products(
    category: Optional[CategoryEnum] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Get all active products (public)"""
    q = select(Product).options(selectinload(Product.videos)).where(Product.is_active == True)
    if category:
        q = q.where(Product.category == category)
    if search:
        term = f"%{search}%"
        q = q.where(
            Product.name_uz.ilike(term) |
            Product.name_ru.ilike(term) |
            Product.name_en.ilike(term)
        )
    q = q.order_by(Product.created_at.desc())
    result = await db.execute(q)
    return result.scalars().all()

@router.get("/{product_id}", response_model=ProductOut)
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)):
    """Get single product by ID (public)"""
    q = select(Product).options(selectinload(Product.videos)).where(Product.id == product_id)
    result = await db.execute(q)
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")
    return product

# ── ADMIN ENDPOINTS ──────────────────────────────────────

@router.post("/", response_model=ProductOut, status_code=201)
async def create_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Create new product (admin only)"""
    product = Product(**data.model_dump())
    db.add(product)
    await db.flush()  # get ID
    product.sku = make_sku(data.category.value, product.id)
    await db.commit()
    await db.refresh(product)
    return product

@router.put("/{product_id}", response_model=ProductOut)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Update product (admin only)"""
    q = select(Product).options(selectinload(Product.videos)).where(Product.id == product_id)
    result = await db.execute(q)
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return product

@router.delete("/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Delete product (admin only)"""
    q = select(Product).where(Product.id == product_id)
    result = await db.execute(q)
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")
    await db.delete(product)
    await db.commit()

# ── IMAGE UPLOAD ─────────────────────────────────────────

@router.post("/{product_id}/upload-image")
async def upload_image(
    product_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Upload product image (admin only)"""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Faqat rasm fayllari qabul qilinadi")

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"Fayl {settings.MAX_FILE_SIZE_MB}MB dan kichik bo'lishi kerak")

    ext = file.filename.split(".")[-1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    upload_path = os.path.join(settings.UPLOAD_DIR, filename)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    async with aiofiles.open(upload_path, "wb") as f:
        await f.write(content)

    image_url = f"/uploads/{filename}"

    q = select(Product).where(Product.id == product_id)
    result = await db.execute(q)
    product = result.scalar_one_or_none()
    if product:
        product.image_url = image_url
        await db.commit()

    return {"image_url": image_url, "filename": filename}

# ── YOUTUBE VIDEOS ───────────────────────────────────────

@router.get("/{product_id}/videos", response_model=List[VideoOut])
async def get_videos(product_id: int, db: AsyncSession = Depends(get_db)):
    """Get all videos for a product (public)"""
    q = select(ProductVideo).where(ProductVideo.product_id == product_id).order_by(ProductVideo.sort_order)
    result = await db.execute(q)
    return result.scalars().all()

@router.post("/{product_id}/videos", response_model=VideoOut, status_code=201)
async def add_video(
    product_id: int,
    data: VideoCreate,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Add YouTube video to product (admin only)"""
    # Check product exists
    q = select(Product).where(Product.id == product_id)
    result = await db.execute(q)
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Mahsulot topilmadi")

    video = ProductVideo(
        product_id=product_id,
        youtube_url=data.youtube_url,
        youtube_id=extract_yt_id(data.youtube_url),
        title=data.title or "",
        sort_order=data.sort_order or 0
    )
    db.add(video)
    await db.commit()
    await db.refresh(video)
    return video

@router.delete("/{product_id}/videos/{video_id}", status_code=204)
async def delete_video(
    product_id: int,
    video_id: int,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Delete video (admin only)"""
    q = select(ProductVideo).where(
        ProductVideo.id == video_id,
        ProductVideo.product_id == product_id
    )
    result = await db.execute(q)
    video = result.scalar_one_or_none()
    if not video:
        raise HTTPException(status_code=404, detail="Video topilmadi")
    await db.delete(video)
    await db.commit()
