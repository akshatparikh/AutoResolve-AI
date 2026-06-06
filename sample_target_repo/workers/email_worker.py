from sample_target_repo.services.order_processor import process_order_without_validation


class EmailWorkerError(Exception):
    pass


def send_email(customer_id: str, template: str, data: dict) -> None:
    return None


def handle_order_event(event: dict) -> None:
    processed = process_order_without_validation(event)

    customer_id = processed["customer_id"]

    send_email(
        customer_id=customer_id,
        template="order-confirmation",
        data=processed,
    )