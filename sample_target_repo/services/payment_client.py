import time


class PaymentError(Exception):
    pass


class DependencyUnavailableError(Exception):
    pass


def http_post(url: str, payload: dict, timeout: int, force_timeout: bool = False, force_503: bool = False) -> dict:
    """
    Fake HTTP client that can raise real runtime exceptions.

    In real production code, this would be requests/httpx/aiohttp/etc.
    """

    if force_timeout:
        time.sleep(0.1)
        raise TimeoutError(f"request to {url} timed out after {timeout} seconds")

    if force_503:
        raise DependencyUnavailableError(f"HTTP 503 Service Unavailable from {url}")

    return {
        "status": "ok",
        "url": url,
        "payload": payload,
        "timeout": timeout,
    }


def charge_card(order_id: str, amount: float, card_token: str, force_timeout: bool = False) -> dict:
    url = "https://payments.example.internal/charge"

    payload = {
        "order_id": order_id,
        "amount": amount,
        "card_token": card_token,
    }

    response = http_post(
        url=url,
        payload=payload,
        timeout=2,
        force_timeout=force_timeout,
    )

    return response


def refund_payment(payment_id: str, amount: float, force_503: bool = False) -> dict:
    url = "https://payments.example.internal/refund"

    payload = {
        "payment_id": payment_id,
        "amount": amount,
    }

    response = http_post(
        url=url,
        payload=payload,
        timeout=3,
        force_503=force_503,
    )

    return response