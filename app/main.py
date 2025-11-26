import time
from contextlib import asynccontextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

# === OpenTelemetry ===
from opentelemetry import trace

# from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.asgi import OpenTelemetryMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.logging import LoggingInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# === Prometheus Instrumentator ===
from prometheus_fastapi_instrumentator import Instrumentator
from tortoise import Tortoise

# === App routers ===
from app.api.activity.activityRouter import router as logs_activity
from app.api.router import router_user_auth
from app.api.Router.areaRouters import router_area
from app.api.Router.assignPicRouters import router_assign
from app.api.Router.attachmentRouters import router_attachment
from app.api.Router.commentRouters import router_comment
from app.api.Router.dashboardRouters import router_dashboard
from app.api.Router.gpItemRouters import router_gp
from app.api.Router.itemRouters import router_items
from app.api.Router.labelRouters import router_labels
from app.api.Router.lemburRouters import router_lembur
from app.api.Router.memoRouters import router_memo
from app.api.Router.preorderRouters import router_preorder
from app.api.Router.priorityRouters import router_priority

# from app.api.Router.ratingRouters import router_rating
from app.api.Router.rolesRouters import router_roles
from app.api.Router.satuanRouters import router_satuan
from app.api.Router.statusRouters import router_status
from app.api.Router.suratjalanRouters import router_suratjalan
from app.api.Router.ticketAdminRouters import router_admin
from app.api.Router.ticketFormRouters import router_ticket
from app.api.Router.ticketPicRouters import router_pic
from app.api.Router.ticketUserRouters import router_ticket_user
from app.api.Router.userAreaRouters import router_user_area
from app.api.Router.userSearchRouters import router_search_user
from app.api.Router.wilayahRouters import router_wilayah
from app.api.Router.wishesRouters import router_wishes
from app.api.sanitize.sanitzeRouter import router as sanitize_upload
from app.api.ws_routers import router as ws_router

# === App core modules ===
from app.core.config import init_db
from app.core.limiting import rate_limit_dependency
from app.core.logging import (  # console_logger,
    LoggingDBClient,
    logger,
    slow_request_logging_middleware,
)
from app.core.redis import redis_client
from app.core.websocket import websocket_manager

# =======================
# OpenTelemetry Setup
# =======================
resource = Resource.create(
    {
        "service.name": "ticketing-service",
        "deployment.environment": "development",
    }
)

provider = TracerProvider(resource=resource)
# trace.set_tracer_provider(TracerProvider(resource=resource))
trace.set_tracer_provider(provider)
tracer_provider = trace.get_tracer_provider()

otlp_exporter = OTLPSpanExporter(endpoint="192.168.2.138:4317", insecure=True)
span_processor = BatchSpanProcessor(otlp_exporter)
provider.add_span_processor(span_processor)
LoggingInstrumentor().instrument()
RedisInstrumentor().instrument()
HTTPXClientInstrumentor().instrument()


# =======================
# Lifespan (Startup/Shutdown)
# =======================
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_db()
        logger.info("Database initialized.")

        try:
            conn = Tortoise.get_connection("default")
            conn.__class__ = LoggingDBClient
            logger.info("SQL logging enabled with slow query detection.")
        except KeyError:
            logger.warning("No default DB connection found.")

        error_routes = []
        for route in app.routes:
            if isinstance(route, APIRoute):
                try:
                    _ = route.dependant
                except Exception as e:
                    error_routes.append((route.path, str(e)))

        if error_routes:
            logger.error("Router errors detected during startup:")
            for path, err in error_routes:
                logger.error("Route: %s -> Error: %s", path, err)
        else:
            logger.info("All routes are valid without error.")

        yield

    except Exception as e:
        logger.error("Error during application startup: %s", str(e))
        raise

    finally:
        await Tortoise.close_connections()
        logger.info("Connections closed.")


# =======================
# FastAPI App Initialization
# =======================
app = FastAPI(lifespan=lifespan, redoc_url=None)
Instrumentator().instrument(app).expose(app)

# =======================
# Middleware
# =======================


@app.middleware("http")
async def debug_none_response(request: Request, call_next):
    response = await call_next(request)
    if response is None:
        logger.error("Endpoint %s returned None!", request.url.path)
    return response


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path in ("/metrics", "/health"):
        return await call_next(request)

    try:
        await rate_limit_dependency(request)
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"detail": e.detail})

    return await call_next(request)


@app.middleware("http")
async def block_connect_method(request: Request, call_next):
    if request.method == "CONNECT":
        return JSONResponse(status_code=405, content="Method Not Allowed")
    return await call_next(request)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    tracer = trace.get_tracer(__name__)
    start_time = time.time()

    with tracer.start_as_current_span("http_request") as span:
        response = await call_next(request)
        process_time = (time.time() - start_time) * 1000

        span.set_attribute("http.method", request.method)
        span.set_attribute("http.url", str(request.url))
        span.set_attribute("http.status_code", response.status_code)
        span.set_attribute("http.process_time_ms", process_time)

        ignore_paths = ("/docs", "/openapi.json", "/redoc")
        if not any(request.url.path.startswith(path) for path in ignore_paths):
            msg = (
                f"{request.url.path}"
                # f"{request.method} {request.url.path} "
                f"-> {response.status_code} "
                # f"in {process_time:.2f}ms"
            )
            logger.info(msg)

        return response


app.middleware("http")(slow_request_logging_middleware)

# =======================
# Health & Test Endpoints
# =======================


@app.get("/trace-test")
async def trace_test():
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span("manual-test-span") as span:
        time.sleep(0.05)
        span.set_attribute("example", "yes")
    return {"message": "Trace sent!"}


@app.get("/health", tags=["Health"])
async def health_check():
    health_status = {
        "status": "ok",
        "version": "1.0.0",
        "timestamp": datetime.now(ZoneInfo("Asia/Jakarta")).isoformat(),
        "services": {},
    }

    # Cek Redis
    try:
        await redis_client.ping()
        health_status["services"]["redis"] = "connected"
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        health_status["services"]["redis"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    # Cek Database
    # try:
    #     conn = Tortoise.get_connection("default")
    #     if conn and not conn.is_closed():
    #         health_status["services"]["database"] = "connected"
    #     else:
    #         raise DBConnectionError("Database not connected")
    # except Exception as e:
    #     logger.error(f"Database health check failed: {e}")
    #     health_status["services"]["database"] = f"error: {str(e)}"
    #     health_status["status"] = "degraded"

    # Cek WebSocket
    try:
        active_connections = len(websocket_manager.active_connections)
        health_status["services"]["websocket"] = {
            "status": "connected",
            "active_connections": active_connections,
        }
    except Exception as e:
        logger.error(f"WebSocket health check failed: {e}")
        health_status["services"]["websocket"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    if health_status["status"] == "degraded":
        return JSONResponse(content=health_status, status_code=503)

    return health_status


# =======================
# Global Exception Handler
# =======================


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled Exception at %s %s: %s", request.method, request.url.path, exc
    )
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})


# =======================
# Instrument FastAPI
# =======================
app.add_middleware(OpenTelemetryMiddleware)
FastAPIInstrumentor.instrument_app(app)

# =======================
# Include Routers
# =======================
ticket_routers = [
    router_user_auth,
    # router_rating,
    router_dashboard,
    router_lembur,
    router_preorder,
    router_memo,
    router_suratjalan,
    router_search_user,
    router_attachment,
    router_comment,
    router_ticket_user,
    router_pic,
    router_admin,
    router_assign,
    router_ticket,
    router_priority,
    router_roles,
    router_status,
    router_labels,
    router_area,
    router_user_area,
    router_wilayah,
    router_items,
    router_gp,
    router_satuan,
    logs_activity,
    router_wishes
]

for r in ticket_routers:
    app.include_router(r, prefix="/ticket")

app.include_router(sanitize_upload, prefix="/sanitize")
app.include_router(ws_router)
