class InventoryError(Exception):
    pass


class AccessDeniedException(Exception):
    pass


def dynamodb_put_item(table_name: str, item: dict, allow_write: bool = True) -> dict:
    """
    Fake DynamoDB write.

    In real production code this would be boto3.
    """

    if not allow_write:
        raise AccessDeniedException(
            f"User is not authorized to perform dynamodb:PutItem on resource {table_name}"
        )

    return {
        "table": table_name,
        "item": item,
        "status": "ok",
    }


def reserve_inventory(order_id: str, sku: str, quantity: int, allow_write: bool = True) -> dict:
    table_name = "INVENTORY_TABLE"

    item = {
        "order_id": order_id,
        "sku": sku,
        "quantity": quantity,
    }

    result = dynamodb_put_item(
        table_name=table_name,
        item=item,
        allow_write=allow_write,
    )

    return result