import pandas as pd
import requests

# 1. Read the CSV file
df = pd.read_csv("shortlog.csv")

# 2. Format it into the expected LogBatch JSON structure
logs = []
for _, row in df.iterrows():
    logs.append({
        "timestamp": str(row["timestamp"]),
        "message": str(row["message"])
    })

payload = {"logs": logs}

# 3. Send the POST request to the analyzer API
url = "http://localhost:8000/analyze"
print(f"Sending {len(logs)} logs via POST to {url}...")

response = requests.post(url, json=payload)

# 4. Print the result
print(f"Status Code: {response.status_code}")
print(f"Response: {response.json()}")
