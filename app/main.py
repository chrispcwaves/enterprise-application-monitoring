"""Local-only demonstration API. No real user or company data."""
import asyncio
import json
import logging
import random
import time
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from .metrics import Metrics

ROUTES = ("/api/catalog", "/api/orders", "/api/accounts")
logger = logging.getLogger("uvicorn.error")


def create_app():
    app = FastAPI(title="Enterprise monitoring lab")
    metrics = Metrics()
    app.state.metrics = metrics

    @app.middleware("http")
    async def instrument(request: Request, call_next):
        route = request.url.path
        if route not in ROUTES:
            return await call_next(request)
        started = time.perf_counter()
        request_id = str(uuid4())
        try:
            response = await call_next(request)
        except Exception:
            response = JSONResponse({"error": "unexpected server error"}, status_code=500)
        elapsed = time.perf_counter() - started
        metrics.observe(route, response.status_code, elapsed)
        response.headers["X-Request-ID"] = request_id
        logger.info(json.dumps({
            "event": "api_request", "request_id": request_id,
            "route": route, "status": response.status_code,
            "duration_ms": round(elapsed * 1000, 2),
        }))
        return response

    @app.get("/")
    def home():
        return {"name": "Enterprise monitoring lab", "documentation": "/docs",
                "health": "/health", "metrics": "/metrics", "synthetic": True}

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/metrics", response_class=PlainTextResponse)
    def prometheus_metrics():
        return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4")

    async def simulated_response(service, scenario):
        delay = random.uniform(0.015, 0.09)
        if scenario == "slow":
            delay += 1.0
        await asyncio.sleep(delay)
        if scenario == "error":
            return JSONResponse({"service": service, "error": "simulated upstream failure"},
                                status_code=503)
        return {"service": service, "status": "ok", "synthetic": True}

    for route in ROUTES:
        def endpoint_for(service):
            async def endpoint(scenario: Literal["normal", "slow", "error"] = "normal"):
                return await simulated_response(service, scenario)
            return endpoint
        app.add_api_route(route, endpoint_for(route.rsplit("/", 1)[-1]),
                          methods=["GET"], name=route.rsplit("/", 1)[-1])
    return app


app = create_app()
