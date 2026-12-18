import json

import main
from conftest import ADMIN


def test_month_by_country_code(client):
    r = client.get("/api/month/UZ", params={"year": 2026, "month": 3})
    assert r.status_code == 200
    data = r.json()
    assert data["country"] == "UZ"
    assert data["total_days"] == 31
    assert data["total_work_days"] + data["total_weekend_days"] == 31
    # 2026-03-21 (Navro'z) bayram sifatida belgilanadi
    day = next(d for d in data["calendar"] if d["date"] == "2026-03-21")
    assert day["is_holiday"] is True
    assert data["net_work_days"] == data["total_work_days"] - data["holidays_on_work_days"]


def test_month_by_timezone(client):
    r = client.get("/api/month/Asia/Tashkent", params={"year": 2026, "month": 2})
    assert r.status_code == 200
    assert r.json()["country"] == "UZ"
    assert r.json()["total_days"] == 28


def test_time_with_timezone_path(client):
    r = client.get("/api/time/Asia/Tashkent")
    assert r.status_code == 200
    data = r.json()
    assert data["timezone"] == "Asia/Tashkent"
    assert data["utc_offset"] == "+0500"


def test_unknown_region_returns_404(client):
    assert client.get("/api/time/XX").status_code == 404
    assert client.get("/api/month/Not/AZone").status_code == 404
    assert client.get("/api/holidays/XX").status_code == 404


def test_holidays(client):
    r = client.get("/api/holidays/UZ", params={"year": 2026})
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == len(data["holidays"]) > 0
    assert any(h["date"] == "2026-01-01" for h in data["holidays"])


def test_admin_requires_auth(client):
    assert client.get("/admin/api/state").status_code == 401
    assert client.get("/admin/api/state", auth=("admin", "notogri")).status_code == 401
    assert client.get("/admin/api/state", auth=ADMIN).status_code == 200


def test_admin_disabled_without_password(client, monkeypatch):
    monkeypatch.setattr(main, "ADMIN_PASSWORD", "")
    assert client.get("/admin/api/state", auth=("admin", "")).status_code == 503


def test_admin_panel_page(client):
    assert client.get("/admin", auth=ADMIN).status_code == 200
    assert "Admin Control Panel" in client.get("/admin/admin", auth=ADMIN).text


def test_toggle_api(client):
    assert client.post("/admin/api/toggle_api", json={"api": "time", "status": False}, auth=ADMIN).status_code == 200
    assert client.get("/api/time/UZ").status_code == 503
    assert client.post("/admin/api/toggle_api", json={"api": "nope", "status": False}, auth=ADMIN).status_code == 400


def test_rate_limit_blocks_ip_and_unblock(client):
    client.post("/admin/api/set_limit", json={"limit": 2}, auth=ADMIN)
    codes = [client.get("/api/holidays/UZ").status_code for _ in range(4)]
    assert 429 in codes
    assert "testclient" in main.state["blocked_ips"]
    assert client.get("/api/holidays/UZ").status_code == 403
    client.post("/admin/api/unblock_ip", json={"ip": "testclient"}, auth=ADMIN)
    assert client.get("/api/holidays/UZ").status_code == 200


def test_specific_block_and_persistence(client):
    client.post("/admin/api/block_specific", json={"ip": "testclient", "apis": ["month", "bad"]}, auth=ADMIN)
    assert client.get("/api/month/UZ").status_code == 403
    assert client.get("/api/holidays/UZ").status_code == 200
    with open(main.DB_FILE, encoding="utf-8") as f:
        saved = json.load(f)
    assert saved["ip_api_blocks"] == {"testclient": ["month"]}
    client.post("/admin/api/block_specific", json={"ip": "testclient", "apis": []}, auth=ADMIN)
    assert "testclient" not in main.state["ip_api_blocks"]


def test_invalid_limit_rejected(client):
    assert client.post("/admin/api/set_limit", json={"limit": 0}, auth=ADMIN).status_code == 422
