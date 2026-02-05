import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Tokens for test users
TOKENS = {
    "proc_officer": "token_proc_officer",
    "contract_mgr": "token_contract_mgr",
    "compliance": "token_compliance",
    "vendor": "token_vendor"
}

headers = lambda token: {"Authorization": f"Bearer {token}"}


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_smoke():
    response = client.get("/smoke")
    assert response.status_code == 200
    assert response.json()["message"] == "Smoke test passed"


def test_create_purchase_request_authorized():
    payload = {
        "vendor_id": 1,
        "items": [
            {"description": "Item A", "quantity": 2, "unit_price": 10.0},
            {"description": "Item B", "quantity": 1, "unit_price": 20.0}
        ]
    }
    response = client.post("/purchase-requests", json=payload, headers=headers(TOKENS["proc_officer"]))
    assert response.status_code == 201
    data = response.json()
    assert data["vendor_id"] == 1
    assert data["amount"] == 40.0
    assert data["status"] == "Submitted"


def test_create_purchase_request_unauthorized():
    payload = {
        "vendor_id": 1,
        "items": [{"description": "Item A", "quantity": 1, "unit_price": 10.0}]
    }
    # Vendor role not allowed
    response = client.post("/purchase-requests", json=payload, headers=headers(TOKENS["vendor"]))
    assert response.status_code == 403


def test_get_purchase_request_authorized():
    # Create first
    payload = {
        "vendor_id": 1,
        "items": [{"description": "Item A", "quantity": 1, "unit_price": 10.0}]
    }
    create_resp = client.post("/purchase-requests", json=payload, headers=headers(TOKENS["proc_officer"]))
    pr_id = create_resp.json()["request_id"]

    # Procurement officer can get own
    get_resp = client.get(f"/purchase-requests/{pr_id}", headers=headers(TOKENS["proc_officer"]))
    assert get_resp.status_code == 200

    # Compliance auditor can get any
    get_resp2 = client.get(f"/purchase-requests/{pr_id}", headers=headers(TOKENS["compliance"]))
    assert get_resp2.status_code == 200

    # Vendor cannot get
    get_resp3 = client.get(f"/purchase-requests/{pr_id}", headers=headers(TOKENS["vendor"]))
    assert get_resp3.status_code == 403


def test_get_purchase_request_forbidden():
    # Create PR by proc_officer
    payload = {
        "vendor_id": 1,
        "items": [{"description": "Item A", "quantity": 1, "unit_price": 10.0}]
    }
    create_resp = client.post("/purchase-requests", json=payload, headers=headers(TOKENS["proc_officer"]))
    pr_id = create_resp.json()["request_id"]

    # Another procurement officer (simulate by token not in db) - expect 401
    get_resp = client.get(f"/purchase-requests/{pr_id}", headers=headers("invalid_token"))
    assert get_resp.status_code == 401
