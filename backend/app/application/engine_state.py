"""Estado do motor de cálculo consistente entre workers.

O motor (`domain/accounting.py`) guarda calendário, folgas, escalas, regras de jornada e
tipos de contrato em variáveis globais DO PROCESSO. Com vários workers uvicorn, uma escrita
só atualizava o worker que a atendeu; os demais seguiam com o estado velho (ex.: folga já
marcada que ainda aparecia como falta).

Solução: toda escrita nesses dados incrementa `engine_state.version` na mesma transação
(listener em `infrastructure/database.py`). Cada worker, no máximo a cada
ENGINE_REFRESH_SECONDS, confere essa versão (1 SELECT, fora do caminho da requisição) e
recarrega se mudou. A cada ENGINE_FULL_RELOAD_SECONDS recarrega mesmo sem mudança de versão
(cobre SQL manual, como o rollback da vigência da regra). O worker que escreve continua se
atualizando na hora pelos `sync_*` existentes.
"""
import threading
import time

from sqlmodel import Session, select

from app.application import calendar as cal
from app.application import work_rules
from app.domain import accounting
from app.domain.models import EngineState
from app.infrastructure import config

_lock = threading.Lock()          # single-flight da recarga
_loaded_version: int | None = None
_last_check = 0.0                 # monotonic da última checagem/disparo
_last_full = 0.0                  # monotonic da última carga completa
# Se o worker ficou sem checar por mais que isso, a próxima requisição checa de forma
# síncrona (não serve dado possivelmente velho de um worker ocioso).
_STALE_SYNC_SECONDS = 60.0


def current_version(session: Session) -> int:
    row = session.exec(select(EngineState.version).where(EngineState.id == 1)).first()
    return int(row) if row is not None else 0


def load_all(session: Session) -> int | None:
    """Lê TUDO primeiro e instala de uma vez no final (sem expor mistura de dados novos e
    velhos durante as leituras). Lê a versão ANTES dos dados: uma escrita concorrente só
    pode fazer a próxima checagem recarregar de novo (direção segura).

    Guarda de época: se ESTE worker instalou algo (sync_* após uma escrita local) enquanto a
    leitura rodava, os dados lidos podem estar mais velhos que o que está em memória; então
    descarta a instalação, não avança a versão carregada e agenda nova checagem imediata."""
    global _loaded_version, _last_check, _last_full
    epoch0 = accounting.epoch()
    version = current_version(session)
    calendar = cal.fetch_calendar(session)
    leaves = cal.fetch_leaves(session)
    shifts = cal.fetch_shifts(session)
    rules = work_rules.fetch_rules(session)
    contracts = work_rules.fetch_contracts(session)

    if accounting.epoch() != epoch0:
        _last_check = time.monotonic() - config.ENGINE_REFRESH_SECONDS   # próxima requisição checa de novo
        return None

    accounting.set_calendar(*calendar)
    accounting.set_leaves(*leaves)
    accounting.set_shifts(shifts)
    accounting.set_work_rules(rules)
    accounting.set_contracts(contracts)

    now = time.monotonic()
    _loaded_version = version
    _last_check = now
    _last_full = now
    return version


def refresh_if_changed(session: Session | None = None) -> bool:
    """Recarrega se a versão do banco mudou (ou se passou ENGINE_FULL_RELOAD_SECONDS).
    Single-flight: se outra thread já está recarregando, retorna sem fazer nada.
    Falha de leitura só mantém o estado antigo (não derruba a requisição)."""
    global _last_check
    if not _lock.acquire(blocking=False):
        return False
    try:
        own = session is None
        if own:
            from app.infrastructure.database import engine
            session = Session(engine)
        try:
            version = current_version(session)
            full_due = (time.monotonic() - _last_full) >= config.ENGINE_FULL_RELOAD_SECONDS > 0
            if version != _loaded_version or full_due:
                load_all(session)
                return True
            _last_check = time.monotonic()
            return False
        except Exception as err:   # noqa: BLE001 — manter o estado atual e tentar de novo depois
            print(f"[engine_state] falha ao recarregar o estado do motor: {type(err).__name__}: {err}")
            _last_check = time.monotonic()
            return False
        finally:
            if own:
                session.close()
    finally:
        _lock.release()


def ensure_fresh() -> None:
    """Dependência global do FastAPI (síncrona → roda no threadpool). Nunca faz a
    requisição esperar o recarregamento, exceto quando o worker ficou ocioso por muito tempo."""
    global _last_check
    interval = config.ENGINE_REFRESH_SECONDS
    if interval <= 0:
        return
    now = time.monotonic()
    since = now - _last_check
    if since < interval:
        return
    _last_check = now          # evita uma rajada de threads enquanto a checagem roda
    if since >= _STALE_SYNC_SECONDS:
        refresh_if_changed()
        return
    threading.Thread(target=refresh_if_changed, name="engine-refresh", daemon=True).start()
