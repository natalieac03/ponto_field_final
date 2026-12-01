"""Implementações SQLModel das portas de repositório."""
from sqlalchemy import or_
from sqlmodel import Session, select

from app.domain import accounting
from app.domain.models import (
    ActivityLog, DailyRecord, Employee, EmployeeLeave, EmployeeShift, Settings,
)


# Nota: get_session usa expire_on_commit=False e o id vem do INSERT...RETURNING, então não é
# preciso `refresh` após o commit (era uma ida e volta extra ao banco por escrita).


class SqlEmployeeRepository:
    def __init__(self, session: Session):
        self.s = session

    def get(self, employee_id: int) -> Employee | None:
        return self.s.get(Employee, employee_id)

    def list_all(self) -> list[Employee]:
        return list(self.s.exec(select(Employee)).all())

    def find_by_name(self, name_lower: str) -> Employee | None:
        for e in self.list_all():
            if e.name.lower() == name_lower:
                return e
        return None

    def count(self) -> int:
        return len(self.list_all())

    def add(self, emp: Employee) -> Employee:
        self.s.add(emp)
        self.s.commit()
        accounting.set_contract(emp.id, emp.contract_type)   # escopo da regra 42h
        return emp

    def update(self, emp: Employee) -> Employee:
        self.s.add(emp)
        self.s.commit()
        accounting.set_contract(emp.id, emp.contract_type)
        return emp

    def delete(self, emp: Employee) -> None:
        emp_id = emp.id
        for r in self.s.exec(select(DailyRecord).where(DailyRecord.employee_id == emp.id)).all():
            self.s.delete(r)
        # Escalas e ausências do colaborador saem junto (senão um novo colaborador que
        # reaproveite o id herdaria plantões/folgas do anterior).
        for model in (EmployeeLeave, EmployeeShift):
            for row in self.s.exec(select(model).where(model.employee_id == emp_id)).all():
                self.s.delete(row)
        self.s.delete(emp)
        self.s.commit()
        accounting.forget_employee(emp_id)


class SqlRecordRepository:
    def __init__(self, session: Session):
        self.s = session

    def get(self, record_id: int) -> DailyRecord | None:
        return self.s.get(DailyRecord, record_id)

    def get_for_day(self, employee_id: int, date: str) -> DailyRecord | None:
        return self.s.exec(
            select(DailyRecord)
            .where(DailyRecord.employee_id == employee_id)
            .where(DailyRecord.date == date)
        ).first()

    def list_all(self) -> list[DailyRecord]:
        return list(self.s.exec(select(DailyRecord).order_by(DailyRecord.date.desc())).all())

    def list_by_employee(self, employee_id: int) -> list[DailyRecord]:
        return list(self.s.exec(
            select(DailyRecord)
            .where(DailyRecord.employee_id == employee_id)
            .order_by(DailyRecord.date.desc())
        ).all())

    def list_by_month(self, prefix: str) -> list[DailyRecord]:
        return list(self.s.exec(
            select(DailyRecord)
            .where(DailyRecord.date.startswith(prefix))
            .order_by(DailyRecord.date)
        ).all())

    def list_between(self, start_iso: str, end_iso: str,
                     employee_ids: list[int] | None = None) -> list[DailyRecord]:
        """Registros com start_iso <= data <= end_iso (opcionalmente só destes colaboradores),
        numa única consulta. Ordenado por id: em duplicatas (employee_id, date) o menor id vence."""
        q = select(DailyRecord).where(DailyRecord.date >= start_iso, DailyRecord.date <= end_iso)
        if employee_ids is not None:
            q = q.where(DailyRecord.employee_id.in_(employee_ids))
        return list(self.s.exec(q.order_by(DailyRecord.id)).all())

    def list_pending_queue(self) -> list[DailyRecord]:
        """Pendentes de aprovação + pedidos de exclusão, numa consulta só (data desc, id desc)."""
        return list(self.s.exec(
            select(DailyRecord)
            .where(or_(DailyRecord.status == "pendente", DailyRecord.removal_requested == True))  # noqa: E712
            .order_by(DailyRecord.date.desc(), DailyRecord.id.desc())
        ).all())

    def list_by_status(self, status: str) -> list[DailyRecord]:
        return list(self.s.exec(
            select(DailyRecord)
            .where(DailyRecord.status == status)
            .order_by(DailyRecord.date.desc())
        ).all())

    def add(self, rec: DailyRecord) -> DailyRecord:
        self.s.add(rec)
        self.s.commit()
        return rec

    def update(self, rec: DailyRecord) -> DailyRecord:
        self.s.add(rec)
        self.s.commit()
        return rec

    def delete(self, rec: DailyRecord) -> None:
        self.s.delete(rec)
        self.s.commit()


class SqlSettingsRepository:
    def __init__(self, session: Session):
        self.s = session

    def get_or_create(self) -> Settings:
        s = self.s.exec(select(Settings)).first()
        if not s:
            s = Settings(std_minutes=480, h1_minutes=480, h2_minutes=240)
            self.s.add(s)
            self.s.commit()
        return s

    def update(self, settings: Settings) -> Settings:
        self.s.add(settings)
        self.s.commit()
        return settings

    def journey_params(self) -> tuple[int, int]:
        s = self.get_or_create()
        return s.h1_minutes, s.h2_minutes


class SqlActivityLogRepository:
    def __init__(self, session: Session):
        self.s = session

    def add(self, log: ActivityLog) -> ActivityLog:
        self.s.add(log)
        self.s.commit()
        return log

    def list_since(self, since_iso: str) -> list[ActivityLog]:
        return list(self.s.exec(
            select(ActivityLog)
            .where(ActivityLog.created_at >= since_iso)
            .order_by(ActivityLog.id.desc())
        ).all())

    def list_for_employee(self, employee_id: int, since_iso: str, until_iso: str) -> list[ActivityLog]:
        return list(self.s.exec(
            select(ActivityLog)
            .where(ActivityLog.employee_id == employee_id)
            .where(ActivityLog.created_at >= since_iso)
            .where(ActivityLog.created_at < until_iso)
            .order_by(ActivityLog.id.desc())
        ).all())
