import { useRef, type CSSProperties, type ReactNode } from "react";
import { useDialogFocus } from "./useDialogFocus";

interface Props {
  label: string;
  onClose: () => void;
  /** Classe do card (ex.: "profile-modal"). */
  cardClassName?: string;
  /** Estilo do card quando não há classe própria. */
  cardStyle?: CSSProperties;
  children: ReactNode;
}

/** Overlay + card com semântica de diálogo (role, foco, Esc, trava de Tab) para modais
 * com visual próprio que não usam o `Modal` padrão. */
export function DialogFrame({ label, onClose, cardClassName, cardStyle, children }: Props) {
  const cardRef = useRef<HTMLDivElement | null>(null);
  useDialogFocus(cardRef, onClose);
  return (
    <div
      style={{
        position: "fixed", inset: 0, background: "rgba(11, 21, 38, 0.55)",
        display: "flex", alignItems: "center", justifyContent: "center",
        zIndex: 1000, padding: 16,
      }}
      onClick={onClose}
    >
      <div ref={cardRef} tabIndex={-1} role="dialog" aria-modal="true" aria-label={label}
        className={cardClassName} style={{ outline: "none", ...cardStyle }} onClick={e => e.stopPropagation()}>
        {children}
      </div>
    </div>
  );
}
