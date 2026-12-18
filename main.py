"""Calendar API: oylik taqvim, aniq vaqt va bayramlar API'lari + admin panel.

Sozlamalar .env faylidan (yoki muhit o'zgaruvchilaridan) o'qiladi, namuna: .env.example
"""

import calendar
import json
import logging
import os
import secrets
import tempfile
import threading
import time
import urllib.request
from collections import deque
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List, Optional

import holidays
import pytz
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

load_dotenv()

logger = logging.getLogger("calendar_api")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# Sozlamalar
# --------------------------------------------------------------------------
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
# Parolning standart qiymati YO'Q: .env'da berilmasa admin panel yopiq turadi.
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
DB_FILE = os.getenv("DB_FILE", os.path.join(BASE_DIR, "data", "db.json"))
DEFAULT_RATE_LIMIT = int(os.getenv("RATE_LIMIT", "3"))
TIME_SOURCE_URL = os.getenv("TIME_SOURCE_URL", "https://www.google.com")
TIME_SYNC_INTERVAL = int(os.getenv("TIME_SYNC_INTERVAL", "600"))  # soniya
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

API_NAMES = ("month", "time", "holidays")

if not ADMIN_PASSWORD:
    logger.warning("ADMIN_PASSWORD berilmagan: admin panel o'chirilgan. .env faylida parol yozing.")

app = FastAPI(
    title="Calendar API",
    description="Oylik taqvim, aniq vaqt va davlat bayramlari API'lari hamda admin boshqaruv paneli.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))
security = HTTPBasic()

# --------------------------------------------------------------------------
# Holat (state) va uni faylda saqlash
# --------------------------------------------------------------------------
state = {
    "api_status": {name: True for name in API_NAMES},
    "rate_limit": DEFAULT_RATE_LIMIT,
    "blocked_ips": [],
    "ip_api_blocks": {},
}

ip_logs = {}
recent_requests = deque(maxlen=1000)


def load_db():
    if not os.path.exists(DB_FILE):
        return
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        logger.warning("%s o'qilmadi (%s), standart sozlamalar ishlatiladi.", DB_FILE, exc)
        return
    api_status = data.get("api_status") or {}
    for name in API_NAMES:
        if name in api_status:
            state["api_status"][name] = bool(api_status[name])
    limit = data.get("rate_limit")
    if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0:
        state["rate_limit"] = limit
    state["blocked_ips"] = list(data.get("blocked_ips") or [])
    state["ip_api_blocks"] = dict(data.get("ip_api_blocks") or {})


def save_db():
    """Holatni faylga xavfsiz (atomik) yozadi: avval vaqtinchalik faylga, keyin almashtiradi."""
    directory = os.path.dirname(DB_FILE) or "."
    payload = {
        "api_status": state["api_status"],
        "rate_limit": state["rate_limit"],
        "blocked_ips": state["blocked_ips"],
        "ip_api_blocks": state["ip_api_blocks"],
    }
    tmp_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".db-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, DB_FILE)
    except OSError:
        logger.exception("%s ga yozib bo'lmadi", DB_FILE)
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


load_db()

# --------------------------------------------------------------------------
# Admin autentifikatsiyasi
# --------------------------------------------------------------------------


def verify_admin(credentials: HTTPBasicCredentials = Depends(security)):
    if not ADMIN_PASSWORD:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin panel o'chirilgan: .env faylida ADMIN_PASSWORD yozilmagan.",
        )
    is_user_ok = secrets.compare_digest(credentials.username.encode(), ADMIN_USERNAME.encode())
    is_pass_ok = secrets.compare_digest(credentials.password.encode(), ADMIN_PASSWORD.encode())
    if not (is_user_ok and is_pass_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Noto'g'ri login yoki parol",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


# --------------------------------------------------------------------------
# So'rovlar jurnali, bloklash va rate limit
# --------------------------------------------------------------------------


def detect_api_name(path: str) -> str:
    for name in API_NAMES:
        if path == f"/api/{name}" or path.startswith(f"/api/{name}/"):
            return name
    return "unknown"


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") or path == "/api":
        client_ip = request.client.host if request.client else "unknown"
        api_name = detect_api_name(path)

        recent_requests.appendleft({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "ip": client_ip,
            "endpoint": path,
            "api_name": api_name,
        })

        if client_ip in state["blocked_ips"]:
            return JSONResponse(status_code=403, content={"detail": "Sizning IP manzilingiz to'liq bloklangan."})

        if api_name in state["ip_api_blocks"].get(client_ip, []):
            return JSONResponse(status_code=403, content={"detail": f"Bu IP uchun {api_name} API bloklangan."})

        if api_name in state["api_status"] and not state["api_status"][api_name]:
            return JSONResponse(status_code=503, content={"detail": f"{api_name} API vaqtinchalik o'chirilgan."})

        now = time.time()
        # Eski yozuvlarni tozalaymiz (xotira cheksiz o'sib ketmasligi uchun)
        if len(ip_logs) > 10000:
            for ip in [ip for ip, ts in ip_logs.items() if not ts or now - ts[-1] > 1]:
                del ip_logs[ip]
        hits = [t for t in ip_logs.get(client_ip, []) if now - t <= 1]
        hits.append(now)
        ip_logs[client_ip] = hits

        if len(hits) > state["rate_limit"]:
            if client_ip not in state["blocked_ips"]:
                state["blocked_ips"].append(client_ip)
                save_db()
                logger.info("IP avtomatik bloklandi: %s", client_ip)
            return JSONResponse(status_code=429, content={"detail": "Limitdan oshib ketdingiz. IP avtomatik bloklandi."})

    return await call_next(request)


# --------------------------------------------------------------------------
# Yordamchi funksiyalar: hudud, vaqt mintaqasi, bayramlar
# --------------------------------------------------------------------------

# Vaqt mintaqasi -> davlat kodi (masalan, Asia/Tashkent -> UZ)
_TZ_TO_COUNTRY = {tz: cc for cc, tzs in pytz.country_timezones.items() for tz in tzs}
# Bir nechta mintaqali davlatlar uchun asosiy (poytaxt) mintaqa
_PREFERRED_TZ = {"UZ": "Asia/Tashkent"}


def resolve_region(region: str):
    """Hududni (ISO kod yoki vaqt mintaqasi) vaqt mintaqasi va davlat kodiga aylantiradi.

    Topilmasa 404 qaytaradi.
    """
    region = region.strip().strip("/")
    code = region.upper()
    if len(code) == 2 and code in pytz.country_timezones:
        return pytz.timezone(_PREFERRED_TZ.get(code, pytz.country_timezones[code][0])), code
    if code in ("UTC", "GMT"):
        return pytz.UTC, None
    try:
        tz = pytz.timezone(region)
    except pytz.UnknownTimeZoneError:
        raise HTTPException(
            status_code=404,
            detail=f"Bunday hudud topilmadi: {region}. ISO kod (UZ, US) yoki vaqt mintaqasi (Asia/Tashkent) kiriting.",
        )
    return tz, _TZ_TO_COUNTRY.get(tz.zone)


def get_country_holidays(country: Optional[str], year: int, lang: Optional[str] = None):
    """Davlat bayramlarini qaytaradi; davlat qo'llab-quvvatlanmasa None."""
    if not country:
        return None
    try:
        kwargs = {"years": year}
        if lang:
            kwargs["language"] = lang
        return holidays.country_holidays(country, **kwargs)
    except NotImplementedError:
        return None


_time_cache = {"offset": 0.0, "synced_at": 0.0, "source": "local"}
_time_lock = threading.Lock()


def accurate_utc_now():
    """Aniq UTC vaqtni qaytaradi.

    Tashqi serverning (standart: Google) "Date" sarlavhasidan server soati bilan farq (offset)
    hisoblanadi va TIME_SYNC_INTERVAL soniya davomida keshda saqlanadi, shuning uchun har bir
    so'rovda tashqi serverga murojaat qilinmaydi. Tarmoq bo'lmasa server soati ishlatiladi.
    """
    with _time_lock:
        if time.time() - _time_cache["synced_at"] > TIME_SYNC_INTERVAL:
            try:
                req = urllib.request.Request(TIME_SOURCE_URL, method="HEAD")
                started = time.time()
                with urllib.request.urlopen(req, timeout=5) as response:
                    date_str = response.headers.get("Date")
                finished = time.time()
                remote = parsedate_to_datetime(date_str).timestamp()
                _time_cache["offset"] = remote - (started + finished) / 2
                _time_cache["source"] = "network"
            except Exception as exc:  # tarmoq xatosi, noto'g'ri sarlavha va h.k.
                logger.warning("Tarmoqdan vaqt olinmadi (%s), server soati ishlatiladi.", exc)
                _time_cache["offset"] = 0.0
                _time_cache["source"] = "local"
            _time_cache["synced_at"] = time.time()
        offset, source = _time_cache["offset"], _time_cache["source"]
    return datetime.fromtimestamp(time.time() + offset, tz=timezone.utc), source


# --------------------------------------------------------------------------
# Ochiq API'lar
# --------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
async def root():
    return {
        "name": "Calendar API",
        "docs": "/docs",
        "admin": "/admin",
        "endpoints": ["/api/month/{region}", "/api/time/{region}", "/api/holidays/{region}"],
    }


@app.get("/health", include_in_schema=False)
async def health():
    return {"status": "ok"}


@app.get("/api/month/{region:path}", summary="Oylik taqvim, ish va dam olish kunlari")
def get_month_data(
    region: str,
    year: Optional[int] = Query(None, ge=1900, le=2100, description="Yil (standart: joriy yil)"),
    month: Optional[int] = Query(None, ge=1, le=12, description="Oy (standart: joriy oy)"),
    lang: Optional[str] = Query(None, description="Bayram nomlari tili, masalan: uz, en_US, ru"),
):
    tz, country = resolve_region(region)
    now = datetime.now(tz)
    year = year or now.year
    month = month or now.month

    country_holidays = get_country_holidays(country, year, lang)

    work_days = weekend_days = holidays_on_workdays = 0
    days_list = []
    for week in calendar.monthcalendar(year, month):
        for weekday, day in enumerate(week):
            if day == 0:
                continue
            date_obj = date(year, month, day)
            is_weekend = weekday >= 5
            holiday_name = country_holidays.get(date_obj) if country_holidays is not None else None
            if is_weekend:
                weekend_days += 1
            else:
                work_days += 1
                if holiday_name:
                    holidays_on_workdays += 1
            days_list.append({
                "date": date_obj.isoformat(),
                "weekday": weekday + 1,  # 1 = dushanba ... 7 = yakshanba
                "is_weekend": is_weekend,
                "is_holiday": bool(holiday_name),
                "holiday_name": holiday_name,
            })

    return {
        "region": region,
        "country": country,
        "timezone": tz.zone,
        "year": year,
        "month": month,
        "current_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "total_days": len(days_list),
        "total_work_days": work_days,
        "total_weekend_days": weekend_days,
        "holidays_on_work_days": holidays_on_workdays,
        "net_work_days": work_days - holidays_on_workdays,
        "holidays_supported": country_holidays is not None,
        "calendar": days_list,
    }


@app.get("/api/time/{region:path}", summary="Hudud bo'yicha aniq joriy vaqt")
def get_current_time(region: str):
    tz, country = resolve_region(region)
    utc_now, source = accurate_utc_now()
    now = utc_now.astimezone(tz)
    return {
        "region": region,
        "country": country,
        "timezone": tz.zone,
        "iso": now.isoformat(timespec="seconds"),
        "utc_offset": now.strftime("%z"),
        "hour": now.hour,
        "minute": now.minute,
        "second": now.second,
        "day": now.day,
        "weekday": now.isoweekday(),
        "week_number": now.isocalendar()[1],
        "month_number": now.month,
        "year": now.year,
        "source": source,
    }


@app.get("/api/holidays/{region}", summary="Davlatning bir yillik bayramlari")
def get_holidays(
    region: str,
    year: Optional[int] = Query(None, ge=1900, le=2100, description="Yil (standart: joriy yil)"),
    lang: Optional[str] = Query(None, description="Bayram nomlari tili, masalan: uz, en_US, ru"),
):
    year = year or datetime.now().year
    code = region.upper()
    country_holidays = get_country_holidays(code, year, lang)
    if country_holidays is None:
        raise HTTPException(
            status_code=404,
            detail=f"Bunday hudud topilmadi: {region}. Iltimos, ISO kod kiriting (masalan: UZ, US).",
        )
    holiday_list = [
        {"date": d.isoformat(), "name": name, "month": d.month, "weekday": d.isoweekday()}
        for d, name in sorted(country_holidays.items())
    ]
    return {"region": code, "year": year, "count": len(holiday_list), "holidays": holiday_list}


# --------------------------------------------------------------------------
# Admin panel va admin API'lari (HTTP Basic Auth)
# --------------------------------------------------------------------------


class ToggleApiBody(BaseModel):
    api: str
    status: bool


class LimitBody(BaseModel):
    limit: int = Field(..., gt=0, le=10000)


class IpBody(BaseModel):
    ip: str = Field(..., min_length=1, max_length=100)


class SpecificBlockBody(BaseModel):
    ip: str = Field(..., min_length=1, max_length=100)
    apis: List[str] = []


@app.get("/admin", include_in_schema=False)
async def admin_redirect():
    return RedirectResponse(url="/admin/admin")


@app.get("/admin/admin", response_class=HTMLResponse, include_in_schema=False)
async def admin_panel(request: Request, admin: str = Depends(verify_admin)):
    return templates.TemplateResponse(request=request, name="admin.html")


@app.get("/admin/api/state", tags=["admin"])
async def get_state(admin: str = Depends(verify_admin)):
    return {"state": state, "recent_requests": list(recent_requests)}


@app.post("/admin/api/toggle_api", tags=["admin"])
async def toggle_api(body: ToggleApiBody, admin: str = Depends(verify_admin)):
    if body.api not in state["api_status"]:
        raise HTTPException(status_code=400, detail=f"Noma'lum API: {body.api}")
    state["api_status"][body.api] = body.status
    save_db()
    return {"success": True}


@app.post("/admin/api/set_limit", tags=["admin"])
async def set_limit(body: LimitBody, admin: str = Depends(verify_admin)):
    state["rate_limit"] = body.limit
    save_db()
    return {"success": True}


@app.post("/admin/api/block_ip", tags=["admin"])
async def block_ip(body: IpBody, admin: str = Depends(verify_admin)):
    if body.ip not in state["blocked_ips"]:
        state["blocked_ips"].append(body.ip)
        save_db()
    return {"success": True}


@app.post("/admin/api/unblock_ip", tags=["admin"])
async def unblock_ip(body: IpBody, admin: str = Depends(verify_admin)):
    if body.ip in state["blocked_ips"]:
        state["blocked_ips"].remove(body.ip)
        ip_logs.pop(body.ip, None)
        save_db()
    return {"success": True}


@app.post("/admin/api/block_specific", tags=["admin"])
async def block_specific(body: SpecificBlockBody, admin: str = Depends(verify_admin)):
    apis = [a for a in dict.fromkeys(body.apis) if a in API_NAMES]
    if apis:
        state["ip_api_blocks"][body.ip] = apis
    else:
        state["ip_api_blocks"].pop(body.ip, None)
    save_db()
    return {"success": True}
