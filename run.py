import os

import uvicorn
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "2006"))
    print("🚀 API va Admin Panel ishga tushirilmoqda...")
    print(f"🌐 Admin Panel manzili: http://localhost:{port}/admin")
    print(f"📘 API Dokumentatsiya: http://localhost:{port}/docs")
    uvicorn.run("main:app", host=host, port=port, reload=os.getenv("RELOAD", "1") == "1")
