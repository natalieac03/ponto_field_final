import type { EmployeeLeave, EmployeeShift } from "../../types";

/** Início da regra 42h da empresa (espelha DEFAULT_RULE_FROM do backend). Plantões
 *  anteriores seguem a regra legada (4h) e não geram folga compensatória. */
export const COMP_OFF_RULE_FROM = "2026-11-04";

const addDays = (isoDate: string, n: number): string => {
  const d = new Date(isoDate + "T12:00");
  d.setDate(d.getDate() + n);
  return d.toISOString().slice(0, 10);
};

/** Plantão de sábado → sexta da semana seguinte (+6 dias). */
export const suggestedCompOffDate = (shiftDate: string): string => addDays(shiftDate, 6);

const isSaturday = (isoDate: string) => new Date(isoDate + "T12:00").getDay() === 6;

/** A folga compensa o plantão se cair na semana seguinte (segunda a domingo) —
 *  é onde o saldo das duas semanas fecha em 2 × 42h. */
export const inFollowingWeek = (shiftDate: string, day: string) =>
  day >= addDays(shiftDate, 2) && day <= addDays(shiftDate, 8);

const compOffDays = (leaves: EmployeeLeave[], employeeId: number): string[] => {
  const out: string[] = [];
  for (const lv of leaves) {
    if (lv.kind !== "folga_comp" || lv.employee_id !== employeeId) continue;
    for (let d = lv.start_date; d <= lv.end_date; d = addDays(d, 1)) out.push(d);
  }
  return out;
};

/** Plantões de sábado (regra 42h) sem folga compensatória na semana seguinte. */
export function pendingCompOff(shifts: EmployeeShift[], leaves: EmployeeLeave[]): EmployeeShift[] {
  const cache = new Map<number, string[]>();
  return shifts
    .filter(sh => sh.date >= COMP_OFF_RULE_FROM && isSaturday(sh.date))
    .filter(sh => {
      if (!cache.has(sh.employee_id)) cache.set(sh.employee_id, compOffDays(leaves, sh.employee_id));
      return !cache.get(sh.employee_id)!.some(d => inFollowingWeek(sh.date, d));
    })
    .sort((a, b) => a.date.localeCompare(b.date));
}

export const brDate = (isoDate: string) => isoDate.split("-").reverse().join("/");
export const weekdayName = (isoDate: string) =>
  ["Domingo", "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado"][new Date(isoDate + "T12:00").getDay()];
