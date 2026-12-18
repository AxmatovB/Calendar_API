import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# Testlar uchun sozlamalar (main import qilinishidan oldin)
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "test-parol"
os.environ["TIME_SOURCE_URL"] = "http://127.0.0.1:9"  # tarmoqqa chiqmaslik uchun


@pytest.fixture()
def client(tmp_path, monkeypatch):
    import main
    from fastapi.testclient import TestClient

    monkeypatch.setattr(main, "DB_FILE", str(tmp_path / "db.json"))
    main.state.update({
        "api_status": {name: True for name in main.API_NAMES},
        "rate_limit": 1000,
        "blocked_ips": [],
        "ip_api_blocks": {},
    })
    main.ip_logs.clear()
    main.recent_requests.clear()
    return TestClient(main.app)


ADMIN = ("admin", "test-parol")
