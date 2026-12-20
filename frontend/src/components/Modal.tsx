import { useId, useRef, type ReactNode } from "react";
import { useDialogFocus } from "./useDialogFocus";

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

  useDialogFocus(cardRef, onClose);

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
