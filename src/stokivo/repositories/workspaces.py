from __future__ import annotations

from typing import Any


def list_user_workspaces(client: Any, user_id: str) -> list[dict]:
    memberships = (
        client.table("business_members")
        .select("business_id,role")
        .eq("user_id", user_id)
        .eq("is_active", True)
        .order("created_at")
        .execute()
        .data
        or []
    )
    if not memberships:
        return []

    business_ids = [row["business_id"] for row in memberships]
    businesses = (
        client.table("businesses")
        .select("id,name,currency_code,timezone")
        .in_("id", business_ids)
        .order("name")
        .execute()
        .data
        or []
    )
    branches = (
        client.table("branches")
        .select("id,business_id,name,address")
        .in_("business_id", business_ids)
        .eq("is_active", True)
        .order("name")
        .execute()
        .data
        or []
    )

    roles = {row["business_id"]: row["role"] for row in memberships}
    branches_by_business: dict[str, list[dict]] = {}
    for branch in branches:
        branches_by_business.setdefault(branch["business_id"], []).append(branch)

    result = []
    for business in businesses:
        business_id = business["id"]
        result.append(
            {
                **business,
                "role": roles.get(business_id, "cashier"),
                "branches": branches_by_business.get(business_id, []),
            }
        )
    return result


def create_workspace(
    client: Any,
    name: str,
    currency_code: str,
    timezone_name: str,
) -> str:
    response = client.rpc(
        "create_business",
        {
            "business_name": name.strip(),
            "business_currency": currency_code,
            "business_timezone": timezone_name,
        },
    ).execute()
    if not response.data:
        raise RuntimeError("The business workspace was not created.")
    return str(response.data)
