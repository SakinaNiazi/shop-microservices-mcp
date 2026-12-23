import os
from typing import Annotated

import httpx
from mcp.server.mcpserver import Elicit, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from mcp.server import MCPServer
from pydantic import BaseModel

# Address of our Inventory service
INVENTORY_URL = os.getenv(
    "INVENTORY_URL",
    "http://localhost:8000"
)
ORDERS_URL = os.getenv(
    "ORDERS_URL",
    "http://localhost:8001"
)
READS = ToolAnnotations(
    read_only_hint=True,
    open_world_hint=False
)

WRITES = ToolAnnotations(
    read_only_hint=False,
    destructive_hint=False,
    idempotent_hint=False,
    open_world_hint=False
)
def send(method: str, url: str, **kwargs) -> httpx.Response:
    """Make one HTTP request to another shop service."""
    try:
        return httpx.request(method, url, timeout=2, **kwargs)
    except httpx.RequestError:
        raise ToolError(
            f"{url.split('/')[2]} cannot be reached. Try again later."
        )


def reason(response: httpx.Response) -> str:
    """Extract a useful explanation from an HTTP error."""
    detail = response.json().get(
        "detail",
        f"status {response.status_code}"
    )

    if isinstance(detail, list):
        detail = "; ".join(
            f"{error['loc'][-1]}: {error['msg']}"
            for error in detail
        )

    return detail

def fetch_product(product_id: int) -> dict:
    response = send(
        "GET",
        f"{INVENTORY_URL}/products/{product_id}"
    )

    if response.status_code != 200:
        raise ToolError(reason(response))

    return response.json()
# Create our MCP server
mcp = MCPServer(
    "shop",
    instructions="A small shop of coffee equipment: browse the catalogue, place orders."
)


# Human confirmation model
# Human confirmation model
class Confirmation(BaseModel):
    confirm: bool
def ask_the_user(
    product_id: int,
    quantity: int
) -> Elicit[Confirmation]:
    """Ask the human to approve an order before placing it."""
    product = fetch_product(product_id)
    total = round(product["price_eur"] * quantity, 2)

    return Elicit(
        f"Order {quantity} x {product['name']} for {total} EUR?",
        Confirmation
    )

# Tool 1: List all products
# Tool 1: List products
@mcp.tool(annotations=READS)
def list_products(
    in_stock: bool | None = None,
    limit: int = 10
) -> list[dict]:
    """List products. Optionally show only in-stock products."""
    params = {"limit": limit}

    if in_stock is not None:
        params["in_stock"] = in_stock

    response = send(
        "GET",
        f"{INVENTORY_URL}/products",
        params=params
    )

    if response.status_code != 200:
        raise ToolError(reason(response))

    return response.json()

# Tool 2: Get one product
# Tool 2: Get one product
@mcp.tool(annotations=READS)
def get_product(product_id: int) -> dict:
    """Get details of one product by its ID."""
    return fetch_product(product_id)

@mcp.tool(annotations=WRITES)
def place_order(
    product_id: int,
    quantity: int,
    answer: Annotated[Confirmation, Resolve(ask_the_user)],
) -> dict:
    """Place an order only after the human confirms it."""

    if not answer.confirm:
        raise ToolError(
            "The user did not confirm. Nothing was ordered."
        )

    response = send(
        "POST",
        f"{ORDERS_URL}/orders",
        json={
            "product_id": product_id,
            "quantity": quantity
        }
    )

    if response.status_code != 201:
        raise ToolError(reason(response))

    return response.json()
# Start the server
if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host=os.environ.get("MCP_HOST", "127.0.0.1"),
        port=8002
    )