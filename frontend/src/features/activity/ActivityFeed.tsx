import { useMemo, useState } from "react";
import type { ActivityLog } from "../../types";

/** Ícone + cor por ação (categorias visuais da auditoria). */
const META: Record<string, { icon: string; color: string }> = {
  ponto_entrada:         { icon: "→", color: "var(--success)" },
  ponto_intervalo:       { icon: "⏸", color: "var(--info)" },
  ponto_saida:           { icon: "←", color: "var(--danger-text)" },
  lancamento_retroativo: { icon: "＋", color: "var(--warn)" },
  solicitacao_edicao:    { icon: "✎", color: "var(--warn)" },
  solicitacao_exclusao:  { icon: "🗑", color: "var(--warn)" },
  edicao:                { icon: "✎", color: "var(--info)" },
  aprovacao:             { icon: "✓", color: "var(--success)" },
  reprovacao:            { icon: "✕", color: "var(--danger-text)" },
  exclusao_aprovada:     { icon: "🗑", color: "var(--danger-text)" },
  exclusao_reprovada:    { icon: "↩", color: "var(--muted)" },
  exclusao:              { icon: "🗑", color: "var(--danger-text)" },
  observacao:            { icon: "📝", color: "var(--muted)" },
  anexo_add:             { icon: "📎", color: "var(--info)" },
  anexo_remove:          { icon: "📎", color: "var(--danger-text)" },
  senha_alterada:        { icon: "🔑", color: "var(--accent2)" },
  senha_admin_alterada:  { icon: "🔑", color: "var(--accent2)" },
  foto_alterada:         { icon: "📷", color: "var(--info)" },
  foto_removida:         { icon: "📷", color: "var(--danger-text)" },
  colaborador_criado:    { icon: "👤", color: "var(--success)" },
  colaborador_renomeado: { icon: "👤", color: "var(--info)" },
  colaborador_excluido:  { icon: "👤", color: "var(--danger-text)" },
  jornada_alterada:      { icon: "⚙", color: "var(--info)" },
  config_alterada:       { icon: "⚙", color: "var(--info)" },
};
const FALLBACK = { icon: "•", color: "var(--muted)" };

function fmtWhen(iso: string): string {
  // 'YYYY-MM-DDTHH:MM:SS' → 'DD/MM • HH:MM'
  const [d, t] = iso.split("T");
  const [, mo, day] = d.split("-");
  return `${day}/${mo} • ${(t ?? "").slice(0, 5)}`;
}

interface Props {
  entries: ActivityLog[];
  loading?: boolean;
  showFilter?: boolean;
  emptyText?: string;
}

export function ActivityFeed({ entries, loading, showFilter = false, emptyText = "Nenhuma atividade no período." }: Props) {
  const [q, setQ] = useState("");

  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase();
    if (!s) return entries;
    return entries.filter(e =>
      e.description.toLowerCase().includes(s) ||
      e.actor_name.toLowerCase().includes(s) ||
      e.action.toLowerCase().includes(s));
  }, [entries, q]);

  if (loading) return <p style={{ color: "var(--muted)", padding: 20 }}>Carregando…</p>;

  return (
    <div>
      {showFilter && (
        <div className="activity-filter">
          <input
            type="text"
            aria-label="Filtrar por nome, ação ou descrição"
            placeholder="🔍 Filtrar por nome, ação ou descrição…"
            value={q}
            onChange={e => setQ(e.target.value)}
          />
          <span className="activity-count">{filtered.length} evento{filtered.length === 1 ? "" : "s"}</span>
        </div>
      )}

      {filtered.length === 0 ? (
        <div className="card"><p style={{ color: "var(--muted)", margin: 0 }}>{emptyText}</p></div>
      ) : (
        <ul className="activity-feed">
          {filtered.map(e => {
            const m = META[e.action] ?? FALLBACK;
            return (
              <li key={e.id} className="activity-item">
                <span className="activity-dot" aria-hidden="true" style={{ background: `color-mix(in srgb, ${m.color} 10%, transparent)`, color: m.color }}>{m.icon}</span>
                <div className="activity-body">
                  <div className="activity-desc">{e.description}</div>
                  <div className="activity-meta">
                    <span className={`activity-actor ${e.actor_type}`}>{e.actor_name}</span>
                    <span className="activity-sep">·</span>
                    <span>{fmtWhen(e.created_at)}</span>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
