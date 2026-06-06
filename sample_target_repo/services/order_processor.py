class ApplicationError(Exception):
    pass


def validate_order_event(event: dict) -> None:
    required_fields = [
        "order_id",
        "customer_id",
        "items",
    ]

    for field in required_fields:
        if field not in event:
            raise ApplicationError(f"Missing required field '{field}'")


def process_order_without_validation(event: dict) -> dict:
    """
    This intentionally does direct dictionary access.

    If event does not contain customer_id, Python will naturally raise:

        KeyError: 'customer_id'

    This is not a hardcoded traceback. It is a real runtime error.
    """

    order_id = event["order_id"]
    customer_id = event["customer_id"]
    items = event["items"]

    total = 0

    for item in items:
        total += item["quantity"] * item["unit_price"]

    return {
        "order_id": order_id,
        "customer_id": customer_id,
        "total": total,
    }


def process_order_with_validation(event: dict) -> dict:
    """
    This is the safer version.

    The analyzer should recommend something similar when it sees KeyError.
    """

    validate_order_event(event)

    order_id = event["order_id"]
    customer_id = event["customer_id"]
    items = event["items"]

    total = 0

    for item in items:
        total += item["quantity"] * item["unit_price"]

    return {
        "order_id": order_id,
        "customer_id": customer_id,
        "total": total,
    }


def build_large_export(order_ids: list[str]) -> list[dict]:
    """
    This can create a real memory-like/resource issue for demonstration,
    but we avoid actually consuming huge memory.

    Instead, we raise MemoryError when input is too large.
    """

    if len(order_ids) > 10000:
        raise MemoryError("out of memory risk while building large order export in memory")

    rows = []

    for order_id in order_ids:
        rows.append({
            "order_id": order_id,
            "customer_id": "CUST-123",
            "items": []
        })

    return rows