from conftest import GOOD_APP, h
from maple_api.risk import risk_score


def test_health_needs_no_key(client):
    assert client.get("/health").json()["status"] == "ok"


def test_missing_and_bad_keys_are_rejected(client):
    assert client.get("/api/v1/customers/C10001").status_code == 401
    r = client.get("/api/v1/customers/C10001", headers={"X-API-Key": "nope"})
    assert r.status_code == 401 and r.json()["detail"]["code"] == "INVALID_API_KEY"


def test_bot_sees_masked_customer_reviewer_sees_full(client):
    bot = client.get("/api/v1/customers/C10001", headers=h("bot")).json()
    assert bot["business_number"].startswith("******") and bot["business_number"].endswith("671")
    assert bot["contact_email"].startswith("****@")
    rev = client.get("/api/v1/customers/C10001", headers=h("reviewer")).json()
    assert rev["business_number"] == "812345671"


def test_unknown_customer_is_404(client):
    r = client.get("/api/v1/customers/C19999", headers=h("bot"))
    assert r.status_code == 404 and r.json()["detail"]["code"] == "CUSTOMER_NOT_FOUND"


def test_create_application_scores_risk(client):
    r = client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("bot"))
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "Submitted" and body["replayed"] is False
    assert body["risk_score"] == risk_score(120000, 480000, 60, "A", 9)


def test_same_payload_is_idempotent_replay(client):
    client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("bot"))
    r = client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("bot"))
    assert r.status_code == 200 and r.json()["replayed"] is True


def test_different_payload_same_id_is_conflict(client):
    client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("bot"))
    r = client.post("/api/v1/loan-applications", json={**GOOD_APP, "amount": 999}, headers=h("bot"))
    assert r.status_code == 409 and r.json()["detail"]["code"] == "DUPLICATE_APPLICATION"


def test_validation_errors_are_422(client):
    r = client.post("/api/v1/loan-applications", json={**GOOD_APP, "application_id": "MPL-12A"}, headers=h("bot"))
    assert r.status_code == 422
    r = client.post("/api/v1/loan-applications", json={**GOOD_APP, "amount": -5}, headers=h("bot"))
    assert r.status_code == 422


def test_kyc_not_verified_is_rejected(client):
    r = client.post("/api/v1/loan-applications",
                    json={**GOOD_APP, "application_id": "MPL-260099", "customer_id": "C10013"}, headers=h("bot"))
    assert r.status_code == 422 and r.json()["detail"]["code"] == "KYC_NOT_VERIFIED"


def test_reviewer_cannot_create(client):
    assert client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("reviewer")).status_code == 403


def test_decision_state_machine_and_rbac(client):
    client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("bot"))
    url = "/api/v1/loan-applications/MPL-260001/decision"
    # reviewer cannot route a Submitted application
    assert client.patch(url, json={"decision": "PendingReview"}, headers=h("reviewer")).status_code == 403
    # bot routes it to review
    assert client.patch(url, json={"decision": "PendingReview"}, headers=h("bot")).json()["status"] == "PendingReview"
    # repeat is a no-op
    assert client.patch(url, json={"decision": "PendingReview"}, headers=h("bot")).json()["unchanged"] is True
    # bot may NOT approve a PendingReview application (segregation of duties)
    assert client.patch(url, json={"decision": "Approved"}, headers=h("bot")).status_code == 403
    # reviewer approves
    r = client.patch(url, json={"decision": "Approved", "comment": "ok"}, headers=h("reviewer", "jamie"))
    assert r.json()["status"] == "Approved" and r.json()["decided_by"] == "reviewer:jamie"
    # no going back
    assert client.patch(url, json={"decision": "AutoApproved"}, headers=h("bot")).status_code == 409


def test_daily_report_and_audit(client):
    client.post("/api/v1/loan-applications", json=GOOD_APP, headers=h("bot"))
    rep = client.get("/api/v1/reports/daily", headers=h("auditor")).json()
    assert rep["total_applications"] == 1 and rep["by_status"] == {"Submitted": 1}
    assert client.get("/api/v1/audit", headers=h("bot")).status_code == 403
    audit = client.get("/api/v1/audit?application_id=MPL-260001", headers=h("auditor")).json()
    assert any(a["outcome"] == "CREATED" and a["actor"] == "pytest" for a in audit)


def test_chaos_returns_503_and_admin_only(client):
    assert client.post("/admin/chaos", json={"api_rate": 1}, headers=h("bot")).status_code == 403
    assert client.post("/admin/chaos", json={"api_rate": 1}, headers=h("admin")).json()["api_rate"] == 1
    r = client.get("/api/v1/customers/C10001", headers=h("bot"))
    assert r.status_code == 503 and r.json()["code"] == "SERVICE_UNAVAILABLE"
    client.post("/admin/chaos", json={"api_rate": 0}, headers=h("admin"))
    assert client.get("/api/v1/customers/C10001", headers=h("bot")).status_code == 200


def test_risk_score_bounds():
    assert risk_score(10_000, 1_000_000, 12, "A", 20) == 20
    assert risk_score(2_000_000, 100_000, 120, "D", 0) == 100
