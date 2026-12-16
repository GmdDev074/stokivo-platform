from __future__ import annotations

import pandas as pd

from stokivo.config import Settings
from stokivo.services.supabase_client import get_supabase


COLUMNS = ["id", "sku", "name", "category", "stock", "reorder", "cost", "price"]


def list_products(settings: Settings, business_id: str, branch_id: str) -> pd.DataFrame:
    client = get_supabase(settings)
    if client is None:
        raise RuntimeError("Supabase is not configured.")

    product_rows = (
        client.table("products")
        .select("id,sku,name,category_id,cost_price,selling_price,reorder_level,is_active")
        .eq("business_id", business_id)
        .eq("is_active", True)
        .order("name")
        .execute()
        .data
        or []
    )
    if not product_rows:
        return pd.DataFrame(columns=COLUMNS)

    product_ids = [row["id"] for row in product_rows]
    category_ids = list({row["category_id"] for row in product_rows if row.get("category_id")})
    categories = []
    if category_ids:
        categories = (
            client.table("categories")
            .select("id,name")
            .eq("business_id", business_id)
            .in_("id", category_ids)
            .execute()
            .data
            or []
        )
    stock_rows = (
        client.table("inventory")
        .select("product_id,quantity")
        .eq("business_id", business_id)
        .eq("branch_id", branch_id)
        .in_("product_id", product_ids)
        .execute()
        .data
        or []
    )

    category_names = {row["id"]: row["name"] for row in categories}
    stock_by_product = {row["product_id"]: float(row["quantity"]) for row in stock_rows}
    rows = [
        {
            "id": product["id"],
            "sku": product["sku"],
            "name": product["name"],
            "category": category_names.get(product.get("category_id"), "Uncategorised"),
            "stock": stock_by_product.get(product["id"], 0.0),
            "reorder": float(product["reorder_level"]),
            "cost": float(product["cost_price"]),
            "price": float(product["selling_price"]),
        }
        for product in product_rows
    ]
    return pd.DataFrame(rows, columns=COLUMNS)


def list_categories(client, business_id: str) -> list[dict]:
    return (
        client.table("categories")
        .select("id,name")
        .eq("business_id", business_id)
        .order("name")
        .execute()
        .data
        or []
    )


def create_product(
    client, business_id: str, branch_id: str, *,
    sku: str, name: str, category_id: str | None,
    cost_price: float, selling_price: float,
    reorder_level: float, opening_stock: float,
) -> dict:
    response = client.table("products").insert({
        "business_id": business_id,
        "sku": sku.strip(),
        "name": name.strip(),
        "category_id": category_id or None,
        "cost_price": cost_price,
        "selling_price": selling_price,
        "reorder_level": reorder_level,
    }).execute()
    product = response.data[0]
    if opening_stock > 0:
        client.rpc("adjust_stock", {
            "p_business_id": business_id,
            "p_branch_id": branch_id,
            "p_product_id": product["id"],
            "p_quantity_delta": opening_stock,
            "p_movement_type": "opening",
            "p_note": "Opening stock",
        }).execute()
    return product


def adjust_stock(client, business_id: str, branch_id: str, product_id: str,
                 quantity_delta: float, note: str = "") -> float:
    response = client.rpc("adjust_stock", {
        "p_business_id": business_id,
        "p_branch_id": branch_id,
        "p_product_id": product_id,
        "p_quantity_delta": quantity_delta,
        "p_movement_type": "adjustment",
        "p_note": note,
    }).execute()
    return float(response.data)
