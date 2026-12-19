import { useMemo, useState } from "react";
import { api } from "../../api/client";
import { Modal } from "../../components/Modal";
import type { Employee, EmployeeLeave, EmployeeShift } from "../../types";
import { COMP_OFF_RULE_FROM, brDate, inFollowingWeek, pendingCompOff, suggestedCompOffDate, weekdayName } from "./compOff";

const COMP_COLOR = "#0d9488";

/** Modal: marcar a folga compensatória de um colaborador. Escolhendo o plantão de sábado,
 *  a data sugerida é a sexta da semana seguinte (editável). Também aceita uma data livre. */
export function CompOffModal({ employees, shifts, leaves, initial, onClose, onSaved }: {
  employees: Employee[]; shifts: EmployeeShift[]; leaves: EmployeeLeave[];
  initial?: { employeeId?: number; shiftDate?: string; date?: string };
  onClose: () => void; onSaved: (msg: string) => void;
}) {
  const [employeeId, setEmployeeId] = useState<number | "">(initial?.employeeId ?? "");
  const [shiftDate, setShiftDate] = useState<string>(initial?.shiftDate ?? "");
  const [date, setDate] = useState<string>(
    initial?.date ?? (initial?.shiftDate ? suggestedCompOffDate(initial.shiftDate) : ""));
  const [err, setErr] = useState("");
  const [saving, setSaving] = useState(false);

  const pendingKeys = useMemo(
    () => new Set(pendingCompOff(shifts, leaves).map(s => `${s.employee_id}|${s.date}`)), [shifts, leaves]);

  // Plantões do colaborador sob a regra 42h (sábados), mais antigos por último
  const plantoes = useMemo(() => {
    if (employeeId === "") return [];
    return shifts
      .filter(s => s.employee_id === employeeId && s.date >= COMP_OFF_RULE_FROM
        && new Date(s.date + "T12:00").getDay() === 6)
      .sort((a, b) => b.date.localeCompare(a.date));
  }, [shifts, employeeId]);

  // A data só é sobrescrita por sugestão enquanto o usuário não a escolheu (nem veio do calendário)
  const [dateTouched, setDateTouched] = useState(initial?.date !== undefined);

  const pickEmployee = (id: number | "") => {
    setEmployeeId(id); setShiftDate(""); setErr("");
    if (!dateTouched) setDate("");          // sugestão do colaborador anterior não vale mais
    // com um único pendente, já sugere
    if (id !== "") {
      const pend = pendingCompOff(shifts, leaves).filter(s => s.employee_id === id);
      if (pend.length === 1) {
        setShiftDate(pend[0].date);
        if (!dateTouched) setDate(suggestedCompOffDate(pend[0].date));
      }
    }
  };

  const pickShift = (d: string) => {
    setShiftDate(d); setErr("");
    if (d && !dateTouched) setDate(suggestedCompOffDate(d));
  };

  const dayName = date ? weekdayName(date) : "";
  const outsideWindow = !!shiftDate && !!date && !inFollowingWeek(shiftDate, date);
  const weekendPick = date && [0, 6].includes(new Date(date + "T12:00").getDay());

  const save = async () => {
    setErr("");
    if (employeeId === "") { setErr("Selecione o colaborador."); return; }
    if (!date) { setErr("Informe a data da folga."); return; }
    setSaving(true);
    try {
      await api.addLeave({
        employee_id: Number(employeeId), start_date: date, end_date: date, kind: "folga_comp",
        note: shiftDate ? `Compensa plantão de ${brDate(shiftDate)}` : "Folga compensatória",
      });
      const nome = employees.find(e => e.id === Number(employeeId))?.name ?? "Colaborador";
      onSaved(`Folga compensatória de ${nome} marcada em ${brDate(date)} (${weekdayName(date).toLowerCase()}).`);
      onClose();
    } catch (e) { setErr(e instanceof Error ? e.message : "Erro."); }
    finally { setSaving(false); }
  };

  return (
    <Modal title="🔁 Folga compensatória" onClose={onClose} maxWidth={440}>
      <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 16, lineHeight: 1.5 }}>
        Compensa o <strong>plantão de sábado (8h24)</strong>: por padrão, na <strong>sexta da semana seguinte</strong>.
        No dia da folga o colaborador não tem jornada esperada e as duas semanas fecham em 42h cada.
      </div>

      <div className="form-group" style={{ marginBottom: 12 }}>
        <label htmlFor="compoffmod-1">Colaborador *</label>
        <select id="compoffmod-1" value={employeeId}
          onChange={e => pickEmployee(e.target.value === "" ? "" : Number(e.target.value))}>
          <option value="">— selecione —</option>
          {employees.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
        </select>
      </div>

      {employeeId !== "" && (
        <div className="form-group" style={{ marginBottom: 12 }}>
          <label htmlFor="compoffmod-2">Plantão compensado (opcional)</label>
          <select id="compoffmod-2" value={shiftDate} onChange={e => pickShift(e.target.value)}>
            <option value="">— data livre —</option>
            {plantoes.map(s => (
              <option key={s.id} value={s.date}>
                Sáb {brDate(s.date)} {pendingKeys.has(`${s.employee_id}|${s.date}`) ? "· sem folga" : "· já compensado"}
              </option>
            ))}
          </select>
          {plantoes.length === 0 && (
            <div style={{ fontSize: 11.5, color: "var(--muted)", marginTop: 4 }}>
              Nenhum plantão de sábado marcado para este colaborador desde 04/11/2026.
            </div>
          )}
        </div>
      )}

      <div className="form-group" style={{ marginBottom: 12 }}>
        <label htmlFor="compoffmod-3">Data da folga *</label>
        <input id="compoffmod-3" type="date" value={date}
          onChange={e => { setDate(e.target.value); setDateTouched(true); setErr(""); }} />
        {dayName && (
          <div style={{ fontSize: 11.5, color: weekendPick ? "var(--danger, #dc2626)" : COMP_COLOR, marginTop: 4, fontWeight: 600 }}>
            {dayName}{weekendPick ? " — fim de semana já é descanso; confirme se é isso mesmo" : ""}
          </div>
        )}
        {outsideWindow && (
          <div style={{ fontSize: 11.5, color: "var(--danger, #dc2626)", marginTop: 4 }}>
            Fora da semana seguinte ao plantão ({brDate(shiftDate)}): a folga será salva, mas o plantão
            continuará aparecendo como “sem folga” e as semanas não fecham em 42h cada.
          </div>
        )}
      </div>

      {err && <div role="alert" className="alert alert-error" style={{ marginBottom: 12 }}>{err}</div>}

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button className="btn btn-secondary" onClick={onClose}>Cancelar</button>
        <button className="btn btn-primary" onClick={save} disabled={saving}>
          {saving ? "Salvando…" : "Marcar folga"}
        </button>
      </div>
    </Modal>
  );
}
