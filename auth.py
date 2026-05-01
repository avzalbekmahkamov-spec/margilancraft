from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from core.config import settings
from core.database import create_tables
from routers import auth, products, orders

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await create_tables()
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    print(f"✅ MargilanCraft API ishga tushdi — http://localhost:8000")
    print(f"📖 Docs: http://localhost:8000/docs")
    yield
    # Shutdown
    print("👋 API to'xtatildi")

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## MargilanCraft API 🏺

**Marg'ilon gilam va kashtachilik do'koni uchun to'liq API**

### Imkoniyatlar:
- 🛍️ Mahsulotlar: qo'shish, tahrirlash, o'chirish, rasm yuklash
- 🎬 YouTube video: har bir mahsulotga cheksiz video
- 📦 Buyurtmalar: qabul qilish, holat o'zgartirish
- 🔐 Admin panel: JWT autentifikatsiya
- 🌐 Ko'p tillik: UZ / RU / EN
    """,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── STATIC FILES (uploaded images) ──────────────────────
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

# ── STATIC FRONTEND ─────────────────────────────────────
frontend_dir = "../frontend"
if os.path.exists(frontend_dir):
    app.mount("/app", StaticFiles(directory=frontend_dir, html=True), name="frontend")

# ── ROUTERS ─────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(products.router)
app.include_router(orders.router)

# ── ROOT ─────────────────────────────────────────────────
@app.get("/", tags=["Root"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "✅ ishlayapti",
        "docs": "/docs",
        "endpoints": {
            "auth":     "/api/auth/login",
            "products": "/api/products",
            "orders":   "/api/orders",
            "uploads":  "/uploads/{filename}",
        }
    }

@app.get("/health", tags=["Root"])
async def health():
    return {"status": "ok"}
