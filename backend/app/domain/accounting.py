"""Motor de cálculo do banco de horas — modelo Folha de Ponto FieldTech v2.

Lógica pura (sem I/O) p/ ser testável. Regras em [[folha-ponto-spec]]:
- Tipo de dia: H1 (útil, 8h) | H2 (sábado, 4h) | H3 (domingo/feriado, 0h) = 44h/semana.
- Banco de horas = Σ(efetivo − referência) acumulado.
- Abonos AB/AT/VG contam como trabalhado; FA gera débito; FE zera a referência.
- Extra 50% (acima da jornada, ou sábado/facultativo sem escala), Extra 100%
  (domingo e feriado não facultativo, Súmula 146/TST), adicional noturno 22h–05h (+20%).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date as date_cls

from app.domain.constants import (
    ABONO_AS_WORKED, ABONO_FOLGA, DAILY_ALERT_MINUTES, H1_MINUTES, H2_MINUTES,
    HOLIDAYS_2026, NIGHT_END_MIN, NIGHT_PCT, NIGHT_START_MIN,
)
from app.domain.time_utils import calc_break_minutes, calc_worked_minutes, time_to_minutes


# ── Calendário dinâmico (alimentado pelo banco via infra; fallback = constante) ──
_CAL_HOLIDAYS: set[str] | None = None      # dias inteiros (feriado/facultativo/evento)
_CAL_PARTIAL: dict[str, int] = {}          # data → minutos abatidos (dispensa parcial)
_CAL_LABELS: dict[str, str] = {}           # data → rótulo (p/ relatórios)
_CAL_KINDS: dict[str, str] = {}            # data → feriado | facultativo | evento


# Época do estado em memória: sobe a cada instalação (set_*). engine_state.load_all compara a
# época de antes das leituras com a de antes de instalar para não sobrescrever uma instalação
# mais nova (ex.: o worker que acabou de gravar uma folga) com dados lidos antes dela.
_EPOCH = 0


def epoch() -> int:
    return _EPOCH


def _bump_epoch() -> None:
    global _EPOCH
    _EPOCH += 1


# Ausências programadas por colaborador: {employee_id: {data_iso: rótulo}}
_LEAVES: dict[int, dict[str, str]] = {}
# Subconjunto das ausências que são FOLGA COMPENSATÓRIA de plantão: {employee_id: {datas}}
_COMP_OFF: dict[int, set[str]] = {}


def set_leaves(leaves: dict[int, dict[str, str]],
               comp_off: dict[int, set[str]] | None = None) -> None:
    """Instalado no startup e a cada mudança de férias/licença/folga compensatória."""
    global _LEAVES, _COMP_OFF
    _bump_epoch()
    _LEAVES = {int(k): dict(v) for k, v in leaves.items()}
    _COMP_OFF = {int(k): set(v) for k, v in (comp_off or {}).items()}


def is_comp_off(employee_id: int | None, iso_date: str) -> bool:
    """Este dia é folga compensatória (de plantão de sábado) para o colaborador?"""
    if employee_id is None:
        return False
    return iso_date in _COMP_OFF.get(int(employee_id), set())


# ── Regras de jornada com VIGÊNCIA POR DATA ──────────────────────────────────
# Sem regra instalada (ou data anterior à 1ª vigência) vale a regra LEGADA (44h,
# parâmetros h1/h2 das Configurações). Cada dia usa a regra da PRÓPRIA data — nunca
# a de hoje — então instalar uma regra nova não reescreve dias anteriores.
@dataclass(frozen=True)
class WorkRule:
    effective_from: str                 # YYYY-MM-DD (inclusive)
    weekday_minutes: int = 504          # seg-sex: 8h24 (42h/semana em 5x2)
    saturday_shift_minutes: int = 504   # plantão de sábado: 8h24 (folga comp. na sexta seguinte)
    alert_minutes: int = DAILY_ALERT_MINUTES
    label: str = ""


_RULES: list[WorkRule] = []
# {employee_id: tipo de contrato}; ausente/None = tratado como CLT
_CONTRACTS: dict[int, str | None] = {}


def set_work_rules(rules: list[WorkRule]) -> None:
    global _RULES
    _bump_epoch()
    _RULES = sorted(rules, key=lambda r: r.effective_from)


def get_work_rules() -> list[WorkRule]:
    """Regras de jornada atualmente instaladas no processo (cópia)."""
    return list(_RULES)


def set_contracts(contracts: dict[int, str | None]) -> None:
    global _CONTRACTS
    _bump_epoch()
    _CONTRACTS = {int(k): v for k, v in contracts.items()}


def forget_employee(employee_id: int) -> None:
    """Colaborador excluído: limpa escalas/ausências/contrato em memória (o id pode
    ser reaproveitado pelo banco e não deve herdar o estado do anterior)."""
    _bump_epoch()
    eid = int(employee_id)
    _SHIFTS.pop(eid, None)
    _LEAVES.pop(eid, None)
    _COMP_OFF.pop(eid, None)
    _CONTRACTS.pop(eid, None)


def set_contract(employee_id: int, contract: str | None, remove: bool = False) -> None:
    """Atualiza o contrato de UM colaborador (cadastro/edição/exclusão), sem reler tudo."""
    _bump_epoch()
    if remove:
        _CONTRACTS.pop(int(employee_id), None)
    else:
        _CONTRACTS[int(employee_id)] = contract


def rule_for(iso_date: str) -> WorkRule | None:
    """Regra vigente NA DATA (a de maior effective_from <= data); None = legado."""
    found = None
    for r in _RULES:
        if r.effective_from <= iso_date:
            found = r
        else:
            break
    return found


def rule_applies(employee_id: int | None, iso_date: str) -> WorkRule | None:
    """Regra que vale para o colaborador na data: CLT (ou contrato não informado)
    e quem está escalado em plantões. Demais contratos seguem o legado."""
    rule = rule_for(iso_date)
    if rule is None or employee_id is None:
        return rule
    contract = _CONTRACTS.get(int(employee_id))
    if contract in (None, "CLT"):
        return rule
    # Contrato fora da CLT entra a partir da SEMANA do 1º plantão na vigência — um
    # plantão futuro não reclassifica retroativamente os dias já fechados.
    firsts = [d for d in shift_days(employee_id) if d >= rule.effective_from]
    if firsts and iso_date >= week_bounds(min(firsts))[0]:
        return rule
    return None


def daily_alert_minutes(employee_id: int | None, iso_date: str) -> int:
    rule = rule_applies(employee_id, iso_date)
    return rule.alert_minutes if rule else DAILY_ALERT_MINUTES


def leave_days(employee_id: int | None) -> dict[str, str]:
    """{data: rótulo} das ausências do colaborador."""
    if employee_id is None:
        return {}
    return _LEAVES.get(int(employee_id), {})


def is_on_leave(employee_id: int | None, iso_date: str) -> bool:
    return iso_date in leave_days(employee_id)


# Escalas marcadas na agenda: {employee_id: {datas ISO}}
_SHIFTS: dict[int, set[str]] = {}


def set_shifts(shifts: dict[int, set[str]]) -> None:
    """Instalado no startup e a cada mudança da agenda de escalas."""
    global _SHIFTS
    _bump_epoch()
    _SHIFTS = {int(k): set(v) for k, v in shifts.items()}


def shift_days(employee_id: int | None) -> set[str]:
    if employee_id is None:
        return set()
    return _SHIFTS.get(int(employee_id), set())


def has_shift(employee_id: int | None, iso_date: str) -> bool:
    """Este colaborador está escalado neste dia?"""
    return iso_date in shift_days(employee_id)


def week_bounds(iso_date: str) -> tuple[str, str]:
    """(segunda, domingo) da semana da data."""
    from datetime import timedelta
    d = date_cls.fromisoformat(iso_date)
    mon = d - timedelta(days=d.weekday())
    return mon.isoformat(), (mon + timedelta(days=6)).isoformat()


def week_has_shift(employee_id: int | None, iso_date: str) -> bool:
    """A semana desta data tem algum dia de escala p/ o colaborador?"""
    days = shift_days(employee_id)
    if not days:
        return False
    start, end = week_bounds(iso_date)
    return any(start <= d <= end for d in days)


# Regra da semana de virada de mês. None = jornada fixa legada (8h/4h) sempre;
# "YYYY-MM-DD" = a partir dessa data o formato da semana inteira (seg-dom) é
# decidido pela escala real. Datas anteriores ao corte seguem a regra legada,
# para que fechamentos passados não mudem.
_BOUNDARY_FROM: str | None = None


def set_boundary_week_by_schedule(from_date: str | None) -> None:
    """Instalado no startup a partir da env BOUNDARY_WEEK_FROM (vazio = desligada)."""
    global _BOUNDARY_FROM
    _BOUNDARY_FROM = from_date or None


def week_crosses_month(iso_date: str) -> bool:
    """A semana (seg-dom) desta data cai em dois meses/anos diferentes?

    Fechamento de folha é sempre por mês-calendário (1º ao último dia, nunca
    quebrado). Redistribuir as 4h do sábado pelos dias úteis só faz sentido
    dentro de uma semana inteira contida no mesmo mês — numa semana de virada,
    metade dos dias ficaria "devendo" horas que só se pagam no mês seguinte.
    """
    mon_iso, sun_iso = week_bounds(iso_date)
    mon, sun = date_cls.fromisoformat(mon_iso), date_cls.fromisoformat(sun_iso)
    return (mon.year, mon.month) != (sun.year, sun.month)


def employee_reference(employee_id: int | None, iso_date: str, abono: str | None,
                       h1: int, h2: int, override: int | None,
                       on_leave: bool = False,
                       holidays: set[str] | None = None) -> int:
    """Jornada esperada do dia PARA ESTE COLABORADOR — sempre 44h/semana.

    Ordem: férias/licença → folga (FE) → jornada personalizada → domingo/feriado
    → semana de virada de mês → escala marcada na agenda → redistribuição semanal.

    Semana COM escala:  8h de seg-sex + 4h no dia escalado  = 44h
    Semana SEM escala:  8h48 de seg-sex, sáb/dom descanso   = 44h
    Trabalho em dia de descanso: domingo/feriado não facultativo = extra 100%;
    sábado sem escala / facultativo / evento = extra 50% (ver `compute_day`).

    Semana que cruza a virada do mês: usa jornada FIXA (8h dia útil / 4h
    sábado), igual à Folha oficial — o fechamento mensal nunca é quebrado, e
    a redistribuição semanal só é coerente dentro de um mês fechado.
    """
    if on_leave or abono in ABONO_FOLGA:
        return 0
    if override is not None:          # jornada personalizada tem prioridade
        return 0 if day_type(iso_date, holidays) == "H3" else override
    if day_type(iso_date, holidays) == "H3":   # domingo/feriado
        return 0

    wd = date_cls.fromisoformat(iso_date).weekday()   # 0=seg … 6=dom

    # Regra 42h (vigência por data): dia útil fixo; sábado só em plantão; a virada
    # de mês e a redistribuição semanal não existem aqui (todo dia útil = 8h24).
    rule = rule_applies(employee_id, iso_date)
    if rule is not None:
        if wd < 5:
            return rule.weekday_minutes
        return rule.saturday_shift_minutes if (wd == 5 and has_shift(employee_id, iso_date)) else 0

    # Semana de virada (regra legada): fixo. A partir da data de corte, segue o
    # fluxo normal abaixo — week_has_shift/has_shift olham datas, não o mês, então
    # o formato da semana inteira vale nos dois lados da virada. Dias antes do
    # corte continuam na regra legada (fechamentos passados intactos).
    if week_crosses_month(iso_date) and not (_BOUNDARY_FROM and iso_date >= _BOUNDARY_FROM):
        return h2 if wd >= 5 else h1

    week_target = h1 * 5 + h2                  # 44h
    if has_shift(employee_id, iso_date):       # dia escalado
        return h2 if wd >= 5 else h1
    if wd >= 5:                                # sáb/dom sem escala = descanso
        return 0
    if week_has_shift(employee_id, iso_date):  # semana tem escala → 8h/dia
        return h1
    return week_target // 5                    # sem escala → 8h48/dia


def set_calendar(holidays: set[str], partial: dict[str, int],
                 labels: dict[str, str] | None = None,
                 kinds: dict[str, str] | None = None) -> None:
    """Instalado no startup e a cada mudança do calendário editável."""
    global _CAL_HOLIDAYS, _CAL_PARTIAL, _CAL_LABELS, _CAL_KINDS
    _bump_epoch()
    _CAL_HOLIDAYS = set(holidays)
    _CAL_PARTIAL = dict(partial)
    _CAL_LABELS = dict(labels or {})
    _CAL_KINDS = dict(kinds or {})


def active_holidays() -> set[str]:
    return _CAL_HOLIDAYS if _CAL_HOLIDAYS is not None else HOLIDAYS_2026


def partial_deduction(iso_date: str) -> int:
    return _CAL_PARTIAL.get(iso_date, 0)


def calendar_label(iso_date: str) -> str | None:
    return _CAL_LABELS.get(iso_date)


def calendar_kind(iso_date: str) -> str | None:
    return _CAL_KINDS.get(iso_date)


def day_type(iso_date: str, holidays: set[str] | None = None) -> str:
    """H1 (útil) | H2 (sábado) | H3 (domingo/feriado)."""
    holidays = active_holidays() if holidays is None else holidays
    d = date_cls.fromisoformat(iso_date)
    if iso_date in holidays or d.weekday() == 6:  # domingo
        return "H3"
    if d.weekday() == 5:  # sábado
        return "H2"
    return "H1"


def reference_minutes(dtype: str, abono: str | None,
                      h1: int = H1_MINUTES, h2: int = H2_MINUTES,
                      override: int | None = None) -> int:
    """Jornada esperada do dia. Folga (FE) zera a referência.

    `override` (minutos) vem da jornada semanal personalizada do colaborador e
    substitui a referência de dias úteis/sábado (H1/H2). Domingo/feriado (H3)
    permanece 0. `override=0` = folga naquele dia da semana; `None` = padrão global.
    """
    if abono in ABONO_FOLGA:
        return 0
    if dtype == "H3":
        return 0
    base = override if override is not None else (h1 if dtype == "H1" else h2)
    return base


def weekday_reference_override(schedule: tuple | None, iso_date: str) -> int | None:
    """Minutos esperados p/ o dia da semana da data, pela jornada personalizada.

    `schedule` é uma 7-tupla (seg..dom) de int|None; None = usar padrão global.
    """
    if not schedule:
        return None
    idx = date_cls.fromisoformat(iso_date).weekday()  # 0=segunda … 6=domingo
    return schedule[idx] if idx < len(schedule) else None


def _abs_interval(start_min: int, end_min: int) -> tuple[int, int]:
    """Normaliza p/ minutos absolutos, tratando virada de meia-noite."""
    if end_min < start_min:
        end_min += 24 * 60
    return start_min, end_min


def _overlap(a1: int, a2: int, b1: int, b2: int) -> int:
    return max(0, min(a2, b2) - max(a1, b1))


def night_minutes(entry: str, exit_time: str,
                  break_start: str | None = None, break_end: str | None = None) -> int:
    """Minutos trabalhados dentro da janela noturna 22:00–05:00 (desconta intervalo)."""
    s, e = _abs_interval(time_to_minutes(entry), time_to_minutes(exit_time))
    windows = [(k * 1440 + NIGHT_START_MIN, k * 1440 + 1440 + NIGHT_END_MIN) for k in (-1, 0, 1)]
    total = sum(_overlap(s, e, w1, w2) for w1, w2 in windows)
    if break_start and break_end:
        bs, be = _abs_interval(time_to_minutes(break_start), time_to_minutes(break_end))
        total -= sum(_overlap(bs, be, w1, w2) for w1, w2 in windows)
    return max(total, 0)


@dataclass
class DayResult:
    day_type: str
    reference: int        # jornada esperada (min)
    worked: int           # total trabalhado (min)
    effective: int        # trabalhado + abono pago (base do saldo)
    balance: int          # effective − reference
    normal: int           # horas NORMAIS (dentro da jornada) — min
    shortfall: int        # atraso/horas falta (jornada não cumprida) — min
    rest_day: bool        # dia de descanso p/ este colaborador (ref. 0)
    extra50: int          # extra normal: além do expediente — min
    extra100: int         # extra em dobro: trabalho no descanso — min
    night: int            # min na janela noturna
    night_bonus: int      # adicional (night × 20%) em min
    over_limit: bool      # > 10h


def compute_day(
    iso_date: str,
    entry: str | None,
    break_start: str | None,
    break_end: str | None,
    exit_time: str | None,
    abono: str | None = None,
    holidays: set[str] | None = None,
    h1: int = H1_MINUTES,
    h2: int = H2_MINUTES,
    schedule: tuple | None = None,
    on_leave: bool = False,
    employee_id: int | None = None,
) -> DayResult:
    dtype = day_type(iso_date, holidays)
    override = weekday_reference_override(schedule, iso_date)
    reference = employee_reference(employee_id, iso_date, abono, h1, h2, override,
                                   on_leave=on_leave, holidays=holidays)
    if reference > 0:
        reference = max(reference - partial_deduction(iso_date), 0)

    if entry and exit_time:
        brk = calc_break_minutes(break_start, break_end)
        worked = calc_worked_minutes(entry, exit_time, brk)
        night = night_minutes(entry, exit_time, break_start, break_end)
    else:
        worked = 0
        night = 0

    # Efetivo: abono "como trabalhado" (AB/AT/VG) credita exatamente a
    # referência do dia, descartando o ponto batido de fato — mesma regra da
    # Folha oficial (K14 = J14 nesses dias, nunca o valor real registrado).
    effective = worked
    if abono in ABONO_AS_WORKED:
        effective = reference

    # ── Classificação DP/Contabilidade (CLT Art. 59 + Súmula 146 do TST) ────
    # Dia SEM jornada esperada = descanso do colaborador (domingo, feriado,
    # sábado de quem não faz escala, ponto facultativo, folga, férias/licença).
    # Dentro desse grupo, só domingo e feriado NÃO facultativo são descanso
    # semanal remunerado de fato — trabalho nesses dias é EM DOBRO (100%),
    # conforme Súmula 146/TST. Sábado sem escala e ponto facultativo/evento
    # não são descanso legal (não há DSR a dobrar): o trabalho ali é extra
    # normal (50%), igual a qualquer hora excedente da jornada.
    # Dia COM jornada: até a jornada = horas NORMAIS; o que passa = extra 50%
    # (ficar depois do expediente ou entrar mais cedo). O que falta = atraso.
    rest_day = reference == 0
    if rest_day:
        normal = 0
        shortfall = 0
        is_sunday = date_cls.fromisoformat(iso_date).weekday() == 6
        is_mandatory_holiday = calendar_kind(iso_date) == "feriado"
        # Folga compensatória de plantão NÃO é descanso semanal (DSR): trabalhar
        # nela é extra normal (50%). Férias/licença/folga programada seguem em dobro.
        # (Classificação a confirmar com DP/jurídico.)
        comp_off = is_comp_off(employee_id, iso_date)
        dobra = (is_sunday or is_mandatory_holiday or (on_leave and not comp_off)
                 or (abono in ABONO_FOLGA))
        extra50 = 0 if dobra else worked
        extra100 = worked if dobra else 0
    else:
        normal = min(worked, reference)
        extra50 = max(worked - reference, 0)
        extra100 = 0
        # Abono pago (atestado/viagem/abono) não gera atraso
        shortfall = 0 if abono in ABONO_AS_WORKED else max(reference - worked, 0)
    night_bonus = round(night * NIGHT_PCT)

    return DayResult(
        day_type=dtype,
        reference=reference,
        worked=worked,
        effective=effective,
        balance=effective - reference,
        normal=normal,
        shortfall=shortfall,
        rest_day=rest_day,
        extra50=extra50,
        extra100=extra100,
        night=night,
        night_bonus=night_bonus,
        over_limit=worked > daily_alert_minutes(employee_id, iso_date),
    )
