import os
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator

APP_VERSION = os.getenv("APP_VERSION", "dev")

app = FastAPI(title="devops-lab", version=APP_VERSION)

# Records http_requests_total (counter) and http_request_duration_seconds (histogram)
# for every endpoint, and serves them at /metrics for Prometheus to scrape.
Instrumentator(excluded_handlers=["/metrics"]).instrument(app).expose(app)

ITEMS = {1: {"id": 1, "name": "router"}, 2: {"id": 2, "name": "xfinity-gateway"}}


@app.get("/health")
def health():
    """Liveness/readiness probe target: is the process alive?"""
    return {"status": "ok"}


@app.get("/version")
def version():
    """Shows which version is running, useful after a rollout."""
    return {"version": APP_VERSION}


@app.get("/items")
def list_items():
    return list(ITEMS.values())


@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id not in ITEMS:
        raise HTTPException(status_code=404, detail="item not found")
    return ITEMS[item_id]


@app.get("/error")
def error():
    """Simulated failure, used to trigger the error-rate alert."""
    raise HTTPException(status_code=500, detail="simulated failure")
