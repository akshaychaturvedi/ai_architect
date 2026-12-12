from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from Worksheets.w3_1_reAct.order_service import app, get_order_service
from Worksheets.w3_1_reAct.service_handler import OrderService


def test_credit_block_and_release(tmp_path):
    service = OrderService(str(tmp_path / "test.db"))
    app.dependency_overrides[get_order_service] = lambda: service
    client = TestClient(app)

    customer = client.post("/sap/customers", json={
        "first_name": "Asha", "last_name": "Rao", "total_credit_limit": "1000"
    }).json()
    base = f"/sap/customers/{customer['customer_id']}"

    def order(price):
        item = {"product_id": str(uuid4()), "product_name": "Pump",
                "quantity": 1, "unit_price": price}
        return client.post(f"{base}/orders", json={"items": [item]}).json()

    assert order("600.50")["status"] == "open"
    blocked = order("500")
    assert blocked["status"] == "blocked"
    assert len(client.get("/sap/orders/blocked").json()) == 1

    release = f"/sap/orders/release-order/{blocked['order_id']}"
    assert client.post(release).json()["status"] == "released"
    assert client.post(release).status_code == 409

    assert Decimal(client.get(f"{base}/credit").json()["available_credit"]) == Decimal("-100.50")
    assert client.post(f"/sap/orders/cancel-order/{blocked['order_id']}").status_code == 200
    assert Decimal(client.get(f"{base}/credit").json()["available_credit"]) == Decimal("399.50")
    assert client.get(f"/sap/orders/{blocked['order_id']}").status_code == 200
    assert len(client.get("/sap/customers").json()) == 1
    assert len(client.get("/sap/").json()) == 11
    assert client.delete(base).status_code == 204
    assert client.get(base).status_code == 404
    app.dependency_overrides.clear()
