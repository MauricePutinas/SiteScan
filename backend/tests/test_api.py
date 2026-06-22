"""End-to-End-API im Mock-Modus (kein Netz, kein Chromium)."""

from __future__ import annotations

import time


def _run_audit_to_done(client, url: str) -> dict:
    resp = client.post("/api/audits", json={"url": url})
    assert resp.status_code == 202, resp.text
    data = resp.json()
    aid = data["id"]

    status = ""
    for _ in range(200):
        s = client.get(f"/api/audits/{aid}")
        assert s.status_code == 200
        status = s.json()["status"]
        if status in ("done", "failed"):
            break
        time.sleep(0.02)
    assert status == "done", f"Audit nicht fertig: {status}"
    return data


def test_healthz(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["mock_mode"] is True


def test_methodik_has_sources(client):
    r = client.get("/api/methodik")
    assert r.status_code == 200
    body = r.json()
    assert body["version"]
    assert len(body["sources"]) >= 3
    assert "baseline_cvr" in body["assumptions"]


def test_full_audit_flow(client):
    data = _run_audit_to_done(client, "https://8.8.8.8")
    slug = data["slug"]

    r = client.get(f"/api/reports/{slug}")
    assert r.status_code == 200, r.text
    report = r.json()
    assert 0 <= report["total_score"] <= 100
    assert report["grade"] in list("ABCDEF")
    assert report["loss"]["eur_mid"] >= 0
    assert report["headline"]
    assert len(report["checks"]) >= 12
    assert set(report["subscores"]) == {"performance", "mobile", "conversion", "trust"}
    check_keys = {c["key"] for c in report["checks"]}
    assert {"social", "maps", "title", "image_alt"} <= check_keys

    # PDF-Report
    pdf = client.get(f"/api/reports/{slug}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    # Share-Card (PNG)
    card = client.get(f"/api/reports/{slug}/card.png")
    assert card.status_code == 200
    assert card.headers["content-type"] == "image/png"
    assert card.content[:8] == b"\x89PNG\r\n\x1a\n"

    # OG-Share-Seite
    share = client.get(f"/share/{slug}")
    assert share.status_code == 200
    assert "og:image" in share.text
    assert slug in share.text

    # Lead anlegen
    lead = client.post(
        "/api/leads",
        json={"audit_id": data["id"], "email": "gf@example.com", "consent": True, "source": "report"},
    )
    assert lead.status_code == 201
    assert lead.json()["ok"] is True


def test_invalid_domain_rejected(client):
    r = client.post("/api/audits", json={"url": "http://127.0.0.1"})
    assert r.status_code == 400


def test_cache_returns_same_slug(client):
    first = _run_audit_to_done(client, "https://1.1.1.1")
    again = client.post("/api/audits", json={"url": "https://1.1.1.1"})
    assert again.status_code == 202
    assert again.json()["cached"] is True
    assert again.json()["slug"] == first["slug"]
