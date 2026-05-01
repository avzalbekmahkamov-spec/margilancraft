from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from datetime import datetime
from core.database import get_db
from core.security import get_current_admin
from core.config import settings
from models.models import Order, OrderStatusEnum
from schemas.schemas import OrderCreate, OrderUpdate, OrderOut
import httpx

router = APIRouter(prefix="/api/orders", tags=["Orders"])

def make_order_number() -> str:
    now = datetime.utcnow()
    return f"MC-{now.strftime('%Y%m%d')}-{now.strftime('%H%M%S')}"

async def send_telegram(order: Order):
    """Send order notification to Telegram"""
    token   = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        return
    now = datetime.utcnow().strftime("%d.%m.%Y %H:%M")
    text = (
        f"🛍 *Yangi Buyurtma!*\n\n"
        f"📋 *#{order.order_number}*\n"
        f"👤 *Ism:* {order.customer_name}\n"
        f"📞 *Telefon:* {order.customer_phone}\n"
        f"🏺 *Tur:* {order.product_type or '—'}\n"
        f"📐 *O'lcham:* {order.custom_size or '—'}\n"
        f"💬 *Izoh:* {order.comment or '—'}\n"
        f"🕐 *Vaqt:* {now} UTC"
    )
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            await client.post(
                f"https://api.telegram.org/bot{token}/sendMessage",
                json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
            )
    except Exception as e:
        print(f"Telegram xatosi: {e}")

# ── CREATE ORDER (public) ─────────────────────────────────

@router.post("/", response_model=OrderOut, status_code=201)
async def create_order(data: OrderCreate, db: AsyncSession = Depends(get_db)):
    """Submit a new order — saves to DB and sends Telegram notification"""
    order = Order(
        order_number=make_order_number(),
        customer_name=data.customer_name,
        customer_phone=data.customer_phone,
        customer_email=data.customer_email or "",
        product_type=data.product_type or "",
        custom_size=data.custom_size or "",
        comment=data.comment or "",
        status=OrderStatusEnum.new,
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    # Send Telegram (non-blocking)
    await send_telegram(order)
    return order

# ── ADMIN ENDPOINTS ───────────────────────────────────────

@router.get("/", response_model=List[OrderOut])
async def get_orders(
    status: Optional[OrderStatusEnum] = Query(None),
    search: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Get all orders with filters (admin only)"""
    q = select(Order)
    if status:
        q = q.where(Order.status == status)
    if search:
        term = f"%{search}%"
        q = q.where(
            Order.customer_name.ilike(term) |
            Order.customer_phone.ilike(term) |
            Order.order_number.ilike(term)
        )
    q = q.order_by(Order.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(q)
    return result.scalars().all()

@router.get("/stats")
async def get_order_stats(
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Order statistics for dashboard (admin only)"""
    total_q = await db.execute(select(func.count(Order.id)))
    new_q   = await db.execute(select(func.count(Order.id)).where(Order.status == "new"))
    proc_q  = await db.execute(select(func.count(Order.id)).where(Order.status == "processing"))
    done_q  = await db.execute(select(func.count(Order.id)).where(Order.status == "delivered"))
    rev_q   = await db.execute(select(func.coalesce(func.sum(Order.total_usd), 0)))

    return {
        "total": total_q.scalar(),
        "new": new_q.scalar(),
        "processing": proc_q.scalar(),
        "delivered": done_q.scalar(),
        "total_revenue": float(rev_q.scalar()),
    }

@router.get("/{order_id}", response_model=OrderOut)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    q = select(Order).where(Order.id == order_id)
    result = await db.execute(q)
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")
    return order

@router.put("/{order_id}", response_model=OrderOut)
async def update_order(
    order_id: int,
    data: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    """Update order status / AI analysis (admin only)"""
    q = select(Order).where(Order.id == order_id)
    result = await db.execute(q)
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(order, field, value)

    await db.commit()
    await db.refresh(order)
    return order

@router.delete("/{order_id}", status_code=204)
async def delete_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    admin: str = Depends(get_current_admin)
):
    q = select(Order).where(Order.id == order_id)
    result = await db.execute(q)
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Buyurtma topilmadi")
    await db.delete(order)
    await db.commit()
