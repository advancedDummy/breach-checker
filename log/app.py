from datetime import datetime, timezone

from flask import Flask, jsonify, request, Response
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# Licznik prób sprawdzenia hasła, z podziałem na wynik wyszukiwania
log_attempts = Counter(
    "log_attempts",
    "Liczba prób sprawdzenia hasła",
    ["found"]
)


@app.post("/log")
def log_attempt():
    data = request.get_json(silent=True) or {}

    # Tylko metadane próby - usługa log nie dostaje pełnego skrótu, hasła ani dostępu do bazy
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hash_prefix": str(data.get("hash_prefix", ""))[:5],
        "found": bool(data.get("found")),
    }

    # Zwiększenie odpowiedniego licznika
    found_label = "true" if entry["found"] else "false"
    log_attempts.labels(found=found_label).inc()

    print(f"log: {entry}", flush=True)
    return jsonify({"status": "logged"}), 201


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/metrics")
def metrics():
    return Response(
        generate_latest(),
        headers={"Content-Type": CONTENT_TYPE_LATEST}
    )
