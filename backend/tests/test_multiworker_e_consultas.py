"""Migração de schema com trava, estado do motor entre workers, ping do pool e consultas
em lote (pending-punches). Usa SQLite em memória; nada toca banco real."""
from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine, event, exc, text
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, select

from app.application import engine_state, work_rules
from app.application.reports import pending_punches
from app.domain import accounting
from app.domain.models import (
    CalendarDay, DailyRecord, Employee, EmployeeLeave, EmployeeShift, EngineState, Settings,
    WorkRuleRow,
)
from app.infrastructure import config
from app.infrastructure import database as db
from app.infrastructure.repositories import (
    SqlEmployeeRepository, SqlRecordRepository, SqlSettingsRepository,
)


def _new_engine():
    return create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)


class Counter:
    """Conta statements por prefixo (SELECT/INSERT/CREATE/ALTER...)."""
    def __init__(self, eng):
        self.stmts: list[str] = []
        event.listen(eng, "before_cursor_execute", self._on)

    def _on(self, conn, cursor, statement, params, context, executemany):
        self.stmts.append(statement.strip())

    def count(self, *prefixes: str) -> int:
        return sum(1 for s in self.stmts if s.upper().startswith(prefixes))

    def reset(self):
        self.stmts.clear()


@pytest.fixture
def eng(monkeypatch):
    e = _new_engine()
    monkeypatch.setattr(db, "engine", e)
    return e


@pytest.fixture
def fresh_state(monkeypatch):
    monkeypatch.setattr(engine_state, "_loaded_version", None)
    monkeypatch.setattr(engine_state, "_last_check", 0.0)
    monkeypatch.setattr(engine_state, "_last_full", 0.0)


# ── A1: migração de schema ──────────────────────────────────────────────────────────────
def test_banco_vazio_cria_tabelas_e_linha_de_versao(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        assert {"employees", "engine_state", "work_rules"} <= set(SQLModel.metadata.tables)
        row = s.get(EngineState, 1)
        assert row is not None and row.version == 0


def test_segunda_chamada_nao_emite_ddl_nem_escrita(eng):
    db.create_db_and_tables()
    c = Counter(eng)
    db.create_db_and_tables()
    assert c.count("CREATE", "ALTER", "INSERT", "UPDATE", "DELETE") == 0


def test_schema_antigo_ganha_colunas(eng):
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE employees (id INTEGER PRIMARY KEY, name VARCHAR(60), pin_hash VARCHAR)"))
        conn.execute(text("CREATE TABLE settings (id INTEGER PRIMARY KEY, std_minutes INTEGER)"))
        conn.execute(text("CREATE TABLE daily_records (id INTEGER PRIMARY KEY, employee_id INTEGER, date VARCHAR)"))
    db.create_db_and_tables()
    with eng.connect() as conn:
        emp_cols = {r[1] for r in conn.execute(text("PRAGMA table_info(employees)"))}
        set_cols = {r[1] for r in conn.execute(text("PRAGMA table_info(settings)"))}
        rec_cols = {r[1] for r in conn.execute(text("PRAGMA table_info(daily_records)"))}
    assert {"contract_type", "active", "is_admin", "cpf"} <= emp_cols
    assert {"h1_minutes", "h2_minutes", "company_cnpj"} <= set_cols
    assert {"status", "effective_minutes", "removal_requested"} <= rec_cols
    # e agora não há mais nada pendente
    with eng.connect() as conn:
        assert not db._has_pending(db._pending(conn))


def test_migracao_tenta_de_novo_em_erro_transitorio(eng, monkeypatch):
    calls = {"n": 0}
    real_apply = db._apply

    def flaky(conn, p):
        calls["n"] += 1
        if calls["n"] == 1:
            raise exc.IntegrityError("CREATE TABLE x", {}, Exception("duplicate key"))
        return real_apply(conn, p)

    monkeypatch.setattr(db, "_apply", flaky)
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    db.create_db_and_tables()
    assert calls["n"] == 2
    with eng.connect() as conn:
        assert not db._has_pending(db._pending(conn))


def test_erro_transitorio_na_leitura_inicial_tambem_tem_retry(eng, monkeypatch):
    real = db._pending
    calls = {"n": 0}

    def flaky(conn):
        calls["n"] += 1
        if calls["n"] == 1:
            raise exc.OperationalError("SELECT", {}, Exception("connection timed out"))
        return real(conn)

    monkeypatch.setattr(db, "_pending", flaky)
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    db.create_db_and_tables()
    with eng.connect() as conn:
        assert not db._has_pending(real(conn))


def test_migracao_desiste_apos_tentativas(eng, monkeypatch):
    def always(conn, p):
        raise exc.OperationalError("x", {}, Exception("boom"))
    monkeypatch.setattr(db, "_apply", always)
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    with pytest.raises(exc.OperationalError):
        db.create_db_and_tables()


# ── A4: versão do estado do motor ───────────────────────────────────────────────────────
def _version(eng) -> int:
    with Session(eng) as s:
        return engine_state.current_version(s)


def test_escrita_de_calendario_folga_escala_e_regra_incrementa_versao(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(CalendarDay(date="2026-12-25", label="Natal")); s.commit()
        s.add(EmployeeLeave(employee_id=1, start_date="2026-12-01", end_date="2026-12-01", kind="folga_comp")); s.commit()
        s.add(EmployeeShift(employee_id=1, date="2026-12-05")); s.commit()
        s.add(WorkRuleRow(effective_from="2026-11-04")); s.commit()
    assert _version(eng) == 4


def test_varias_linhas_na_mesma_transacao_contam_uma_vez(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(EmployeeShift(employee_id=1, date="2026-12-05"))
        s.add(EmployeeShift(employee_id=1, date="2026-12-12"))
        s.commit()
    assert _version(eng) == 1


def test_rollback_nao_incrementa(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(CalendarDay(date="2026-12-25", label="Natal"))
        s.flush()
        s.rollback()
    assert _version(eng) == 0


def test_delete_incrementa(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        lv = EmployeeLeave(employee_id=1, start_date="2026-12-01", end_date="2026-12-01")
        s.add(lv); s.commit()
        s.delete(lv); s.commit()
    assert _version(eng) == 2


def test_colaborador_novo_e_troca_de_contrato_incrementam_mas_nome_nao(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        e = Employee(name="Ana"); s.add(e); s.commit()
        assert _version(eng) == 1
        e.name = "Ana Maria"; s.add(e); s.commit()
        assert _version(eng) == 1                     # só nome: motor não depende disso
        e.pin_hash = "x"; s.add(e); s.commit()
        assert _version(eng) == 1                     # rehash de senha no login não conta
        e.contract_type = "PJ"; s.add(e); s.commit()
        assert _version(eng) == 2
        s.delete(e); s.commit()
        assert _version(eng) == 3


def test_load_all_instala_tudo_e_guarda_versao(eng, fresh_state):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(Employee(name="Ana", contract_type="PJ"))
        s.add(CalendarDay(date="2026-12-25", label="Natal"))
        s.add(EmployeeLeave(employee_id=1, start_date="2026-12-11", end_date="2026-12-11", kind="folga_comp"))
        s.add(EmployeeShift(employee_id=1, date="2026-12-05"))
        s.add(WorkRuleRow(effective_from="2026-11-04"))
        s.commit()
        v = engine_state.load_all(s)
    assert v == engine_state._loaded_version == 1
    assert accounting.is_comp_off(1, "2026-12-11")
    assert accounting.is_on_leave(1, "2026-12-11")
    assert accounting.has_shift(1, "2026-12-05")
    assert [r.effective_from for r in accounting.get_work_rules()] == ["2026-11-04"]
    assert accounting._CONTRACTS[1] == "PJ"


def test_outro_worker_enxerga_escrita_apos_refresh(eng, fresh_state):
    """Simula dois workers: o estado do 'B' só muda quando refresh_if_changed vê versão nova."""
    db.create_db_and_tables()
    with Session(eng) as s:
        engine_state.load_all(s)
    assert not accounting.is_on_leave(1, "2026-12-11")

    # 'worker A' grava a folga no banco (seu próprio sync_* só afetaria a memória dele)
    with Session(eng) as s:
        s.add(EmployeeLeave(employee_id=1, start_date="2026-12-11", end_date="2026-12-11", kind="folga_comp"))
        s.commit()
    assert not accounting.is_on_leave(1, "2026-12-11")      # memória do 'B' ainda velha

    assert engine_state.refresh_if_changed() is True
    assert accounting.is_comp_off(1, "2026-12-11")


def test_recarga_nao_sobrescreve_instalacao_local_mais_nova(eng, fresh_state, monkeypatch):
    """Worker escritor: uma recarga em andamento leu as folgas ANTES de a escrita local
    instalar a folga nova; a guarda de época descarta a instalação velha."""
    from app.application import calendar as cal
    db.create_db_and_tables()
    with Session(eng) as s:
        engine_state.load_all(s)
    loaded_before = engine_state._loaded_version

    real_fetch = cal.fetch_leaves

    def fetch_then_local_write(session):
        out = real_fetch(session)                 # leitura (ainda sem a folga)
        with Session(eng) as w:                   # escrita local no meio da recarga
            w.add(EmployeeLeave(employee_id=1, start_date="2026-12-11", end_date="2026-12-11", kind="folga_comp"))
            w.commit()
            accounting.set_leaves(*real_fetch(w))  # o que add_leave faz (sync_leaves) no worker escritor
        return out

    monkeypatch.setattr(cal, "fetch_leaves", fetch_then_local_write)
    with Session(eng) as s:
        assert engine_state.load_all(s) is None   # instalação descartada
    assert accounting.is_comp_off(1, "2026-12-11")           # folga nova preservada
    assert engine_state._loaded_version == loaded_before     # versão não avançou

    monkeypatch.setattr(cal, "fetch_leaves", real_fetch)
    engine_state._last_check = 0.0
    assert engine_state.refresh_if_changed() is True         # próxima checagem recarrega de fato
    assert accounting.is_comp_off(1, "2026-12-11")


def test_refresh_sem_mudanca_nao_recarrega_e_custa_um_select(eng, fresh_state):
    db.create_db_and_tables()
    with Session(eng) as s:
        engine_state.load_all(s)
    c = Counter(eng)
    assert engine_state.refresh_if_changed() is False
    assert len(c.stmts) == 1 and c.stmts[0].upper().startswith("SELECT")


def test_recarga_completa_por_ttl_cobre_sql_manual(eng, fresh_state, monkeypatch):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(WorkRuleRow(effective_from="2026-11-04")); s.commit()
        engine_state.load_all(s)
    # UPDATE direto no banco (sem listener) — a versão não muda
    with eng.begin() as conn:
        conn.execute(text("UPDATE work_rules SET weekday_minutes = 480"))
    monkeypatch.setattr(config, "ENGINE_FULL_RELOAD_SECONDS", 300)
    assert engine_state.refresh_if_changed() is False
    assert accounting.get_work_rules()[0].weekday_minutes == 504
    monkeypatch.setattr(engine_state, "_last_full", engine_state._last_full - 301)
    assert engine_state.refresh_if_changed() is True
    assert accounting.get_work_rules()[0].weekday_minutes == 480


def test_falha_no_refresh_mantem_estado_e_nao_propaga(eng, fresh_state, monkeypatch):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(EmployeeShift(employee_id=1, date="2026-12-05")); s.commit()
        engine_state.load_all(s)

    def boom(session):
        raise RuntimeError("banco fora")
    monkeypatch.setattr(engine_state, "current_version", boom)
    assert engine_state.refresh_if_changed() is False
    assert accounting.has_shift(1, "2026-12-05")          # estado antigo preservado


def test_ensure_fresh_desligado_com_zero(monkeypatch):
    monkeypatch.setattr(config, "ENGINE_REFRESH_SECONDS", 0)
    started = []
    monkeypatch.setattr(engine_state.threading, "Thread", lambda *a, **k: started.append(1))
    engine_state.ensure_fresh()
    assert started == []


def test_ensure_fresh_dispara_uma_thread_por_janela(monkeypatch):
    monkeypatch.setattr(config, "ENGINE_REFRESH_SECONDS", 5)
    monkeypatch.setattr(engine_state, "_last_check", engine_state.time.monotonic() - 10)
    started = []

    class FakeThread:
        def __init__(self, *a, **k): started.append(1)
        def start(self): pass
    monkeypatch.setattr(engine_state.threading, "Thread", FakeThread)
    engine_state.ensure_fresh()
    engine_state.ensure_fresh()          # dentro da mesma janela: não dispara de novo
    assert started == [1]


# ── B1: ping do pool só quando ocioso ───────────────────────────────────────────────────
class _FakeCur:
    def __init__(self, log): self.log = log
    def execute(self, sql): self.log.append(sql)
    def close(self): pass


class _FakeConn:
    def __init__(self): self.log = []
    def cursor(self): return _FakeCur(self.log)


def test_ping_so_para_conexao_ociosa(monkeypatch):
    now = {"t": 1000.0}
    monkeypatch.setattr(db.time, "monotonic", lambda: now["t"])
    conn, rec = _FakeConn(), type("Rec", (), {"info": {}})()

    db._ping_if_idle(conn, rec, 30)            # nunca ficou ociosa (conexão nova): sem teste
    rec.info["idle_since"] = now["t"]
    now["t"] += 10
    db._ping_if_idle(conn, rec, 30)            # ociosa 10 s: sem SELECT 1
    assert conn.log == []
    now["t"] += 31
    db._ping_if_idle(conn, rec, 30)            # ociosa 41 s: 1 teste
    assert conn.log == ["SELECT 1"]


def test_listener_marca_checkin_e_chama_ping_no_checkout(monkeypatch):
    e = _new_engine()
    chamadas = []
    monkeypatch.setattr(db, "_ping_if_idle", lambda c, r, secs: chamadas.append((secs, "idle_since" in r.info)))
    db._install_idle_ping(e, 30)
    with e.connect():
        pass
    with e.connect():
        pass
    # 1º checkout: conexão nova (sem carimbo); 2º: já passou por checkin (com carimbo)
    assert chamadas == [(30, False), (30, True)]


def test_ping_que_falha_vira_disconnection_error():
    class Rec:
        info = {"idle_since": 0.0}

    class Cur:
        def execute(self, sql): raise RuntimeError("conexão caiu")
        def close(self): pass

    class Conn:
        def cursor(self): return Cur()

    import time as _t
    Rec.info["idle_since"] = _t.monotonic() - 999
    with pytest.raises(exc.DisconnectionError):
        db._ping_if_idle(Conn(), Rec, 30)


# ── B3: pending-punches em lote ─────────────────────────────────────────────────────────
def _oracle(records, employees, settings, days):
    """Implementação antiga (uma consulta por colaborador × dia) como referência."""
    from app.application.dtos import PendingPunch
    from app.application.employees import schedule_tuple
    s = settings.get_or_create()
    h1, h2 = s.h1_minutes, s.h2_minutes
    today = date.today()
    out = []
    for emp in employees.list_all():
        if not getattr(emp, "active", True):
            continue
        if getattr(emp, "contract_type", None) not in (None, "CLT"):
            continue
        schedule = schedule_tuple(emp)
        for delta in range(1, days + 1):
            iso = (today - timedelta(days=delta)).isoformat()
            override = accounting.weekday_reference_override(schedule, iso)
            on_leave = accounting.is_on_leave(emp.id, iso)
            if accounting.employee_reference(emp.id, iso, None, h1, h2, override, on_leave=on_leave) <= 0:
                continue
            rec = records.get_for_day(emp.id, iso)
            if rec is None:
                out.append(PendingPunch(employee_id=emp.id, employee_name=emp.name, date=iso, kind="falta"))
            elif not rec.abono_code and not rec.exit_time:
                out.append(PendingPunch(employee_id=emp.id, employee_name=emp.name, date=iso,
                                        kind="aberto", entry_time=rec.entry_time))
    out.sort(key=lambda p: (p.date, p.employee_name))
    return out


def test_pending_punches_igual_ao_antigo_e_com_consultas_constantes(eng):
    from app.application.employees import schedule_tuple  # noqa: F401 (garante import)
    db.create_db_and_tables()
    today = date.today()
    with Session(eng) as s:
        ana = Employee(name="Ana", contract_type="CLT")
        bia = Employee(name="Bia")                       # sem tipo = CLT
        pj = Employee(name="Pedro", contract_type="PJ")  # fora do escopo
        off = Employee(name="Inativa", active=False)
        for e in (ana, bia, pj, off):
            s.add(e)
        s.commit()
        # Ana: dia fechado, dia aberto (sem saída) e o resto falta; Bia: tudo falta
        # três dias úteis recentes (sábado/domingo não geram pendência, então não servem de cenário)
        weekdays, d = [], today - timedelta(days=1)
        while len(weekdays) < 3:
            if d.weekday() < 5:
                weekdays.append(d.isoformat())
            d -= timedelta(days=1)
        d1, d2, d3 = weekdays
        s.add(DailyRecord(employee_id=ana.id, date=d1, entry_time="08:00", exit_time="17:00"))
        s.add(DailyRecord(employee_id=ana.id, date=d2, entry_time="08:00"))
        s.add(DailyRecord(employee_id=ana.id, date=d3, entry_time="08:00", abono_code="ATESTADO"))
        # duplicata no mesmo dia: vale a de menor id
        s.add(DailyRecord(employee_id=bia.id, date=d1, entry_time="09:00", exit_time="18:00"))
        s.add(DailyRecord(employee_id=bia.id, date=d1, entry_time="10:00"))
        s.commit()
        s.add(EmployeeLeave(employee_id=bia.id, start_date=d3, end_date=d3, kind="folga_comp"))
        s.commit()
        engine_state.load_all(s)

        records, employees, settings = SqlRecordRepository(s), SqlEmployeeRepository(s), SqlSettingsRepository(s)
        for days in (7, 30):
            expected = _oracle(records, employees, settings, days)
            c = Counter(eng)
            got = pending_punches(records, employees, settings, days)
            assert [p.model_dump() for p in got] == [p.model_dump() for p in expected]
            # settings + employees + 1 consulta de registros, independente de colaboradores × dias
            assert c.count("SELECT") == 3
    assert any(p.kind == "aberto" for p in got) and any(p.kind == "falta" for p in got)


def test_pending_punches_sem_elegiveis_nao_consulta_registros(eng):
    db.create_db_and_tables()
    with Session(eng) as s:
        s.add(Employee(name="Pedro", contract_type="PJ")); s.commit()
        c = Counter(eng)
        assert pending_punches(SqlRecordRepository(s), SqlEmployeeRepository(s), SqlSettingsRepository(s), 7) == []
        assert not any("daily_records" in st for st in c.stmts)


# ── B5: fila de pendentes em uma consulta ───────────────────────────────────────────────
def test_fila_de_pendentes_ordem_e_uma_consulta(eng):
    from app.application import records as rec_uc
    db.create_db_and_tables()
    with Session(eng) as s:
        e = Employee(name="Ana"); s.add(e); s.commit()
        s.add(DailyRecord(employee_id=e.id, date="2026-11-10", status="pendente"))                       # 1
        s.add(DailyRecord(employee_id=e.id, date="2026-11-12", status="aprovado", removal_requested=True))  # 2
        s.add(DailyRecord(employee_id=e.id, date="2026-11-11", status="pendente", removal_requested=True))  # 3
        s.add(DailyRecord(employee_id=e.id, date="2026-11-09", status="aprovado"))                       # fora
        s.commit()
        c = Counter(eng)
        got = rec_uc.list_pending(SqlRecordRepository(s))
        assert c.count("SELECT") == 1
        # pendentes (data desc) primeiro, depois só pedidos de exclusão
        assert [(r.date, r.status) for r in got] == [
            ("2026-11-11", "pendente"), ("2026-11-10", "pendente"), ("2026-11-12", "aprovado")]


# ── B2: escrita sem refresh ─────────────────────────────────────────────────────────────
def test_add_e_update_devolvem_objeto_completo_sem_refresh(eng):
    db.create_db_and_tables()
    with Session(eng, expire_on_commit=False) as s:
        employees = SqlEmployeeRepository(s)
        e = employees.add(Employee(name="Ana", contract_type="PJ"))
        assert e.id is not None and e.name == "Ana" and e.active is True
        assert accounting._CONTRACTS[e.id] == "PJ"
        e.contract_type = "CLT"
        employees.update(e)
        assert accounting._CONTRACTS[e.id] == "CLT"
        st = SqlSettingsRepository(s).get_or_create()
        assert st.id is not None and (st.h1_minutes, st.h2_minutes) == (480, 240)
        assert s.exec(select(Settings)).all().__len__() == 1


# ── A2: backfill ────────────────────────────────────────────────────────────────────────
def test_backfill_sem_pendencia_e_uma_consulta_e_com_pendencia_calcula(eng):
    from app.application.records import backfill_missing_calculations
    db.create_db_and_tables()
    with Session(eng) as s:
        c = Counter(eng)
        assert backfill_missing_calculations(s) == 0
        assert c.count("SELECT") == 1

        e = Employee(name="Ana"); s.add(e); s.commit()
        s.add(DailyRecord(employee_id=e.id, date="2026-11-10", entry_time="08:00", exit_time="17:00"))
        s.add(DailyRecord(employee_id=e.id, date="2026-11-11", entry_time="08:00"))   # aberto: fica NULL
        s.add(DailyRecord(employee_id=e.id, date="2026-11-12", entry_time="08:00", abono_code=""))  # abono vazio
        s.commit()
        assert backfill_missing_calculations(s) == 1
        c.reset()
        assert backfill_missing_calculations(s) == 0
        assert c.count("SELECT") == 1           # abono '' e registro aberto não reabrem o caminho completo
