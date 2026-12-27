import json
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:8080"

eventos = [
    {"event_id": "evt-3403-01", "device_id": "sensor-3403", "temperatura_c": 36.5},
    {"event_id": "evt-3403-02", "device_id": "sensor-3403", "temperatura_c": 39.2},
    # Duplicado proposital (mesmo event_id)
    {"event_id": "evt-3403-01", "device_id": "sensor-3403", "temperatura_c": 36.5},
    # Inválido proposital (sem event_id e temperatura não numérica)
    {"device_id": "sensor-3403", "temperatura_c": "quente"},
]

print("=== INGESTAO SIMULADOR IOT (sensor-3403) ===")
for i, evt in enumerate(eventos, start=1):
    req = urllib.request.Request(
        f"{BASE_URL}/ingest",
        data=json.dumps(evt).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            print(f"[{i}] HTTP {resp.status} -> {resp.read().decode('utf-8').strip()}")
    except urllib.error.HTTPError as e:
        print(f"[{i}] HTTP {e.code} -> {e.read().decode('utf-8').strip()}")

print("\n=== RESUMO DA API (GET /resumo) ===")
with urllib.request.urlopen(f"{BASE_URL}/resumo") as resp:
    print(f"HTTP {resp.status}")
    print(json.dumps(json.loads(resp.read().decode("utf-8")), indent=2, ensure_ascii=False))

print("\n=== EVENTOS ISOLADOS NA DLQ (GET /dlq) ===")
with urllib.request.urlopen(f"{BASE_URL}/dlq") as resp:
    print(f"HTTP {resp.status}")
    print(json.dumps(json.loads(resp.read().decode("utf-8")), indent=2, ensure_ascii=False))
