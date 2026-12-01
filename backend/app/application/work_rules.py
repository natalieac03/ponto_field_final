"""Regras de jornada com vigência por data: semente, leitura e instalação no motor."""
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.domain import accounting
from app.domain.models import Employee, WorkRuleRow

# Jornada de 42h da empresa (comunicado interno): 8h24/dia em 5x2, plantão de
# sábado de 8h24 com folga compensatória na sexta seguinte. Vigência 04/11/2026.
DEFAULT_RULE_FROM = "2026-11-04"
DEFAULT_RULE_LABEL = "Jornada 42h (8h24/dia, 5x2) — empresa desde 04/11/2026"


def seed_default_rule(session: Session) -> bool:
    """Insere a regra 42h se a tabela estiver vazia. Idempotente e seguro contra
    boots concorrentes (unique em effective_from)."""
    if session.exec(select(WorkRuleRow)).first() is not None:
        return False
    session.add(WorkRuleRow(effective_from=DEFAULT_RULE_FROM, label=DEFAULT_RULE_LABEL))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        return False
    return True


def list_rules(session: Session) -> list[WorkRuleRow]:
    return list(session.exec(select(WorkRuleRow).order_by(WorkRuleRow.effective_from)).all())


def fetch_rules(session: Session) -> list:
    """Lê as regras de jornada (sem instalar)."""
    return [
        accounting.WorkRule(
            effective_from=r.effective_from,
            weekday_minutes=r.weekday_minutes,
            saturday_shift_minutes=r.saturday_shift_minutes,
            alert_minutes=r.alert_minutes,
            label=r.label,
        )
        for r in list_rules(session)
    ]


def sync_rules(session: Session) -> None:
    accounting.set_work_rules(fetch_rules(session))


def fetch_contracts(session: Session) -> dict:
    """{employee_id: tipo de contrato} (sem instalar); só as 2 colunas necessárias."""
    return {eid: ct for eid, ct in session.exec(select(Employee.id, Employee.contract_type)).all()}


def sync_contracts(session: Session) -> None:
    """Instala o tipo de contrato de cada colaborador (escopo da regra 42h)."""
    accounting.set_contracts(fetch_contracts(session))
