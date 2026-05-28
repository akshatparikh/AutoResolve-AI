from main import app
from fastapi.testclient import TestClient

client = TestClient(app)

print("Testing GET /analyze (reads from CSV fallback)...")
response = client.get("/analyze")
print(response.status_code)
print(response.json())

print("\nTesting POST /analyze (Live streaming simulation)...")
payload = {
    "logs": [
        {"timestamp": "2026-05-13T18:08:37.531Z", "message": "2026-05-13T18:08:37.531Z\t471cd934-89b7-4ae3-bb2a-c34e47803eba\tfail\tSystem.AggregateException: One or more errors occurred."},
        {"timestamp": "2026-05-13T18:09:00.000Z", "message": "[TASK_MANAGER    ]I: Everything is fine."},
        {"timestamp": "2026-05-13T18:09:01.000Z", "message": "[TASK_MANAGER    ]E: Task MSK3XKEJ6O5BRLYYYCXDIH4VQP6DJNDBFWMYZIY encountered a fatal error"}
    ]
}

response = client.post("/analyze", json=payload)
print(response.status_code)
print(response.json())
