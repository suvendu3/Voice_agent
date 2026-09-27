from fastapi.testclient import TestClient

from services.mock_crm.main import app as crm_app
from services.mock_crm.store import STORE
from services.web.main import app as web_app


def test_mock_crm_requires_service_key_and_hides_pin():
    STORE.reset()
    client = TestClient(crm_app)
    assert client.get("/plans").status_code == 401
    response = client.get("/customers/%2B919876543210", headers={"x-api-key": "dev-key"})
    assert response.status_code == 200
    assert "pin" not in response.json()


def test_mock_crm_returns_catalogue_and_coverage():
    client = TestClient(crm_app)
    headers = {"x-api-key": "dev-key"}
    assert len(client.get("/plans", headers=headers).json()) == 4
    coverage = client.get("/coverage/560001", headers=headers).json()
    assert coverage["city"] == "Bengaluru"
    assert coverage["5g"] == "available"


def test_web_client_health_and_static_page():
    client = TestClient(web_app)
    assert client.get("/health").json() == {"status": "ok"}
    assert "Nova Telecom" in client.get("/").text
