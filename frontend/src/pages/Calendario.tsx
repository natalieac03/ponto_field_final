import { useEffect, useMemo, useState } from "react";
import { api } from "../api/client";
import { confirmDialog } from "../components/ConfirmDialog";
import { Modal } from "../components/Modal";
import { ESCALA_COLOR, FERIAS_COLOR, KIND, MONTHS, WD, fmtDeduct, iso } from "../features/calendar/shared";
import { AccordionGroup, EmptyGroupState, GroupFilters } from "../features/calendar/GroupedList";
import { LeaveModal } from "../features/calendar/LeaveModal";
import { CompOffModal } from "../features/calendar/CompOffModal";
import { brDate, pendingCompOff, suggestedCompOffDate, weekdayName } from "../features/calendar/compOff";
import { LEAVE_KIND_LABEL } from "../types";
import type { CalendarDay, CalendarKind, Employee, EmployeeLeave, EmployeeShift, HolidaySuggestion } from "../types";

export function Calendario() {
  const now = new Date();
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);
  const [days, setDays] = useState<CalendarDay[]>([]);
  const [editing, setEditing] = useState<string | null>(null);
  const [suggestions, setSuggestions] = useState<HolidaySuggestion[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState<string | null>(null);
  const [leaves, setLeaves] = useState<EmployeeLeave[]>([]);
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [leaveModal, setLeaveModal] = useState(false);
  const [shifts, setShifts] = useState<EmployeeShift[]>([]);
  const [shiftModal, setShiftModal] = useState(false);
  const [compModal, setCompModal] = useState<{ employeeId?: number; shiftDate?: string; date?: string } | null>(null);

  const [shiftEmpFilter, setShiftEmpFilter] = useState<number | "all">("all");
  const [shiftScope, setShiftScope] = useState<"upcoming" | "all">("upcoming");
  const [expandedShiftEmp, setExpandedShiftEmp] = useState<Set<number>>(new Set());

  const [leaveEmpFilter, setLeaveEmpFilter] = useState<number | "all">("all");
  const [leaveScope, setLeaveScope] = useState<"upcoming" | "all">("upcoming");
  const [expandedLeaveEmp, setExpandedLeaveEmp] = useState<Set<number>>(new Set());

  const load = () => api.getCalendar().then(setDays).catch(console.error);
  const loadLeaves = () => api.getLeaves().then(setLeaves).catch(console.error);
  const loadShifts = () => api.getShifts().then(setShifts).catch(console.error);
  useEffect(() => {
    Promise.all([
      api.getCalendar().then(setDays),
      api.getLeaves().then(setLeaves),
      api.getShifts().then(setShifts),
      api.getEmployees().then(es => setEmployees(es.filter(e => e.active))),
    ]).catch(console.error).finally(() => setLoading(false));
  }, []);

  const empName = (id: number) => employees.find(e => e.id === id)?.name ?? `#${id}`;

  // Escalas por data: {data: [nomes]}
  const shiftByDate = useMemo(() => {
    const m: Record<string, string[]> = {};
    for (const sh of shifts) (m[sh.date] ??= []).push(empName(sh.employee_id));
    return m;
  }, [shifts, employees]);

  // Dias de ausência por data: {data: [nomes]} — folga compensatória fica à parte (🔁)
  const { leaveByDate, compByDate } = useMemo(() => {
    const leave: Record<string, string[]> = {};
    const comp: Record<string, string[]> = {};
    for (const lv of leaves) {
      const target = lv.kind === "folga_comp" ? comp : leave;
      const start = new Date(lv.start_date + "T12:00");
      const end = new Date(lv.end_date + "T12:00");
      for (const d = new Date(start); d <= end; d.setDate(d.getDate() + 1)) {
        const key = d.toISOString().slice(0, 10);
        (target[key] ??= []).push(empName(lv.employee_id));
      }
    }
    return { leaveByDate: leave, compByDate: comp };
  }, [leaves, employees]);

  // Plantões de sábado (regra 42h) ainda sem folga compensatória na semana seguinte
  // (só colaboradores ativos: a lista de escalas traz também os desligados)
  const pending = useMemo(() => {
    const active = new Set(employees.map(e => e.id));
    return pendingCompOff(shifts.filter(s => active.has(s.employee_id)), leaves);
  }, [shifts, leaves, employees]);
  const pendingByDate = useMemo(() => {
    const m: Record<string, typeof pending> = {};
    for (const p of pending) (m[p.date] ??= []).push(p);
    return m;
  }, [pending]);

  const flash = (m: string) => { setMsg(m); setTimeout(() => setMsg(null), 4000); };

  const todayISO = new Date().toISOString().slice(0, 10);

  const toggleInSet = (setFn: (updater: (prev: Set<number>) => Set<number>) => void, id: number) =>
    setFn(prev => { const n = new Set(prev); n.has(id) ? n.delete(id) : n.add(id); return n; });

  const shiftGroups = useMemo(() => {
    const filtered = shifts.filter(sh =>
      (shiftScope === "all" || sh.date >= todayISO) &&
      (shiftEmpFilter === "all" || sh.employee_id === shiftEmpFilter));
    const byEmp = new Map<number, EmployeeShift[]>();
    for (const sh of filtered) (byEmp.get(sh.employee_id) ?? byEmp.set(sh.employee_id, []).get(sh.employee_id)!).push(sh);
    for (const list of byEmp.values()) list.sort((a, b) => a.date.localeCompare(b.date));
    return [...byEmp.entries()].sort((a, b) => empName(a[0]).localeCompare(empName(b[0])));
  }, [shifts, shiftScope, shiftEmpFilter, employees]);

  const leaveGroups = useMemo(() => {
    const filtered = leaves.filter(lv =>
      (leaveScope === "all" || lv.end_date >= todayISO) &&
      (leaveEmpFilter === "all" || lv.employee_id === leaveEmpFilter));
    const byEmp = new Map<number, EmployeeLeave[]>();
    for (const lv of filtered) (byEmp.get(lv.employee_id) ?? byEmp.set(lv.employee_id, []).get(lv.employee_id)!).push(lv);
    for (const list of byEmp.values()) list.sort((a, b) => a.start_date.localeCompare(b.start_date));
    return [...byEmp.entries()].sort((a, b) => empName(a[0]).localeCompare(empName(b[0])));
  }, [leaves, leaveScope, leaveEmpFilter, employees]);

  const byDate = useMemo(() => Object.fromEntries(days.map(d => [d.date, d])), [days]);

  const cells = useMemo(() => {
    const first = new Date(year, month - 1, 1);
    const total = new Date(year, month, 0).getDate();
    const off = (first.getDay() + 6) % 7;
    const out: (number | null)[] = Array(off).fill(null);
    for (let d = 1; d <= total; d++) out.push(d);
    while (out.length % 7 !== 0) out.push(null);
    return out;
  }, [year, month]);

  const changeMonth = (dir: -1 | 1) => {
    const d = new Date(year, month - 1 + dir, 1);
    setYear(d.getFullYear()); setMonth(d.getMonth() + 1);
  };

  const doImport = async (fac: boolean) => {
    setBusy(true);
    try {
      const r = await api.importHolidays(year, fac);
      flash(r.added > 0 ? `${r.added} feriado(s) de ${year} importado(s).` : `Nada novo para ${year}.`);
      load(); setSuggestions(null);
    } catch (e) { flash(e instanceof Error ? e.message : "Erro."); }
    finally { setBusy(false); }
  };

  return (
    <div>
      <div className="sec-header">
        <div className="month-nav">
          <button className="icon-btn" onClick={() => changeMonth(-1)}>‹</button>
          <span className="month-display">{MONTHS[month - 1]} {year}</span>
          <button className="icon-btn" onClick={() => changeMonth(1)}>›</button>
        </div>
        <div className="row">
          <button className="btn btn-secondary btn-sm" disabled={busy} onClick={() => doImport(false)}>
            {busy ? "Importando…" : `🇧🇷 Importar feriados ${year}`}
          </button>
          <button className="btn btn-primary btn-sm" onClick={() => setShiftModal(true)}>
            📋 Marcar escala
          </button>
          <button className="btn btn-secondary btn-sm" onClick={() => setCompModal({})}>
            🔁 Folga compensatória
          </button>
          <button className="btn btn-secondary btn-sm" onClick={() => setLeaveModal(true)}>
            🏖 Férias / licença / folga
          </button>
          <button className="btn btn-secondary btn-sm"
            onClick={() => suggestions ? setSuggestions(null) : api.getHolidaySuggestions(year).then(setSuggestions)}>
            {suggestions ? "Ocultar lista" : "Ver feriados oficiais"}
          </button>
        </div>
      </div>

      {msg && <div role="status" className="alert alert-success" style={{ marginBottom: 12 }}>{msg}</div>}

      <div className="card">
        <div className="card-title">Calendário — clique num dia para marcar</div>
        <p style={{ fontSize: 12, color: "var(--muted)", marginBottom: 14 }}>
          Feriado/facultativo de dia inteiro vira H3 (referência 0). Evento com dispensa
          parcial (ex.: jogo do Brasil −3h) abate da jornada do dia. Nacionais + Goiás +
          Goiânia importados em um clique.
        </p>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(7,1fr)", gap: 6, marginBottom: 6 }}>
          {WD.map((w, i) => (
            <div key={w} style={{ textAlign: "center", fontSize: 11, fontWeight: 700, color: i >= 5 ? "var(--muted)" : "var(--text)", padding: "4px 0" }}>{w}</div>
          ))}
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(7,1fr)", gap: 6 }}>
          {loading ? cells.map((d, i) => d === null
            ? <div key={`e${i}`} />
            : <div key={`sk${i}`} className="skeleton cal-day-cell" />
          ) : cells.map((d, i) => {
            if (d === null) return <div key={`e${i}`} />;
            const dt = iso(year, month, d);
            const mk = byDate[dt];
            const st = mk ? KIND[mk.kind] : null;
            const weekend = i % 7 >= 5;
            return (
              <button key={dt} onClick={() => setEditing(dt)} className="cal-day-cell"
                title={mk ? `${mk.label} (${fmtDeduct(mk.deduct_minutes)})` : "Marcar este dia"}
                style={{
                  padding: 6, borderRadius: "var(--radius)", cursor: "pointer", textAlign: "left",
                  fontFamily: "var(--font)",
                  background: st ? st.bg : weekend ? "var(--surface2)" : "var(--surface)",
                  border: `1px solid ${st ? st.color + "55" : "var(--border2)"}`,
                  display: "flex", flexDirection: "column", gap: 2, overflow: "hidden",
                }}>
                <span style={{ fontSize: 13, fontWeight: 700, fontFamily: "var(--mono)", color: st ? st.color : weekend ? "var(--muted)" : "var(--text)" }}>
                  {String(d).padStart(2, "0")}
                </span>
                {mk && (
                  <span style={{ fontSize: 11, lineHeight: 1.25, color: st!.color, fontWeight: 600, overflow: "hidden" }}>
                    {st!.icon} <span className="cal-tag-text">{mk.label}{mk.deduct_minutes !== null && ` (${fmtDeduct(mk.deduct_minutes)})`}</span>
                  </span>
                )}
                {shiftByDate[dt]?.length > 0 && (
                  <span title={`Escala: ${shiftByDate[dt].join(", ")}`}
                    style={{ fontSize: 11, lineHeight: 1.2, color: "var(--escala)", fontWeight: 700, overflow: "hidden" }}>
                    📋 <span className="cal-tag-text">{shiftByDate[dt].length === 1 ? shiftByDate[dt][0].split(" ")[0] : `${shiftByDate[dt].length} escalados`}</span>
                  </span>
                )}
                {leaveByDate[dt]?.length > 0 && (
                  <span title={`Ausência: ${leaveByDate[dt].join(", ")}`}
                    style={{ fontSize: 11, lineHeight: 1.2, color: "var(--ferias)", fontWeight: 700, overflow: "hidden" }}>
                    🏖 <span className="cal-tag-text">{leaveByDate[dt].length === 1 ? leaveByDate[dt][0].split(" ")[0] : `${leaveByDate[dt].length} ausentes`}</span>
                  </span>
                )}
                {compByDate[dt]?.length > 0 && (
                  <span title={`Folga compensatória: ${compByDate[dt].join(", ")}`}
                    style={{ fontSize: 11, lineHeight: 1.2, color: FERIAS_COLOR, fontWeight: 700, overflow: "hidden" }}>
                    🔁 <span className="cal-tag-text">{compByDate[dt].length === 1 ? compByDate[dt][0].split(" ")[0] : `${compByDate[dt].length} em folga`}</span>
                  </span>
                )}
                {pendingByDate[dt]?.length > 0 && (
                  <span title={`Plantão sem folga compensatória: ${pendingByDate[dt].map(p => empName(p.employee_id)).join(", ")}`}
                    style={{ fontSize: 11, lineHeight: 1.2, color: "var(--danger, #dc2626)", fontWeight: 700, overflow: "hidden" }}>
                    ⚠ <span className="cal-tag-text">sem folga</span>
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {suggestions && (
        <div className="card">
          <div className="card-title">Feriados oficiais {year} — nacionais + Goiás + Goiânia</div>
          <button className="btn btn-secondary btn-sm" disabled={busy} style={{ marginBottom: 10 }}
            onClick={() => doImport(true)}>Importar também os facultativos</button>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Data</th><th>Feriado</th><th>Tipo</th><th>Status</th></tr></thead>
              <tbody>
                {suggestions.map(s0 => {
                  const [yy, mm, dd] = s0.date.split("-");
                  return (
                    <tr key={s0.date}>
                      <td className="mono">{dd}/{mm}/{yy}</td>
                      <td>{s0.label}</td>
                      <td style={{ color: KIND[s0.kind].color, fontSize: 12 }}>{KIND[s0.kind].icon} {KIND[s0.kind].label}</td>
                      <td style={{ fontSize: 12 }}>{s0.already_added ? "✓ marcado" : "—"}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {pending.length > 0 && (
        <div className="card" style={{ borderLeft: "3px solid var(--danger, #dc2626)" }}>
          <div className="card-title">⚠ Plantões sem folga compensatória ({pending.length})</div>
          <p style={{ fontSize: 12, color: "var(--muted)", marginBottom: 12 }}>
            O plantão de sábado (8h24) deve ser compensado na semana seguinte, por padrão na sexta.
            Sem a folga, o colaborador fica com 8h24 a mais no banco de horas.
          </p>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Colaborador</th><th>Plantão</th><th>Folga sugerida</th><th></th></tr></thead>
              <tbody>
                {pending.map(p => {
                  const sug = suggestedCompOffDate(p.date);
                  return (
                    <tr key={p.id}>
                      <td>{empName(p.employee_id)}</td>
                      <td className="mono">{brDate(p.date)} <span style={{ color: "var(--muted)" }}>({weekdayName(p.date).slice(0, 3)})</span></td>
                      <td className="mono">{brDate(sug)} <span style={{ color: "var(--muted)" }}>({weekdayName(sug).slice(0, 3)})</span></td>
                      <td>
                        <button className="btn btn-secondary btn-sm"
                          onClick={() => setCompModal({ employeeId: p.employee_id, shiftDate: p.date })}>
                          🔁 Marcar folga
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {shifts.length > 0 && (
        <div className="card">
          <div className="card-title">Escalas marcadas</div>
          <p style={{ fontSize: 12, color: "var(--muted)", marginBottom: 12 }}>
            Dia escalado conta como jornada normal (sábado: 8h24 desde 04/11/2026, 4h antes). Sábado
            <strong> não escalado</strong> vira <strong>extra 50%</strong> — a dobra (100%)
            vale só para domingo e feriado não facultativo (Súmula 146/TST).
          </p>
          <GroupFilters empFilter={shiftEmpFilter} setEmpFilter={setShiftEmpFilter}
            scope={shiftScope} setScope={setShiftScope} employees={employees} />
          {shiftGroups.length === 0 ? (
            <EmptyGroupState message="Nenhuma escala neste filtro." filtered={shiftEmpFilter !== "all" || shiftScope !== "upcoming"}
              onClear={() => { setShiftEmpFilter("all"); setShiftScope("upcoming"); }} />
          ) : shiftGroups.map(([empId, list]) => (
            <AccordionGroup key={empId} title={empName(empId)} icon="📋" accent={ESCALA_COLOR} count={list.length} countLabel="escala(s)"
              expanded={expandedShiftEmp.has(empId)} onToggle={() => toggleInSet(setExpandedShiftEmp, empId)}>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Data</th><th>Dia</th><th>Obs.</th><th></th></tr></thead>
                  <tbody>
                    {list.map(sh => {
                      const d = new Date(sh.date + "T12:00");
                      return (
                        <tr key={sh.id}>
                          <td className="mono">{sh.date.split("-").reverse().join("/")}</td>
                          <td style={{ fontSize: 12 }}>{["Domingo","Segunda","Terça","Quarta","Quinta","Sexta","Sábado"][d.getDay()]}</td>
                          <td style={{ fontSize: 12, color: "var(--muted)" }}>{sh.note ?? "—"}</td>
                          <td>
                            <button className="btn btn-danger btn-sm"
                              onClick={async () => {
                                if (!(await confirmDialog(`Remover a escala de ${empName(sh.employee_id)} em ${sh.date.split("-").reverse().join("/")}?`, { danger: true }))) return;
                                try { await api.deleteShift(sh.id); loadShifts(); flash("Escala removida."); }
                                catch (e) { flash(e instanceof Error ? e.message : "Erro."); }
                              }}>Remover</button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </AccordionGroup>
          ))}
        </div>
      )}

      {leaves.length > 0 && (
        <div className="card">
          <div className="card-title">Ausências e folgas programadas</div>
          <p style={{ fontSize: 12, color: "var(--muted)", marginBottom: 12 }}>
            Férias, licenças e folgas (inclusive compensatórias): nos dias marcados o colaborador não tem
            jornada esperada — não gera débito no banco de horas.
          </p>
          <GroupFilters empFilter={leaveEmpFilter} setEmpFilter={setLeaveEmpFilter}
            scope={leaveScope} setScope={setLeaveScope} employees={employees} />
          {leaveGroups.length === 0 ? (
            <EmptyGroupState message="Nenhum período neste filtro." filtered={leaveEmpFilter !== "all" || leaveScope !== "upcoming"}
              onClear={() => { setLeaveEmpFilter("all"); setLeaveScope("upcoming"); }} />
          ) : leaveGroups.map(([empId, list]) => (
            <AccordionGroup key={empId} title={empName(empId)} icon="🏖" accent={FERIAS_COLOR} count={list.length} countLabel="período(s)"
              expanded={expandedLeaveEmp.has(empId)} onToggle={() => toggleInSet(setExpandedLeaveEmp, empId)}>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Início</th><th>Fim</th><th>Dias</th><th>Tipo</th><th>Obs.</th><th></th></tr></thead>
                  <tbody>
                    {list.map(lv => {
                      const dias = Math.round(
                        (new Date(lv.end_date + "T12:00").getTime() - new Date(lv.start_date + "T12:00").getTime())
                        / 86400000) + 1;
                      return (
                        <tr key={lv.id}>
                          <td className="mono">{lv.start_date.split("-").reverse().join("/")}</td>
                          <td className="mono">{lv.end_date.split("-").reverse().join("/")}</td>
                          <td className="mono">{dias}</td>
                          <td style={{ fontSize: 12 }}>{LEAVE_KIND_LABEL[lv.kind] ?? lv.kind}</td>
                          <td style={{ fontSize: 12, color: "var(--muted)" }}>{lv.note ?? "—"}</td>
                          <td>
                            <button className="btn btn-danger btn-sm"
                              onClick={async () => {
                                if (!(await confirmDialog(`Remover a ausência (${LEAVE_KIND_LABEL[lv.kind] ?? lv.kind}) de ${empName(lv.employee_id)}?`, { danger: true }))) return;
                                try { await api.deleteLeave(lv.id); loadLeaves(); flash("Período removido."); }
                                catch (e) { flash(e instanceof Error ? e.message : "Erro."); }
                              }}>Remover</button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </AccordionGroup>
          ))}
        </div>
      )}

      {editing && (
        <DayModal date={editing} existing={byDate[editing] ?? null}
          shiftNames={shiftByDate[editing] ?? []} leaveNames={leaveByDate[editing] ?? []}
          compNames={compByDate[editing] ?? []}
          pendingNames={(pendingByDate[editing] ?? []).map(p => ({ id: p.employee_id, name: empName(p.employee_id) }))}
          onMarkComp={opts => { setEditing(null); setCompModal(opts); }}
          onClose={() => setEditing(null)} onSaved={() => { load(); }} />
      )}

      {compModal && (
        <CompOffModal employees={employees} shifts={shifts} leaves={leaves} initial={compModal}
          onClose={() => setCompModal(null)}
          onSaved={(m) => { loadLeaves(); flash(m); }} />
      )}

      {leaveModal && (
        <LeaveModal employees={employees} onClose={() => setLeaveModal(false)}
          onSaved={(m) => { loadLeaves(); flash(m); }} />
      )}

      {shiftModal && (
        <ShiftModal employees={employees} onClose={() => setShiftModal(false)}
          onSaved={(m) => { loadShifts(); flash(m); }} />
      )}
    </div>
  );
}

// Atalhos de folga no modal do dia: ocupam a largura toda e quebram linha (nomes longos)
const shortcutBtn: React.CSSProperties = {
  width: "100%", justifyContent: "flex-start", textAlign: "left",
  whiteSpace: "normal", height: "auto", lineHeight: 1.35, padding: "8px 12px",
};

function DayModal({ date, existing, shiftNames, leaveNames, compNames, pendingNames, onMarkComp, onClose, onSaved }: {
  date: string; existing: CalendarDay | null; shiftNames: string[]; leaveNames: string[];
  compNames: string[]; pendingNames: { id: number; name: string }[];
  onMarkComp: (opts: { employeeId?: number; shiftDate?: string; date?: string }) => void;
  onClose: () => void; onSaved: () => void;
}) {
  const [kind, setKind] = useState<CalendarKind>(existing?.kind ?? "feriado");
  const [label, setLabel] = useState(existing?.label ?? "");
  const [partial, setPartial] = useState(existing?.deduct_minutes != null);
  const [hours, setHours] = useState(existing?.deduct_minutes ? String(Math.floor(existing.deduct_minutes / 60)) : "3");
  const [mins, setMins] = useState(existing?.deduct_minutes ? String(existing.deduct_minutes % 60) : "0");
  const [err, setErr] = useState("");
  const [saving, setSaving] = useState(false);
  const [y, m, d] = date.split("-");

  const save = async () => {
    if (!label.trim()) { setErr("Descreva o motivo (ex.: Independência, Jogo do Brasil)."); return; }
    const deduct = partial ? Number(hours) * 60 + Number(mins) : null;
    if (partial && (!deduct || deduct <= 0)) { setErr("Informe um tempo de dispensa válido."); return; }
    setSaving(true);
    try { await api.upsertCalendarDay({ date, kind, label: label.trim(), deduct_minutes: deduct }); onSaved(); onClose(); }
    catch (e) { setErr(e instanceof Error ? e.message : "Erro."); }
    finally { setSaving(false); }
  };

  const remove = async () => {
    if (!existing) return;
    if (!(await confirmDialog(`Remover a marcação de ${d}/${m}/${y}?`, { danger: true }))) return;
    setSaving(true);
    try { await api.deleteCalendarDay(existing.id); onSaved(); onClose(); }
    catch (e) { setErr(e instanceof Error ? e.message : "Erro."); }
    finally { setSaving(false); }
  };

  const hasEvents = shiftNames.length > 0 || leaveNames.length > 0 || compNames.length > 0;

  return (
    <Modal title={`📅 ${d}/${m}/${y}`} onClose={onClose} maxWidth={480}>
      <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 16 }}>
        Dia inteiro = referência 0 (H3). Parcial = abate N minutos da jornada.
      </div>

      {hasEvents && (
        <div className="form-group" style={{ marginBottom: 16 }}>
          <label id="grp-calendario-1">Eventos do dia</label>
          <div role="group" aria-labelledby="grp-calendario-1" style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
            {shiftNames.map(n => (
              <span key={`sh-${n}`} style={{ display: "inline-flex", alignItems: "center", gap: 6,
                background: "rgba(124,58,237,0.10)", border: "1px solid rgba(124,58,237,0.35)",
                color: "#7c3aed", borderRadius: "var(--radius-lg)", padding: "6px 12px", fontSize: 12, fontWeight: 600 }}>
                📋 {n} — escala
              </span>
            ))}
            {leaveNames.map(n => (
              <span key={`lv-${n}`} style={{ display: "inline-flex", alignItems: "center", gap: 6,
                background: "rgba(13,148,136,0.10)", border: "1px solid rgba(13,148,136,0.35)",
                color: "#0d9488", borderRadius: "var(--radius-lg)", padding: "6px 12px", fontSize: 12, fontWeight: 600 }}>
                🏖 {n} — ausente
              </span>
            ))}
            {compNames.map(n => (
              <span key={`cp-${n}`} style={{ display: "inline-flex", alignItems: "center", gap: 6,
                background: "rgba(13,148,136,0.10)", border: "1px solid rgba(13,148,136,0.35)",
                color: "#0d9488", borderRadius: "var(--radius-lg)", padding: "6px 12px", fontSize: 12, fontWeight: 600 }}>
                🔁 {n} — folga compensatória
              </span>
            ))}
          </div>
        </div>
      )}

      <div className="form-group" style={{ marginBottom: 16 }}>
        <label id="grp-calendario-2">Folga compensatória</label>
        <div role="group" aria-labelledby="grp-calendario-2" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {pendingNames.map(p => (
            <button key={p.id} className="btn btn-secondary btn-sm" style={shortcutBtn}
              onClick={() => onMarkComp({ employeeId: p.id, shiftDate: date })}>
              🔁 {p.name} — plantão sem folga: marcar em {brDate(suggestedCompOffDate(date))} ({weekdayName(suggestedCompOffDate(date)).slice(0, 3)})
            </button>
          ))}
          <button className="btn btn-secondary btn-sm" style={shortcutBtn}
            onClick={() => onMarkComp({ date })}>
            🔁 Marcar folga compensatória em {d}/{m}
          </button>
        </div>
      </div>

      <div className="form-group" style={{ marginBottom: 12 }}>
        <label id="grp-calendario-3">Tipo</label>
        <div role="group" aria-labelledby="grp-calendario-3" style={{ display: "flex", gap: 8 }}>
          {(Object.keys(KIND) as CalendarKind[]).map(k => (
            <button key={k} onClick={() => setKind(k)}
              style={{ flex: 1, padding: "9px 8px", borderRadius: "var(--radius)", cursor: "pointer", fontSize: 12.5, fontWeight: 600, fontFamily: "var(--font)",
                background: kind === k ? KIND[k].bg : "var(--surface2)",
                color: kind === k ? KIND[k].color : "var(--muted)",
                border: `1px solid ${kind === k ? KIND[k].color : "var(--border2)"}` }}>
              {KIND[k].icon} {KIND[k].label}
            </button>
          ))}
        </div>
      </div>

      <div className="form-group" style={{ marginBottom: 12 }}>
        <label htmlFor="calendario-1">Descrição</label>
        <input id="calendario-1" type="text" value={label} maxLength={80} autoFocus
          onChange={e => { setLabel(e.target.value); setErr(""); }}
          onKeyDown={e => e.key === "Enter" && save()}
          placeholder="Ex.: Independência · Jogo do Brasil · Dedetização" />
      </div>

      <div className="form-group" style={{ marginBottom: 14 }}>
        <label id="grp-calendario-4">Abatimento</label>
        <div role="group" aria-labelledby="grp-calendario-4" style={{ display: "flex", gap: 8, marginBottom: partial ? 8 : 0 }}>
          <button onClick={() => setPartial(false)}
            style={{ flex: 1, padding: 9, borderRadius: "var(--radius)", cursor: "pointer", fontSize: 12.5, fontWeight: 600, fontFamily: "var(--font)",
              background: !partial ? "rgba(37,99,235,0.10)" : "var(--surface2)",
              color: !partial ? "#2563eb" : "var(--muted)",
              border: `1px solid ${!partial ? "#2563eb" : "var(--border2)"}` }}>Dia inteiro</button>
          <button onClick={() => setPartial(true)}
            style={{ flex: 1, padding: 9, borderRadius: "var(--radius)", cursor: "pointer", fontSize: 12.5, fontWeight: 600, fontFamily: "var(--font)",
              background: partial ? "rgba(37,99,235,0.10)" : "var(--surface2)",
              color: partial ? "#2563eb" : "var(--muted)",
              border: `1px solid ${partial ? "#2563eb" : "var(--border2)"}` }}>Parcial</button>
        </div>
        {partial && (
          <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <input type="number" min={0} max={12} value={hours} onChange={e => setHours(e.target.value)} style={{ width: 76 }} />
            <span style={{ fontSize: 13, color: "var(--muted)" }}>h</span>
            <input type="number" min={0} max={59} value={mins} onChange={e => setMins(e.target.value)} style={{ width: 76 }} />
            <span style={{ fontSize: 13, color: "var(--muted)" }}>min de dispensa</span>
          </div>
        )}
      </div>

      {err && <div role="alert" className="alert alert-error" style={{ marginBottom: 10 }}>{err}</div>}

      <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
        <div>{existing && <button className="btn btn-danger" onClick={remove} disabled={saving}>Remover</button>}</div>
        <div style={{ display: "flex", gap: 10 }}>
          <button className="btn btn-secondary" onClick={onClose}>Cancelar</button>
          <button className="btn btn-primary" onClick={save} disabled={saving}>{saving ? "Salvando…" : "Salvar"}</button>
        </div>
      </div>
    </Modal>
  );
}

/* ─── Modal: marcar escala (um dia ou vários sábados de uma vez) ─── */
function ShiftModal({ employees, onClose, onSaved }: {
  employees: Employee[]; onClose: () => void; onSaved: (msg: string) => void;
}) {
  const today = new Date().toISOString().slice(0, 10);
  const [employeeId, setEmployeeId] = useState<number | "">("");
  const [mode, setMode] = useState<"dia" | "periodo">("dia");
  const [date, setDate] = useState(today);
  const [start, setStart] = useState(today);
  const [end, setEnd] = useState(today);
  const [onlySaturdays, setOnlySaturdays] = useState(true);
  const [note, setNote] = useState("");
  const [err, setErr] = useState("");
  const [saving, setSaving] = useState(false);

  // Datas que serão marcadas
  const dates = (() => {
    if (mode === "dia") return date ? [date] : [];
    const out: string[] = [];
    const a = new Date(start + "T12:00");
    const b = new Date(end + "T12:00");
    if (isNaN(a.getTime()) || isNaN(b.getTime()) || b < a) return out;
    for (const d = new Date(a); d <= b; d.setDate(d.getDate() + 1)) {
      if (onlySaturdays && d.getDay() !== 6) continue;
      out.push(d.toISOString().slice(0, 10));
      if (out.length > 200) break;
    }
    return out;
  })();

  const save = async () => {
    setErr("");
    if (employeeId === "") { setErr("Selecione o colaborador."); return; }
    if (dates.length === 0) { setErr("Nenhuma data no período selecionado."); return; }
    setSaving(true);
    try {
      const r = await api.addShifts({ employee_id: Number(employeeId), dates,
        ...(note.trim() ? { note: note.trim() } : {}) });
      const nome = employees.find(e => e.id === Number(employeeId))?.name ?? "Colaborador";
      onSaved(r.added > 0
        ? `${r.added} dia(s) de escala marcados para ${nome}.`
        : `Nenhuma data nova (já estavam marcadas).`);
      onClose();
    } catch (e) { setErr(e instanceof Error ? e.message : "Erro."); }
    finally { setSaving(false); }
  };

  return (
    <Modal title="📋 Marcar escala" onClose={onClose} maxWidth={440}>
      <div style={{ fontSize: 12, color: "var(--muted)", marginBottom: 16, lineHeight: 1.5 }}>
        Dia escalado conta como <strong>jornada normal</strong>: desde 04/11/2026 o plantão de sábado vale
        <strong> 8h24</strong> e deve ser compensado com <strong>folga compensatória</strong> na sexta da semana
        seguinte (use o botão “🔁 Folga compensatória”). Antes dessa data, sábado escalado = 4h.
        Sem escala, o sábado trabalhado vira <strong>extra 50%</strong> (a dobra de 100% é exclusiva
        de domingo e feriado não facultativo).
      </div>

      <div className="form-group" style={{ marginBottom: 12 }}>
        <label htmlFor="calendario-2">Colaborador *</label>
        <select id="calendario-2" value={employeeId} onChange={e => { setEmployeeId(e.target.value === "" ? "" : Number(e.target.value)); setErr(""); }}>
          <option value="">— selecione —</option>
          {employees.map(e => <option key={e.id} value={e.id}>{e.name}</option>)}
        </select>
      </div>

      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        {(["dia", "periodo"] as const).map(m => (
          <button key={m} onClick={() => { setMode(m); setErr(""); }}
            style={{ flex: 1, padding: "9px 8px", borderRadius: "var(--radius)", cursor: "pointer", fontSize: 12.5,
              fontWeight: 600, fontFamily: "var(--font)",
              background: mode === m ? "rgba(124,58,237,0.10)" : "var(--surface2)",
              color: mode === m ? "#7c3aed" : "var(--muted)",
              border: `1px solid ${mode === m ? "#7c3aed" : "var(--border2)"}` }}>
            {m === "dia" ? "Um dia" : "Período"}
          </button>
        ))}
      </div>

      {mode === "dia" ? (
        <div className="form-group" style={{ marginBottom: 12 }}>
          <label htmlFor="calendario-3">Data da escala</label>
          <input id="calendario-3" type="date" value={date} onChange={e => { setDate(e.target.value); setErr(""); }} />
        </div>
      ) : (
        <>
          <div className="form-grid" style={{ marginBottom: 10 }}>
            <div className="form-group">
              <label htmlFor="calendario-4">De</label>
              <input id="calendario-4" type="date" value={start} onChange={e => { setStart(e.target.value); setErr(""); }} />
            </div>
            <div className="form-group">
              <label htmlFor="calendario-5">Até</label>
              <input id="calendario-5" type="date" value={end} min={start} onChange={e => { setEnd(e.target.value); setErr(""); }} />
            </div>
          </div>
          <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12.5,
            color: "var(--muted)", cursor: "pointer", marginBottom: 12 }}>
            <input type="checkbox" checked={onlySaturdays} style={{ width: "auto", margin: 0 }}
              onChange={e => setOnlySaturdays(e.target.checked)} />
            Somente os sábados do período
          </label>
        </>
      )}

      <div className="form-group" style={{ marginBottom: 14 }}>
        <label htmlFor="calendario-6">Observação (opcional)</label>
        <input id="calendario-6" type="text" maxLength={120} value={note} onChange={e => setNote(e.target.value)}
          placeholder="Ex.: Escala de sábado — equipe A" />
      </div>

      {dates.length > 0 && (
        <div style={{ fontSize: 12.5, color: "#7c3aed", marginBottom: 12, fontWeight: 600 }}>
          ✓ {dates.length} dia(s) serão marcados
        </div>
      )}
      {err && <div role="alert" className="alert alert-error" style={{ marginBottom: 12 }}>{err}</div>}

      <div style={{ display: "flex", gap: 10, justifyContent: "flex-end" }}>
        <button className="btn btn-secondary" onClick={onClose}>Cancelar</button>
        <button className="btn btn-primary" onClick={save} disabled={saving}>
          {saving ? "Salvando…" : "Marcar escala"}
        </button>
      </div>
    </Modal>
  );
}
