<p align="center">
  <img src="assets/banner.png" alt="Calendar API — taqvim, aniq vaqt va bayramlar API" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-tayyor-2496ED?logo=docker&logoColor=white">
  <img alt="Litsenziya" src="https://img.shields.io/badge/litsenziya-MIT-green">
</p>

<p align="center">
  <a href="#-loyiha-haqida">Loyiha haqida</a> •
  <a href="#-imkoniyatlar">Imkoniyatlar</a> •
  <a href="#%EF%B8%8F-skrinshotlar">Skrinshotlar</a> •
  <a href="#-tezkor-boshlash">Tezkor boshlash</a> •
  <a href="#%EF%B8%8F-sozlamalar-env">Sozlamalar</a> •
  <a href="#-ochiq-apilar">API'lar</a> •
  <a href="#-admin-panel">Admin panel</a> •
  <a href="#-xavfsizlik">Xavfsizlik</a> •
  <a href="#-testlar">Testlar</a> •
  <a href="#-tez-uchraydigan-muammolar">Muammolar</a> •
  <a href="#-litsenziya">Litsenziya</a>
</p>

---

## 📖 Loyiha haqida

**Calendar API** — FastAPI'da yozilgan kichik, lekin to'liq ishlaydigan servis. U uchta ochiq API beradi:

1. **Oylik taqvim** — tanlangan oyning barcha kunlari, ish kunlari, dam olish kunlari va bayramlar.
2. **Aniq vaqt** — istalgan davlat yoki vaqt mintaqasi bo'yicha joriy soat, kun, hafta raqami.
3. **Bayramlar** — davlatning bir yillik rasmiy bayramlari (o'zbek, rus, ingliz va boshqa tillarda).

Shu bilan birga, API'larga kelayotgan har bir so'rovni jonli kuzatish, IP'larni bloklash, API'larni yoqib-o'chirish va so'rovlar limitini boshqarish uchun **parol bilan himoyalangan admin panel** bor.

Loyiha Docker bilan ham, oddiy Python bilan ham bir necha buyruqda ishga tushadi.

---

## ✨ Imkoniyatlar

| Imkoniyat | Tavsif |
|---|---|
| 🗓 Oylik taqvim | Ish kunlari, shanba-yakshanba, bayram kunlari va bayramlarsiz sof ish kunlari soni |
| 🕒 Aniq vaqt | Server soati xato bo'lsa ham to'g'ri vaqt: tashqi serverdan vaqt farqi olinib, keshlanadi |
| 🎉 Bayramlar | 200 dan ortiq davlat (`holidays` kutubxonasi), `lang=uz` bilan o'zbekcha nomlar |
| 🌍 Hudud tanlash | ISO kod (`UZ`, `US`, `RU`) yoki vaqt mintaqasi (`Asia/Tashkent`, `Europe/Moscow`) |
| 🛡 Rate limit | 1 soniyada bitta IP'dan ruxsat etilgan so'rovlar soni; oshsa IP avtomatik bloklanadi |
| 🚫 IP bloklash | IP'ni to'liq yoki faqat tanlangan API'lar uchun bloklash |
| 🎛 API'larni boshqarish | Har bir API'ni alohida yoqish/o'chirish (o'chiq API `503` qaytaradi) |
| 💾 Holatni saqlash | Sozlamalar va bloklar `data/db.json` faylida saqlanadi, qayta ishga tushganda yo'qolmaydi |
| 📘 Avtomatik hujjat | Swagger UI (`/docs`) va ReDoc (`/redoc`) |
| 🐳 Docker | `Dockerfile`, `docker-compose.yml`, healthcheck, root bo'lmagan foydalanuvchi |

### Qanday ishlaydi

```mermaid
flowchart LR
    U[Mijoz] -->|GET /api/...| M{Middleware}
    M -->|IP bloklangan| B[403]
    M -->|API o'chirilgan| D[503]
    M -->|Limitdan oshdi| R[429 + IP avtomatik bloklanadi]
    M -->|Hammasi joyida| A[API javobi 200]
    M -. jurnal .-> L[(So'nggi 1000 ta so'rov)]
    Admin[Admin panel] -->|Basic Auth| S[(data/db.json)]
    S --> M
    L --> Admin
```

---

## 🖼️ Skrinshotlar

**Admin panel: jonli so'rovlar va bloklangan IP'lar**

<p align="center"><img src="assets/screenshots/admin-dashboard.png" alt="Admin panel: jonli so'rovlar" width="100%"></p>

**O'ng tugma menyusi: bitta IP uchun tanlangan API'larni bloklash**

<p align="center"><img src="assets/screenshots/admin-context-menu.png" alt="Admin panel: IP uchun API'larni bloklash menyusi" width="100%"></p>

**Sozlamalar: API'larni yoqish/o'chirish va rate limit**

<p align="center"><img src="assets/screenshots/admin-settings.png" alt="Admin panel: sozlamalar" width="100%"></p>

**API javoblari** *(bayramlar ro'yxati rasmda qisqartirilgan)*

<p align="center"><img src="assets/screenshots/api-javoblar.png" alt="API javoblari: aniq vaqt va bayramlar" width="100%"></p>

> Rasmlardagi IP manzillar namuna uchun ajratilgan hujjat diapazonlaridan (192.0.2.x, 198.51.100.x, 203.0.113.x) olingan.

---

## 🚀 Tezkor boshlash

Avval repozitoriyni yuklab oling va sozlamalar faylini yarating:

```bash
git clone https://github.com/AxmatovB/Calendar_API.git
cd Calendar_API
cp .env.example .env        # Windows: copy .env.example .env
```

So'ng `.env` faylini oching va **albatta** `ADMIN_PASSWORD` ga o'zingizning kuchli parolingizni yozing.

### 1-usul: Docker orqali (tavsiya etiladi)

```bash
docker compose up -d --build
```

- To'xtatish: `docker compose down`
- Loglarni ko'rish: `docker compose logs -f`
- Holat (`db.json`) `calendar_data` nomli Docker volume'da saqlanadi, konteyner qayta yaratilsa ham o'chmaydi.

### 2-usul: Docker'siz (lokal kompyuterda)

Python 3.10 yoki undan yangi versiya kerak.

```bash
python -m venv venv
# Linux / macOS:
source venv/bin/activate
# Windows:
venv\Scripts\activate

pip install -r requirements.txt
python run.py
```

Ishga tushgach:

| Manzil | Nima bor |
|---|---|
| http://localhost:2006/docs | Swagger UI: barcha API'larni brauzerdan sinab ko'rish |
| http://localhost:2006/admin | Admin panel (login va parol `.env` dan) |
| http://localhost:2006/api/time/UZ | Birinchi so'rov uchun namuna |

---

## ⚙️ Sozlamalar (.env)

Barcha sozlamalar `.env` faylidan yoki muhit o'zgaruvchilaridan o'qiladi. Namuna: [`.env.example`](.env.example).

| O'zgaruvchi | Standart qiymat | Tavsif |
|---|---|---|
| `ADMIN_USERNAME` | `admin` | Admin panel logini |
| `ADMIN_PASSWORD` | *(bo'sh)* | Admin panel paroli. **Bo'sh bo'lsa, admin panel o'chiq turadi** (`503`) |
| `DB_FILE` | `data/db.json` | Holat saqlanadigan fayl |
| `RATE_LIMIT` | `3` | 1 soniyada bitta IP'dan ruxsat etilgan so'rovlar (boshlang'ich qiymat, keyin admin paneldan o'zgartiriladi) |
| `TIME_SOURCE_URL` | `https://www.google.com` | Aniq vaqt olinadigan sayt (javobidagi `Date` sarlavhasi ishlatiladi) |
| `TIME_SYNC_INTERVAL` | `600` | Vaqt farqini qayta tekshirish oralig'i, soniyada |
| `CORS_ORIGINS` | `*` | API'ga qaysi saytlardan murojaat qilish mumkin, vergul bilan |
| `HOST` / `PORT` | `0.0.0.0` / `2006` | `run.py` uchun server manzili va porti |
| `RELOAD` | `1` | `run.py` kod o'zgarganda serverni qayta yuklasinmi (`0` = yo'q) |

> ⚠️ `.env` faylini hech qachon Git'ga qo'shmang. U `.gitignore` va `.dockerignore` ro'yxatlarida bor.

---

## 🌐 Ochiq API'lar

Hudud (`{region}`) sifatida ikki xil qiymat berish mumkin:

- **ISO davlat kodi:** `UZ`, `US`, `RU`, `KZ`, `TR` ... (katta-kichik harf farqi yo'q)
- **Vaqt mintaqasi:** `Asia/Tashkent`, `Europe/Moscow`, `America/New_York`, `UTC` ...

Noto'g'ri hudud berilsa, API `404` va tushuntirish xabarini qaytaradi.

### 1. Oylik taqvim — `GET /api/month/{region}`

| Parametr | Majburiy | Tavsif |
|---|---|---|
| `region` | ha | ISO kod yoki vaqt mintaqasi |
| `year` | yo'q | Yil, 1900–2100 (standart: joriy yil) |
| `month` | yo'q | Oy, 1–12 (standart: joriy oy) |
| `lang` | yo'q | Bayram nomlari tili: `uz`, `en_US`, `ru` ... |

```bash
curl "http://localhost:2006/api/month/UZ?year=2027&month=3&lang=uz"
```

```json
{
  "region": "UZ",
  "country": "UZ",
  "timezone": "Asia/Tashkent",
  "year": 2027,
  "month": 3,
  "current_time": "2026-12-18 16:33:27",
  "total_days": 31,
  "total_work_days": 23,
  "total_weekend_days": 8,
  "holidays_on_work_days": 3,
  "net_work_days": 20,
  "holidays_supported": true,
  "calendar": [
    { "date": "2027-03-21", "weekday": 7, "is_weekend": true,  "is_holiday": true, "holiday_name": "Navroʻz bayrami" },
    { "date": "2027-03-22", "weekday": 1, "is_weekend": false, "is_holiday": true, "holiday_name": "Navroʻz bayrami (koʻchirilgan)" }
  ]
}
```

*(`calendar` ro'yxatida oyning barcha kunlari bo'ladi, bu yerda qisqartirib ko'rsatilgan.)*

| Maydon | Ma'nosi |
|---|---|
| `total_work_days` | Dushanba–juma kunlari soni |
| `total_weekend_days` | Shanba–yakshanba kunlari soni |
| `holidays_on_work_days` | Ish kuniga to'g'ri kelgan bayramlar soni |
| `net_work_days` | Bayramlarni hisobga olgandagi sof ish kunlari |
| `weekday` | 1 = dushanba ... 7 = yakshanba |
| `holidays_supported` | Shu davlat uchun bayramlar ma'lumoti bormi |

### 2. Aniq vaqt — `GET /api/time/{region}`

```bash
curl http://localhost:2006/api/time/Asia/Tashkent
```

```json
{
  "region": "Asia/Tashkent",
  "country": "UZ",
  "timezone": "Asia/Tashkent",
  "iso": "2026-12-18T16:33:27+05:00",
  "utc_offset": "+0500",
  "hour": 16,
  "minute": 33,
  "second": 27,
  "day": 18,
  "weekday": 5,
  "week_number": 51,
  "month_number": 12,
  "year": 2026,
  "source": "network"
}
```

`source` maydoni vaqt qayerdan olinganini bildiradi:

- `network` — tashqi serverdan (standart: Google) olingan aniq vaqt;
- `local` — tarmoq bo'lmagani uchun server soati ishlatildi.

Tashqi serverga har bir so'rovda emas, `TIME_SYNC_INTERVAL` soniyada bir marta murojaat qilinadi, shuning uchun API tez ishlaydi.

### 3. Bayramlar — `GET /api/holidays/{region}`

| Parametr | Majburiy | Tavsif |
|---|---|---|
| `region` | ha | Faqat ISO davlat kodi (`UZ`, `US` ...) |
| `year` | yo'q | Yil, 1900–2100 (standart: joriy yil) |
| `lang` | yo'q | Bayram nomlari tili: `uz`, `en_US`, `ru` ... |

```bash
curl "http://localhost:2006/api/holidays/UZ?year=2027&lang=uz"
```

```json
{
  "region": "UZ",
  "year": 2027,
  "count": 12,
  "holidays": [
    { "date": "2027-01-01", "name": "Yangi yil", "month": 1, "weekday": 5 },
    { "date": "2027-03-08", "name": "Xotin-qizlar kuni", "month": 3, "weekday": 1 },
    { "date": "2027-03-09", "name": "Roʻza hayit (taxminiy)", "month": 3, "weekday": 2 }
  ]
}
```

> ℹ️ Diniy bayramlar (Ro'za hayit, Qurbon hayit) oy taqvimiga bog'liq, shuning uchun kelgusi yillar uchun ular "taxminiy" deb belgilanadi.

### Javob kodlari

| Kod | Qachon |
|---|---|
| `200` | Muvaffaqiyatli |
| `403` | IP to'liq yoki shu API uchun bloklangan |
| `404` | Hudud topilmadi |
| `422` | Parametr noto'g'ri (masalan, `month=13`) |
| `429` | Limitdan oshdi, IP avtomatik bloklandi |
| `503` | API admin tomonidan o'chirilgan |

---

## 🔐 Admin panel

**Manzil:** http://localhost:2006/admin

Brauzer login va parol so'raydi (HTTP Basic Auth). Ular `.env` faylidagi `ADMIN_USERNAME` va `ADMIN_PASSWORD`. Parol yozilmagan bo'lsa, panel ochilmaydi.

### Panel imkoniyatlari

**User Control** bo'limi:

- **Live Requests** — API'ga kelgan so'nggi 1000 ta so'rov: IP, manzil, qaysi API va vaqti. Ro'yxat har 1,5 soniyada yangilanadi.
- **Qidiruv** — IP yoki manzil bo'yicha.
- **Unique IPs Only** — har bir IP faqat bir marta ko'rsatiladi.
- **Ikki marta bosish** — so'rov ustiga ikki marta bossangiz, o'sha IP to'liq bloklanadi.
- **O'ng tugma** — o'sha IP uchun faqat tanlangan API'larni (Month, Time, Holidays) bloklash menyusi.
- **Blocked IPs** — bloklangan IP'lar; ikki marta bosib blokdan chiqariladi.

**Settings** bo'limi:

- Har bir API'ni alohida yoqish/o'chirish.
- Rate limit: 1 soniyada bitta IP'dan ruxsat etilgan so'rovlar soni.

### Admin REST API'lari

Hammasi HTTP Basic Auth talab qiladi va JSON qabul qiladi.

| Metod va manzil | So'rov tanasi | Vazifasi |
|---|---|---|
| `GET /admin/api/state` | — | Holat va so'nggi so'rovlar jurnali |
| `POST /admin/api/toggle_api` | `{"api": "time", "status": false}` | API'ni yoqish/o'chirish |
| `POST /admin/api/set_limit` | `{"limit": 5}` | Rate limitni o'zgartirish |
| `POST /admin/api/block_ip` | `{"ip": "1.2.3.4"}` | IP'ni to'liq bloklash |
| `POST /admin/api/unblock_ip` | `{"ip": "1.2.3.4"}` | IP'ni blokdan chiqarish |
| `POST /admin/api/block_specific` | `{"ip": "1.2.3.4", "apis": ["month"]}` | IP uchun tanlangan API'larni bloklash (`[]` bersangiz blok olib tashlanadi) |

Misol:

```bash
curl -u admin:SIZNING_PAROLINGIZ -X POST http://localhost:2006/admin/api/set_limit \
     -H "Content-Type: application/json" -d '{"limit": 5}'
```

---

## 🛡 Xavfsizlik

- Parol kodda yoki repozitoriyda saqlanmaydi, faqat `.env` da. Kodda standart parol yo'q.
- Login va parol `secrets.compare_digest` bilan tekshiriladi (vaqt bo'yicha hujumlardan himoya).
- Admin panel so'rovlar jurnalini `textContent` orqali chiqaradi, shuning uchun manzilga yozilgan HTML/JavaScript kod admin brauzerida ishlamaydi (XSS himoyasi).
- Admin API'lari kiruvchi ma'lumotni tekshiradi (Pydantic): noto'g'ri qiymat `422` yoki `400` qaytaradi.
- Docker konteyner root emas, `appuser` nomidan ishlaydi.

**Muhim tavsiyalar:**

- Internetga chiqarishda admin panelni **HTTPS** orqali oching (masalan, Nginx yoki Caddy orqasida). Basic Auth parolni shifrlamaydi, uni faqat HTTPS himoya qiladi.
- Server Nginx kabi proxy orqasida tursa, barcha so'rovlar proxy IP'sidan kelgandek ko'rinadi va limit hammani birdan bloklashi mumkin. Buning oldini olish uchun uvicorn'ni `--proxy-headers --forwarded-allow-ips="127.0.0.1"` bilan ishga tushiring.
- Limitdan oshgan IP **doimiy** bloklanadi va faqat admin paneldan chiqariladi. Ko'p so'rov yuboradigan mijozlaringiz bo'lsa, limitni oshiring.

---

## 📂 Loyiha tuzilmasi

```text
Calendar_API/
├── main.py               # FastAPI ilova: API'lar, middleware, admin API
├── run.py                # Lokal ishga tushirish (python run.py)
├── templates/
│   └── admin.html        # Admin panel sahifasi
├── tests/
│   ├── conftest.py       # Test sozlamalari
│   └── test_api.py       # API va admin panel testlari
├── assets/
│   ├── banner.png        # README banneri
│   └── screenshots/      # README uchun rasmlar
├── data/                 # db.json shu yerda yaratiladi (Git'ga qo'shilmaydi)
├── requirements.txt      # Ishlash uchun kutubxonalar
├── requirements-dev.txt  # Testlar uchun qo'shimcha kutubxonalar
├── .env.example          # Sozlamalar namunasi
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
└── LICENSE
```

---

## 🧪 Testlar

```bash
pip install -r requirements-dev.txt
pytest -q
```

Testlar tarmoqqa chiqmaydi va vaqtinchalik `db.json` dan foydalanadi. Ular quyidagilarni tekshiradi: taqvim va bayramlar hisobi, vaqt mintaqalari, noto'g'ri hudud uchun `404`, admin parol tekshiruvi, API'ni o'chirish, rate limit va avtomatik bloklash, IP uchun qisman blok va holatning faylga saqlanishi.

---

## ❓ Tez uchraydigan muammolar

**Admin panel `503` qaytaryapti.**
`.env` faylida `ADMIN_PASSWORD` yozilmagan. Uni yozing va serverni qayta ishga tushiring.

**Hamma so'rovlarim `403` qaytaryapti.**
IP'ingiz limitdan oshgani uchun avtomatik bloklangan. Admin panelda **Blocked IPs** ro'yxatidan uni ikki marta bosib chiqaring.

**`/api/time/...` javobida `"source": "local"`.**
Server tashqi saytga (`TIME_SOURCE_URL`) ulana olmadi, shuning uchun server soati ishlatildi. Internetni yoki `TIME_SOURCE_URL` ni tekshiring.

**`/api/holidays/...` `404` qaytaryapti.**
Bayramlar API'si faqat ISO davlat kodini qabul qiladi (`UZ`, `US`), vaqt mintaqasini emas.

**Port band.**
`.env` da `PORT` ni o'zgartiring (Docker uchun `docker-compose.yml` dagi `ports` qatorini ham).

---

## 📄 Litsenziya

[MIT](LICENSE) © 2026 Axmatov Boburjon
