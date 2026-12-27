"""Test kiểm sức khoẻ adapter cho đường /health (S4) và /healthz (probe nội bộ Cloud Run)."""


def test_s4_health_returns_ok(client_default_config):
    """GET /health trên cấu hình mặc định V1 trả 200 {"status": "ok"} cho cổng chỉ xem S4."""
    resp = client_default_config.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_s4_healthz_still_returns_ok_and_matches_health(client):
    """GET /healthz giữ nguyên hành vi 200 {"status": "ok"} và trùng thân với GET /health."""
    health_resp = client.get("/health")
    healthz_resp = client.get("/healthz")
    assert healthz_resp.status_code == 200
    assert healthz_resp.json() == {"status": "ok"}
    assert health_resp.status_code == healthz_resp.status_code
    assert health_resp.json() == healthz_resp.json()


def test_s4_health_rejects_post_method(client_default_config):
    """Ca ngoài đường thuận: POST /health không được phép (405)."""
    resp = client_default_config.post("/health")
    assert resp.status_code == 405
