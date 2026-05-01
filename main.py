# ── DATABASE ──────────────────────────────
DATABASE_URL=postgresql+asyncpg://postgres:your_password@localhost:5432/margilancraft

# ── JWT SECRET ────────────────────────────
SECRET_KEY=your-super-secret-key-change-this-in-production-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440

# ── ADMIN ─────────────────────────────────
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
ADMIN_EMAIL=admin@margilancraft.uz

# ── APP ───────────────────────────────────
APP_NAME=MargilanCraft API
APP_VERSION=1.0.0
DEBUG=True
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000,http://127.0.0.1:8000

# ── TELEGRAM ──────────────────────────────
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrSTUvwxYZ
TELEGRAM_CHAT_ID=123456789

# ── UPLOADS ───────────────────────────────
UPLOAD_DIR=uploads
MAX_FILE_SIZE_MB=10
