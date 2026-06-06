from __future__ import annotations

from app.schemas import LogEntry


SCENARIOS = [
    "data_schema",
    "timeout",
    "permission",
    "config",
    "resource",
    "dependency",
    "mixed",
]


def list_scenarios() -> list[str]:
    return SCENARIOS


def generate_data_schema_logs() -> list[LogEntry]:
    message = """Traceback (most recent call last):
  File "sample_target_repo/services/order_processor.py", line 25, in process_order
    customer_id = event["customer_id"]
KeyError: 'customer_id'

During handling of the above exception, another exception occurred:

  File "sample_target_repo/workers/email_worker.py", line 22, in handle_order_event
    process_order(event)
ApplicationError: Missing required field 'customer_id' while processing order event
"""
    return [
        LogEntry(
            timestamp="2026-06-06T10:00:01Z",
            service="order-service",
            level="ERROR",
            message=message,
        ),
        LogEntry(
            timestamp="2026-06-06T10:00:02Z",
            service="order-service",
            level="ERROR",
            message="Failed to process order event. missing required field 'customer_id'. order_id=ORD-1001",
        ),
    ]


def generate_timeout_logs() -> list[LogEntry]:
    message = """Traceback (most recent call last):
  File "sample_target_repo/services/payment_client.py", line 24, in charge_card
    response = http_post(url, payload, timeout=2)
TimeoutError: request to https://payments.example.internal/charge timed out after 2 seconds
"""
    return [
        LogEntry(
            timestamp="2026-06-06T10:01:01Z",
            service="payment-service",
            level="ERROR",
            message=message,
        ),
        LogEntry(
            timestamp="2026-06-06T10:01:03Z",
            service="payment-service",
            level="WARNING",
            message="Retry attempt 2 failed due to timeout calling https://payments.example.internal/charge",
        ),
    ]


def generate_permission_logs() -> list[LogEntry]:
    message = """Traceback (most recent call last):
  File "sample_target_repo/services/inventory_client.py", line 21, in reserve_inventory
    result = dynamodb_put_item(table_name, item)
AccessDeniedException: User is not authorized to perform dynamodb:PutItem on resource INVENTORY_TABLE
"""
    return [
        LogEntry(
            timestamp="2026-06-06T10:02:01Z",
            service="inventory-service",
            level="ERROR",
            message=message,
        )
    ]


def generate_config_logs() -> list[LogEntry]:
    message = """Traceback (most recent call last):
  File "sample_target_repo/infrastructure/config_loader.py", line 19, in load_config
    api_key = require_env("PAYMENT_API_KEY")
ConfigurationError: missing environment variable PAYMENT_API_KEY
"""
    return [
        LogEntry(
            timestamp="2026-06-06T10:03:01Z",
            service="payment-service",
            level="ERROR",
            message=message,
        )
    ]


def generate_resource_logs() -> list[LogEntry]:
    message = """Traceback (most recent call last):
  File "sample_target_repo/services/order_processor.py", line 39, in build_large_export
    rows.append(load_order(order_id))
MemoryError: out of memory while building order export
"""
    return [
        LogEntry(
            timestamp="2026-06-06T10:04:01Z",
            service="order-service",
            level="CRITICAL",
            message=message,
        ),
        LogEntry(
            timestamp="2026-06-06T10:04:05Z",
            service="order-service",
            level="ERROR",
            message="Worker terminated due to out of memory. RSS exceeded container limit.",
        ),
    ]


def generate_dependency_logs() -> list[LogEntry]:
    message = """Traceback (most recent call last):
  File "sample_target_repo/services/payment_client.py", line 32, in refund_payment
    response = http_post(url, payload, timeout=3)
ConnectionError: HTTP 503 Service Unavailable from https://payments.example.internal/refund
"""
    return [
        LogEntry(
            timestamp="2026-06-06T10:05:01Z",
            service="payment-service",
            level="ERROR",
            message=message,
        ),
        LogEntry(
            timestamp="2026-06-06T10:05:02Z",
            service="payment-service",
            level="ERROR",
            message="Downstream dependency returned HTTP 503 status code from payments.example.internal",
        ),
    ]


def generate_mixed_logs() -> list[LogEntry]:
    return (
        generate_data_schema_logs()
        + generate_timeout_logs()
        + generate_permission_logs()
        + generate_config_logs()
        + generate_resource_logs()
        + generate_dependency_logs()
    )


def generate_scenario_logs(scenario_name: str) -> list[LogEntry]:
    mapping = {
        "data_schema": generate_data_schema_logs,
        "timeout": generate_timeout_logs,
        "permission": generate_permission_logs,
        "config": generate_config_logs,
        "resource": generate_resource_logs,
        "dependency": generate_dependency_logs,
        "mixed": generate_mixed_logs,
    }

    if scenario_name not in mapping:
        raise ValueError(f"Unknown scenario '{scenario_name}'. Available: {list(mapping.keys())}")

    return mapping[scenario_name]()