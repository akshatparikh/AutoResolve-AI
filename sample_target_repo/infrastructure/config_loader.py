import os


class ConfigurationError(Exception):
    pass


def require_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise ConfigurationError(f"missing environment variable {name}")

    return value


def load_config() -> dict:
    payment_api_key = require_env("PAYMENT_API_KEY")
    inventory_table = require_env("INVENTORY_TABLE")
    order_topic = require_env("ORDER_TOPIC")

    return {
        "payment_api_key": payment_api_key,
        "inventory_table": inventory_table,
        "order_topic": order_topic,
    }