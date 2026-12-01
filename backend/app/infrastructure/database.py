"""Engine e sessão do banco (SQLModel/SQLite em dev, PostgreSQL/Neon em produção)."""
import random
import time

from sqlalchemy import event, exc, inspect, text
from sqlalchemy.orm import Session as _OrmSession
from sqlmodel import Session, SQLModel, create_engine

from app.domain import models  # noqa: F401 — importa p/ registrar as tabelas no metadata
from app.domain.models import (
    CalendarDay, Employee, EmployeeLeave, EmployeeShift, EngineState, WorkRuleRow,
)
from app.infrastructure.config import (
    DATABASE_URL, DB_CONNECT_TIMEOUT, DB_MAX_OVERFLOW, DB_PING_IDLE_SECONDS, DB_POOL_SIZE,
)

_IS_SQLITE = DATABASE_URL.startswith("sqlite")

if _IS_SQLITE:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False}, echo=False)
else:
    # Neon/Postgres em outra região: cada ida e volta custa ~0,4 s, então o pool NÃO usa
    # pool_pre_ping (um SELECT 1 em todo checkout). Em vez disso, só testa a conexão que
    # ficou ociosa (ver _ping_if_idle abaixo), que é o caso em que o Neon pode tê-la derrubado.
    engine = create_engine(
        DATABASE_URL, echo=False,
        pool_size=DB_POOL_SIZE, max_overflow=DB_MAX_OVERFLOW,
        pool_use_lifo=True, pool_recycle=1800, pool_timeout=15,
        connect_args={
            "connect_timeout": DB_CONNECT_TIMEOUT,
            "keepalives": 1, "keepalives_idle": 30,
            "keepalives_interval": 10, "keepalives_count": 3,
        },
    )


def _ping_if_idle(dbapi_conn, record, idle_seconds: int) -> None:
    """Pessimistic disconnect só para conexão ociosa há mais de `idle_seconds`; a recém-usada
    não gasta ida e volta nenhuma. Se o teste falhar, o pool descarta e reconecta."""
    since = record.info.get("idle_since")
    if since is None or time.monotonic() - since < idle_seconds:
        return
    cur = dbapi_conn.cursor()
    try:
        cur.execute("SELECT 1")
    except Exception as err:
        raise exc.DisconnectionError() from err
    finally:
        try:
            cur.close()
        except Exception:
            pass


def _install_idle_ping(eng, idle_seconds: int) -> None:
    @event.listens_for(eng, "checkin")
    def _stamp(dbapi_conn, record):
        record.info["idle_since"] = time.monotonic()

    @event.listens_for(eng, "checkout")
    def _on_checkout(dbapi_conn, record, proxy):
        _ping_if_idle(dbapi_conn, record, idle_seconds)


if not _IS_SQLITE:
    _install_idle_ping(engine, DB_PING_IDLE_SECONDS)


# Migrações leves de colunas adicionadas depois (SQLite não faz via create_all).
# Cada entrada: (tabela, coluna, DDL da coluna).
_COLUMN_MIGRATIONS = [
    ("employees", "photo", "VARCHAR"),
    ("employees", "role", "VARCHAR"),
    ("employees", "hire_date", "VARCHAR"),
    ("employees", "department", "VARCHAR"),
    ("employees", "registration", "VARCHAR"),
    ("employees", "email", "VARCHAR"),
    ("employees", "phone", "VARCHAR"),
    ("employees", "contract_type", "VARCHAR"),
    ("employees", "cpf", "VARCHAR(11)"),
    ("employees", "is_admin", "BOOLEAN DEFAULT FALSE NOT NULL"),
    ("employees", "active", "BOOLEAN DEFAULT TRUE NOT NULL"),
    ("employees", "termination_date", "VARCHAR"),
    # Banco vindo da versão anterior (Neon): colunas do modelo banco de horas
    ("daily_records", "day_type", "VARCHAR"),
    ("daily_records", "abono_code", "VARCHAR"),
    ("daily_records", "effective_minutes", "INTEGER"),
    ("daily_records", "normal_minutes", "INTEGER"),
    ("daily_records", "shortfall_minutes", "INTEGER"),
    ("daily_records", "extra50_minutes", "INTEGER"),
    ("daily_records", "extra100_minutes", "INTEGER"),
    ("daily_records", "night_minutes", "INTEGER"),
    ("daily_records", "night_bonus_minutes", "INTEGER"),
    ("daily_records", "over_limit", "BOOLEAN DEFAULT FALSE NOT NULL"),
    ("daily_records", "status", "VARCHAR DEFAULT 'aprovado' NOT NULL"),
    ("daily_records", "is_retroactive", "BOOLEAN DEFAULT FALSE NOT NULL"),
    ("daily_records", "removal_requested", "BOOLEAN DEFAULT FALSE NOT NULL"),
    ("daily_records", "reviewed_by", "VARCHAR"),
    ("daily_records", "reviewed_at", "VARCHAR"),
    ("daily_records", "review_note", "VARCHAR(300)"),
    ("settings", "h1_minutes", "INTEGER DEFAULT 480 NOT NULL"),
    ("settings", "h2_minutes", "INTEGER DEFAULT 240 NOT NULL"),
    ("settings", "company_cnpj", "VARCHAR(14)"),
    ("settings", "company_name", "VARCHAR(150)"),
    ("settings", "company_address", "VARCHAR(200)"),
    ("settings", "rep_number", "VARCHAR(21)"),
]


# Colunas que ficaram NOT NULL de versões antigas do schema mas hoje o modelo
# permite NULL (ex.: entry_time — dias fechados só com abono, sem horário batido).
_NULLABLE_FIXUPS = [
    ("daily_records", "entry_time"),
]

# Chave da trava de migração no Postgres (pg_advisory_xact_lock). Valor arbitrário e fixo.
_MIGRATION_LOCK_KEY = 0x46504E54
_MIGRATION_LOCK_TIMEOUT = "60s"
_MIGRATION_ATTEMPTS = 3


def _dialect(bind) -> str:
    return bind.dialect.name


def _pending(conn) -> dict:
    """Leitura pura (sem DDL): o que falta para o banco ficar igual ao modelo."""
    insp = inspect(conn)
    existing = set(insp.get_table_names())
    missing_tables = sorted(set(SQLModel.metadata.tables) - existing)

    wanted = sorted({t for t, _, _ in _COLUMN_MIGRATIONS} | {t for t, _ in _NULLABLE_FIXUPS})
    wanted = [t for t in wanted if t in existing]
    cols: dict[str, list[dict]] = {}
    if wanted:
        try:
            multi = insp.get_multi_columns(filter_names=wanted)
            cols = {table: infos for (_schema, table), infos in multi.items()}
        except (AttributeError, NotImplementedError):
            cols = {t: insp.get_columns(t) for t in wanted}

    missing_cols = []
    for table, column, ddl in _COLUMN_MIGRATIONS:
        if table in cols and column not in {c["name"] for c in cols[table]}:
            missing_cols.append((table, column, ddl))

    relax = []
    if _dialect(conn) != "sqlite":
        for table, column in _NULLABLE_FIXUPS:
            info = next((c for c in cols.get(table, []) if c["name"] == column), None)
            if info is not None and not info["nullable"]:
                relax.append((table, column))
    return {"tables": missing_tables, "columns": missing_cols, "relax": relax}


def _has_pending(p: dict) -> bool:
    return bool(p["tables"] or p["columns"] or p["relax"])


def _state_insert(conn):
    """INSERT ... ON CONFLICT específico do dialeto (Postgres e SQLite suportam)."""
    if _dialect(conn) == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    return insert(EngineState.__table__)


def _apply(conn, p: dict) -> None:
    SQLModel.metadata.create_all(conn)          # checkfirst: só cria o que falta
    pg = _dialect(conn) == "postgresql"
    added, relaxed = [], []
    for table, column, ddl in p["columns"]:
        guard = "IF NOT EXISTS " if pg else ""
        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {guard}{column} {ddl}"))
        added.append(f"{table}.{column}")
    for table, column in p["relax"]:
        conn.execute(text(f"ALTER TABLE {table} ALTER COLUMN {column} DROP NOT NULL"))
        relaxed.append(f"{table}.{column}")
    # linha única do contador de versão (idempotente)
    conn.execute(_state_insert(conn).values(id=1, version=0).on_conflict_do_nothing(index_elements=["id"]))
    if p["tables"]:
        print(f"[startup] Migração: tabelas criadas — {', '.join(p['tables'])}")
    if added:
        print(f"[startup] Migração de coluna: adicionadas {len(added)} — {', '.join(added)}")
    if relaxed:
        print(f"[startup] Migração de coluna: relaxado NOT NULL — {', '.join(relaxed)}")


def create_db_and_tables() -> None:
    """Cria/atualiza o schema. Com vários workers subindo juntos, só um migra por vez:
    caminho normal (nada a fazer) = leitura pura, sem lock e sem DDL; se há o que migrar,
    pg_advisory_xact_lock serializa os workers e quem entra depois reconfere dentro do lock."""
    for attempt in range(1, _MIGRATION_ATTEMPTS + 1):
        try:
            # leitura pura primeiro (também dentro do retry: um erro transitório de conexão no
            # boot não deve derrubar o worker)
            with engine.connect() as conn:
                if not _has_pending(_pending(conn)):
                    return
            with engine.begin() as conn:
                if _dialect(conn) == "postgresql":
                    conn.execute(text(f"SET LOCAL lock_timeout = '{_MIGRATION_LOCK_TIMEOUT}'"))
                    conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": _MIGRATION_LOCK_KEY})
                p = _pending(conn)        # reconfere: outro worker pode ter migrado enquanto esperávamos
                if _has_pending(p):
                    _apply(conn, p)
            return
        except (exc.OperationalError, exc.IntegrityError, exc.ProgrammingError, exc.InternalError) as err:
            if attempt == _MIGRATION_ATTEMPTS:
                raise
            print(f"[startup] migração falhou (tentativa {attempt}/{_MIGRATION_ATTEMPTS}): "
                  f"{type(err).__name__} — tentando de novo")
            time.sleep(0.5 * attempt + random.random())


# ── Versão do estado do motor ───────────────────────────────────────────────────────────
# Tudo que alimenta as variáveis globais de accounting (calendário, folgas, escalas, regras
# de jornada, tipo de contrato) faz bump em engine_state.version na MESMA transação da escrita.
_TRACKED = (CalendarDay, EmployeeLeave, EmployeeShift, WorkRuleRow)


def _touches_engine_state(session) -> bool:
    changed = list(session.new) + list(session.dirty) + list(session.deleted)
    for obj in changed:
        if isinstance(obj, _TRACKED):
            return True
        if isinstance(obj, Employee):
            if obj in session.new or obj in session.deleted:
                return True
            if inspect(obj).attrs.contract_type.history.has_changes():
                return True
    return False


@event.listens_for(_OrmSession, "before_flush")
def _bump_engine_version(session, flush_context, instances):
    if not _touches_engine_state(session):
        return
    conn = session.connection()
    stmt = _state_insert(conn).values(id=1, version=1).on_conflict_do_update(
        index_elements=["id"], set_={"version": EngineState.__table__.c.version + 1})
    conn.execute(stmt)


def get_session():
    # expire_on_commit=False: um request pode commitar mais de uma vez (ex.: gravar
    # o log de auditoria após a operação principal). Sem isso, o 2º commit expira os
    # objetos ORM já carregados e a serialização da resposta falha.
    with Session(engine, expire_on_commit=False) as session:
        yield session
