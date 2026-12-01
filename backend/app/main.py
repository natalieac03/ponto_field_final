"""Ponto de entrada FastAPI — camada de apresentação. Entrypoint: `app.main:app`."""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.application.errors import AppError
from app.infrastructure.config import CORS_ORIGINS, IS_PROD
from app.infrastructure.database import create_db_and_tables
from app.presentation.routers import (
    activity, auth, calendar as calendar_router, employees, records, reports,
    settings as settings_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    from app.domain import accounting
    from app.infrastructure.config import BOUNDARY_WEEK_FROM
    accounting.set_boundary_week_by_schedule(BOUNDARY_WEEK_FROM)
    print(f"[startup] virada de mes pela escala a partir de: {BOUNDARY_WEEK_FROM or 'desligada'}")
    # Instala no motor de cálculo calendário (H3/dispensas), folgas, escalas, regras de
    # jornada (42h desde 04/11/2026) e contratos — tudo numa leitura só (engine_state)
    from sqlmodel import Session
    from app.application import engine_state, work_rules
    from app.infrastructure.database import engine
    with Session(engine) as session:
        # a regra 42h é semeada ANTES da carga (a carga já a enxerga); idempotente entre workers
        if work_rules.seed_default_rule(session):
            print(f"[startup] regra de jornada 42h criada (vigência {work_rules.DEFAULT_RULE_FROM}).")
        engine_state.load_all(session)
        rules = accounting.get_work_rules()
        print("[startup] regras de jornada: " + (", ".join(
            f"{r.effective_from}={r.weekday_minutes}min" for r in rules) or "somente legado 44h"))
        # Recalcula registros migrados de versões antigas (effective NULL). Não-fatal: uma
        # falha aqui nunca deve impedir o worker de subir.
        try:
            from app.application.records import backfill_missing_calculations
            n = backfill_missing_calculations(session)
            if n:
                print(f"[startup] {n} registro(s) antigos recalculados para o modelo atual.")
        except Exception as err:   # noqa: BLE001
            session.rollback()
            print(f"[startup] backfill ignorado: {type(err).__name__}: {err}")
    yield


from app.application.engine_state import ensure_fresh  # noqa: E402

# ensure_fresh mantém o estado do motor em dia entre workers (ver application/engine_state.py)
app = FastAPI(title="Ponto_Field", version="3.0.0", lifespan=lifespan,
              dependencies=[Depends(ensure_fresh)])

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Cabeçalhos de segurança em toda resposta (defesa em profundidade)."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    # cross-origin: front e back podem estar em domínios diferentes (ex.: Railway);
    # o acesso continua protegido pelo CORS allowlist.
    response.headers["Cross-Origin-Resource-Policy"] = "cross-origin"
    if IS_PROD:
        response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
    return response


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError):
    """Mapeia erros de aplicação para HTTP (mantém contrato: {'detail': ...})."""
    return JSONResponse(status_code=exc.status, content={"detail": exc.message})


app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(records.router)
app.include_router(reports.router)
app.include_router(settings_router.router)
app.include_router(calendar_router.router)
app.include_router(activity.router)


@app.get("/")
def root():
    return {"status": "ok", "app": "Ponto_Field"}
