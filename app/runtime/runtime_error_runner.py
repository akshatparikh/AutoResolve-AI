from __future__ import annotations

import os
import traceback
from datetime import datetime, timezone
from typing import Callable

from app.schemas import LogEntry

from sample_target_repo.services.order_processor import (
    process_order_without_validation,
    build_large_export,
)
from sample_target_repo.services.payment_client import (
    charge_card,
    refund_payment,
)
from sample_target_repo.services.inventory_client import reserve_inventory
from sample_target_repo.infrastructure.config_loader import load_config
from sample_target_repo.workers.email_worker import handle_order_event


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def make_log_from_exception(
    service: str,
    exc: BaseException,
    extra_message: str | None = None,
) -> LogEntry:
    """
    Converts a real Python exception into a LogEntry.

    traceback.format_exc() gives the actual file name, line number, function,
    exception type, and exception message.
    """

    tb = traceback.format_exc()

    message_parts = []

    if extra_message:
        message_parts.append(extra_message)

    message_parts.append(tb)

    return LogEntry(
        timestamp=utc_now(),
        service=service,
        level="ERROR",
        message="\n".join(message_parts),
    )


def run_and_capture(
    service: str,
    fn: Callable,
    extra_message: str | None = None,
) -> list[LogEntry]:
    """
    Runs actual code.

    If it succeeds, returns an INFO log.
    If it fails, returns an ERROR log containing the real traceback.
    """

    try:
        result = fn()

        return [
            LogEntry(
                timestamp=utc_now(),
                service=service,
                level="INFO",
                message=f"Operation completed successfully. Result: {result}",
            )
        ]

    except Exception as exc:
        return [
            make_log_from_exception(
                service=service,
                exc=exc,
                extra_message=extra_message,
            )
        ]


def run_data_schema_error() -> list[LogEntry]:
    """
    Creates a real KeyError by sending an order event without customer_id.
    """

    bad_event = {
        "order_id": "ORD-1001",
        "items": [
            {
                "sku": "SKU-123",
                "quantity": 2,
                "unit_price": 19.99,
            }
        ],
    }

    return run_and_capture(
        service="order-service",
        fn=lambda: process_order_without_validation(bad_event),
        extra_message="Failed to process order event.",
    )


def run_worker_error() -> list[LogEntry]:
    """
    Creates a real error through a deeper call chain:
    email_worker.handle_order_event -> process_order_without_validation
    """

    bad_event = {
        "order_id": "ORD-2002",
        "items": [
            {
                "sku": "SKU-999",
                "quantity": 1,
                "unit_price": 49.99,
            }
        ],
    }

    return run_and_capture(
        service="email-worker",
        fn=lambda: handle_order_event(bad_event),
        extra_message="Email worker failed while handling order event.",
    )


def run_timeout_error() -> list[LogEntry]:
    """
    Creates a real TimeoutError from payment client.
    """

    return run_and_capture(
        service="payment-service",
        fn=lambda: charge_card(
            order_id="ORD-3003",
            amount=29.99,
            card_token="tok_test_123",
            force_timeout=True,
        ),
        extra_message="Payment charge failed due to timeout.",
    )


def run_dependency_error() -> list[LogEntry]:
    """
    Creates a real dependency unavailable exception.
    """

    return run_and_capture(
        service="payment-service",
        fn=lambda: refund_payment(
            payment_id="PAY-4004",
            amount=12.50,
            force_503=True,
        ),
        extra_message="Payment refund failed because downstream dependency was unavailable.",
    )


def run_permission_error() -> list[LogEntry]:
    """
    Creates a real AccessDeniedException-like error.
    """

    return run_and_capture(
        service="inventory-service",
        fn=lambda: reserve_inventory(
            order_id="ORD-5005",
            sku="SKU-ACCESS",
            quantity=3,
            allow_write=False,
        ),
        extra_message="Inventory reservation failed due to permission issue.",
    )


def run_config_error() -> list[LogEntry]:
    """
    Creates a real config error by clearing expected env vars before loading config.
    """

    os.environ.pop("PAYMENT_API_KEY", None)
    os.environ.pop("INVENTORY_TABLE", None)
    os.environ.pop("ORDER_TOPIC", None)

    return run_and_capture(
        service="config-service",
        fn=load_config,
        extra_message="Application failed while loading configuration.",
    )


def run_resource_error() -> list[LogEntry]:
    """
    Creates a controlled MemoryError without actually exhausting the machine.
    """

    large_ids = [f"ORD-{i}" for i in range(20000)]

    return run_and_capture(
        service="order-service",
        fn=lambda: build_large_export(large_ids),
        extra_message="Large export failed due to memory/resource issue.",
    )


def run_mixed_errors() -> list[LogEntry]:
    """
    Runs multiple real failing code paths and returns all logs.
    """

    logs: list[LogEntry] = []

    logs.extend(run_data_schema_error())
    logs.extend(run_timeout_error())
    logs.extend(run_permission_error())
    logs.extend(run_config_error())
    logs.extend(run_dependency_error())
    logs.extend(run_resource_error())

    return logs


RUNTIME_CASES = {
    "data_schema": run_data_schema_error,
    "worker": run_worker_error,
    "timeout": run_timeout_error,
    "dependency": run_dependency_error,
    "permission": run_permission_error,
    "config": run_config_error,
    "resource": run_resource_error,
    "mixed": run_mixed_errors,
}


def list_runtime_cases() -> list[str]:
    return list(RUNTIME_CASES.keys())


def run_runtime_case(case_name: str) -> list[LogEntry]:
    if case_name not in RUNTIME_CASES:
        raise ValueError(
            f"Unknown runtime case '{case_name}'. Available cases: {list_runtime_cases()}"
        )

    return RUNTIME_CASES[case_name]()