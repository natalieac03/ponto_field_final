import { useEffect, useId, useRef, type ReactNode } from "react";

interface Props {
  title?: ReactNode;
  onClose: () => void;
  children: ReactNode;
  /** Largura máxima do card (px). Padrão 480. */
  maxWidth?: number;
}

/** Shell de modal reutilizável: overlay (fecha no backdrop / Esc) + card centralizado.
 * Evita a duplicação do mesmo overlay inline em cada modal do app. */
export function Modal({ title, onClose, children, maxWidth = 480 }: Props) {
  const titleId = useId();
  const cardRef = useRef<HTMLDivElement | null>(null);

  // Foco: entra no diálogo ao abrir e volta ao botão de origem ao fechar.
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const card = cardRef.current;
    const first = card?.querySelector<HTMLElement>("input:not([type=hidden]), select, textarea, button:not(.modal-close)");
    (first ?? card)?.focus();
    return () => { previous?.focus?.(); };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") { onClose(); return; }
      if (e.key !== "Tab") return;
      // Trava de foco: Tab e Shift+Tab circulam dentro do diálogo.
      const items = Array.from(cardRef.current?.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      ) ?? []).filter(el => el.offsetParent !== null);
      if (items.length === 0) { e.preventDefault(); return; }
      const first = items[0], last = items[items.length - 1];
      const active = document.activeElement;
      if (e.shiftKey && (active === first || active === cardRef.current)) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && active === last) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div ref={cardRef} tabIndex={-1} className="modal-card" style={{ maxWidth }} onClick={e => e.stopPropagation()} role="dialog" aria-modal="true" aria-labelledby={title !== undefined ? titleId : undefined}>
        {title !== undefined && (
          <div className="modal-head">
            <span id={titleId}>{title}</span>
            <button className="modal-close" onClick={onClose} aria-label="Fechar">✕</button>
          </div>
        )}
        {children}
      </div>
    </div>
  );
}
