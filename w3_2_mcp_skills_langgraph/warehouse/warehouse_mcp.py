import httpx
from mcp.server import MCPServer

BASE_URL = "http://127.0.0.1:8000/"
mcp = MCPServer("warehouse-mcp")


@mcp.tool()
def list_items() -> list[dict]:
    """List all warehouse items and reorder flags."""
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        r = client.get("/items")
        print(r)
        r.raise_for_status()
        return r.json()


@mcp.tool()
def get_item_stock(item_id: str) -> dict:
    """Get stock and reorder status for a single item UUID."""
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        r = client.get(f"/items/{item_id}/stock")
        r.raise_for_status()
        return r.json()


@mcp.tool()
def get_vendors_for_item(item_id: str) -> list[dict]:
    """List vendors quoting an item UUID."""
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        r = client.get(f"/items/{item_id}/vendors")
        r.raise_for_status()
        return r.json()


@mcp.tool()
def create_purchase_order(
    item_id: str, vendor_id: str, order_qty: int, reason: str
) -> dict:
    """Create a PO in SQLite via FastAPI and increment on_hand_quantity."""
    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        r = client.post(
            "/purchase-orders",
            json={
                "item_id": item_id,
                "vendor_id": vendor_id,
                "order_qty": order_qty,
                "reason": reason,
            },
        )
        r.raise_for_status()
        return r.json()


if __name__ == "__main__":
    mcp.run(transport="stdio")
