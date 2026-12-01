"""Regra de jornada 42h (8h24/dia, 5x2) com vigência por data — empresa desde 04/11/2026.

Contrato:
- Antes da vigência, nada muda (histórico imutável): regra legada 44h (h1/h2).
- Da vigência em diante: dia útil = 504 min; sábado só se escalado (plantão, 504);
  domingo/feriado = 0; folga compensatória (EmployeeLeave 'folga_comp') = 0.
- Vale para CLT (ou contrato não informado) e para quem está escalado em plantões.
"""
from datetime import date

import pytest

from app.domain import accounting, banking
from app.domain.accounting import WorkRule, compute_day, employee_reference

H1, H2 = 480, 240
RULE = WorkRule(effective_from="2026-11-04")
EMP = 7


@pytest.fixture
def com_regra():
    accounting.set_work_rules([RULE])
    yield
    accounting.set_work_rules([])


def ref(iso, emp=EMP, **kw):
    return employee_reference(emp, iso, kw.get("abono"), H1, H2, None,
                              on_leave=kw.get("on_leave", False))


# ── vigência por dia ─────────────────────────────────────────────────────────
def test_antes_da_vigencia_segue_legado(com_regra):
    # terça 03/11/2026 (semana 02–08/11, sem virada, sem escala) → 8h48 legado
    assert ref("2026-11-03") == 528
    # quarta 28/10 (semana 26/10–01/11 cruza o mês) → fixo legado (8h)
    assert ref("2026-10-28") == 480
    # semana 19-23/10 (sem virada, sem escala) → 8h48 legado
    assert ref("2026-10-21") == 528


def test_historico_identico_com_e_sem_regra_instalada():
    datas = [date(2026, 10, 1).toordinal() + i for i in range(34)]  # 01/10..03/11
    sem = [ref(date.fromordinal(o).isoformat()) for o in datas]
    accounting.set_work_rules([RULE])
    try:
        com = [ref(date.fromordinal(o).isoformat()) for o in datas]
    finally:
        accounting.set_work_rules([])
    assert sem == com


def test_a_partir_da_vigencia_dia_util_vale_504(com_regra):
    assert ref("2026-11-04") == 504          # quarta, 1º dia da regra
    assert ref("2026-11-27") == 504          # sexta
    assert ref("2026-12-16") == 504          # data legal: nada muda


def test_domingo_e_feriado_zeram(com_regra):
    assert ref("2026-11-08") == 0            # domingo
    accounting.set_calendar({"2026-11-20"}, {}, {}, {"2026-11-20": "feriado"})
    assert ref("2026-11-20") == 0


def test_sabado_so_conta_se_escalado(com_regra):
    assert ref("2026-11-07") == 0
    accounting.set_shifts({EMP: {"2026-11-07"}})
    assert ref("2026-11-07") == 504


def test_semana_inteira_soma_42h(com_regra):
    dias = [f"2026-11-{d:02d}" for d in range(23, 30)]   # seg 23 .. dom 29
    assert sum(ref(d) for d in dias) == 2520


def test_virada_de_mes_nao_importa_na_regra_nova(com_regra):
    # semana 30/11–06/12 cruza mês; com ou sem corte da virada o resultado é igual
    dias = [f"2026-12-{d:02d}" for d in range(1, 7)] + ["2026-11-30"]
    sem_corte = [ref(d) for d in dias]
    accounting.set_boundary_week_by_schedule("2026-11-01")
    try:
        com_corte = [ref(d) for d in dias]
    finally:
        accounting.set_boundary_week_by_schedule(None)
    assert sem_corte == com_corte
    assert sum(sem_corte) == 2520


# ── escopo: CLT e escalados ──────────────────────────────────────────────────
def test_nao_clt_sem_plantao_fica_no_legado(com_regra):
    accounting.set_contracts({EMP: "PJ"})
    try:
        assert ref("2026-11-24") == 528      # semana sem virada, sem escala → legado
    finally:
        accounting.set_contracts({})


def test_nao_clt_escalado_em_plantao_entra_na_regra(com_regra):
    accounting.set_contracts({EMP: "Estágio"})
    accounting.set_shifts({EMP: {"2026-11-28"}})
    try:
        assert ref("2026-11-24") == 504
        assert ref("2026-11-28") == 504
    finally:
        accounting.set_contracts({})


def test_plantao_futuro_nao_reclassifica_dias_ja_fechados_do_nao_clt(com_regra):
    accounting.set_contracts({EMP: "PJ"})
    accounting.set_shifts({EMP: {"2026-12-12"}})      # sábado futuro; semana começa 07/12
    try:
        assert ref("2026-11-24") == 528               # antes da semana do plantão → legado
        assert ref("2026-12-07") == 504               # a partir da semana do plantão
    finally:
        accounting.set_contracts({})


def test_excluir_colaborador_limpa_estado_em_memoria():
    accounting.set_shifts({EMP: {"2026-11-28"}})
    accounting.set_leaves({EMP: {"2026-12-04": "x"}}, comp_off={EMP: {"2026-12-04"}})
    accounting.set_contracts({EMP: "PJ"})
    accounting.forget_employee(EMP)
    assert not accounting.has_shift(EMP, "2026-11-28")
    assert not accounting.is_on_leave(EMP, "2026-12-04")
    assert not accounting.is_comp_off(EMP, "2026-12-04")


def test_clt_e_contrato_nao_informado_entram(com_regra):
    accounting.set_contracts({EMP: "CLT", 8: None})
    try:
        assert ref("2026-11-24", emp=EMP) == 504
        assert ref("2026-11-24", emp=8) == 504
    finally:
        accounting.set_contracts({})


# ── 8h24 não gera débito; jornadas das duas opções ──────────────────────────
@pytest.mark.parametrize("entrada,ini,fim,saida", [
    ("08:00", "12:00", "13:36", "18:00"),    # opção 1 (intervalo 1h36)
    ("07:30", "11:30", "12:45", "17:09"),    # opção 2 (intervalo 1h15)
])
def test_opcoes_de_horario_fecham_8h24(com_regra, entrada, ini, fim, saida):
    r = compute_day("2026-11-24", entrada, ini, fim, saida, h1=H1, h2=H2, employee_id=EMP)
    assert r.worked == 504 and r.reference == 504
    assert r.balance == 0 and r.shortfall == 0 and r.extra50 == 0


def test_plantao_sabado_8h24(com_regra):
    accounting.set_shifts({EMP: {"2026-11-28"}})
    r = compute_day("2026-11-28", "08:00", "12:00", "13:36", "18:00",
                    h1=H1, h2=H2, employee_id=EMP)
    assert r.reference == 504 and r.worked == 504 and r.balance == 0
    assert not r.rest_day and r.extra50 == 0 and r.extra100 == 0


# ── folga compensatória ──────────────────────────────────────────────────────
def test_folga_comp_zera_referencia(com_regra):
    accounting.set_leaves({EMP: {"2026-12-04": "Folga compensatória"}},
                          comp_off={EMP: {"2026-12-04"}})
    assert ref("2026-12-04", on_leave=True) == 0
    assert accounting.is_comp_off(EMP, "2026-12-04")
    assert not accounting.is_comp_off(EMP, "2026-12-03")


def test_trabalho_na_folga_comp_e_extra50_nao_100(com_regra):
    accounting.set_leaves({EMP: {"2026-12-04": "Folga compensatória"}},
                          comp_off={EMP: {"2026-12-04"}})
    r = compute_day("2026-12-04", "08:00", "12:00", "13:36", "18:00",
                    h1=H1, h2=H2, on_leave=True, employee_id=EMP)
    assert r.extra50 == 504 and r.extra100 == 0


def test_trabalho_em_ferias_continua_extra100(com_regra):
    accounting.set_leaves({EMP: {"2026-12-04": "Férias"}})
    r = compute_day("2026-12-04", "08:00", "12:00", "13:36", "18:00",
                    h1=H1, h2=H2, on_leave=True, employee_id=EMP)
    assert r.extra100 == 504 and r.extra50 == 0


def test_plantao_mais_folga_comp_fecha_saldo_zero_nas_duas_semanas(make_rec):
    """Sáb 28/11 (plantão 8h24) + sexta 04/12 (folga comp): 5040 min = 2 × 2520."""
    accounting.set_work_rules([RULE])
    accounting.set_shifts({EMP: {"2026-11-28"}})
    accounting.set_leaves({EMP: {"2026-12-04": "Folga compensatória"}},
                          comp_off={EMP: {"2026-12-04"}})
    try:
        recs = []
        d = date(2026, 11, 23)
        while d <= date(2026, 12, 6):
            iso = d.isoformat()
            if d.weekday() < 5 and iso != "2026-12-04":
                recs.append(make_rec(iso, "08:00", "12:00", "13:36", "18:00"))
            elif iso == "2026-11-28":
                recs.append(make_rec(iso, "08:00", "12:00", "13:36", "18:00"))
            d = date.fromordinal(d.toordinal() + 1)
        st = banking.period_stats(recs, date(2026, 11, 23), date(2026, 12, 6),
                                  H1, H2, today=date(2027, 1, 1),
                                  leave_days={"2026-12-04": "Folga compensatória"},
                                  employee_id=EMP)
        assert st["reference"] == 5040
        assert st["worked"] == 5040
        assert st["balance"] == 0
        assert st["folgas_comp"] == 1 and st["ferias"] == 0
    finally:
        accounting.set_work_rules([])


# ── alerta de jornada longa vem da regra ─────────────────────────────────────
def test_alerta_de_jornada_longa_usa_alert_minutes_da_regra():
    accounting.set_work_rules([WorkRule(effective_from="2026-11-04", alert_minutes=624)])
    try:
        r = compute_day("2026-11-24", "07:00", "12:00", "13:00", "18:05",
                        h1=H1, h2=H2, employee_id=EMP)      # 10h05 trabalhadas
        assert r.worked == 605 and r.over_limit is False
    finally:
        accounting.set_work_rules([])
    r = compute_day("2026-11-24", "07:00", "12:00", "13:00", "18:05",
                    h1=H1, h2=H2, employee_id=EMP)
    assert r.over_limit is True              # sem regra: limite legado 600
