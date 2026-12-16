"""Orders service: place an order through Inventory."""
import os

import httpx
from fastapi import FastAPI, HTTPException, status

from . import db
from .models import Order, OrderIn

INVENTORY_URL = os.environ.get(
    "INVENTORY_URL", "http://127.0.0.1:8000"
)

app = FastAPI(title="Orders service", version="0.1.0")
db.init()


@app.get("/orders", response_model=list[Order])
def list_orders():
    return db.list_orders()


@app.post(
    "/orders",
    response_model=Order,
    status_code=status.HTTP_201_CREATED,
)
def create_order(order: OrderIn):
    """Check stock, reserve it, then save the order."""
    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(
                f"{INVENTORY_URL}/products/{order.product_id}"
            )

            if response.status_code == 404:
                raise HTTPException(
                    status_code=409,
                    detail="Unknown product",
                )

            response.raise_for_status()
            product = response.json()

            total = product["price_eur"] * order.quantity

            reservation = client.post(
                f"{INVENTORY_URL}/products/"
                f"{order.product_id}/reservations",
                json={"quantity": order.quantity},
            )

            if reservation.status_code == 409:
                raise HTTPException(
                    status_code=409,
                    detail="Not enough stock",
                )

            reservation.raise_for_status()

    except HTTPException:
        raise
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Inventory service unavailable",
        )

    order_id = db.create_order(
        order.product_id,
        order.quantity,
        total,
    )

    return {
        "id": order_id,
        "product_id": order.product_id,
        "quantity": order.quantity,
        "total_eur": total,
    }