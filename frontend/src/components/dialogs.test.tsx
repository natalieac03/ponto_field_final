import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { Modal } from "./Modal";
import { DialogFrame } from "./DialogFrame";
import { Alert } from "./Alert";

function Host({ frame = false }: { frame?: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button onClick={() => setOpen(true)}>Abrir</button>
      {open && (frame ? (
        <DialogFrame label="Meu diálogo" onClose={() => setOpen(false)}>
          <input aria-label="Campo" />
          <button>Salvar</button>
        </DialogFrame>
      ) : (
        <Modal title="Meu diálogo" onClose={() => setOpen(false)}>
          <input aria-label="Campo" />
          <button>Salvar</button>
        </Modal>
      ))}
    </>
  );
}

describe.each([["Modal", false], ["DialogFrame", true]])("%s", (_nome, frame) => {
  it("abre como diálogo nomeado e leva o foco para dentro", async () => {
    const user = userEvent.setup();
    render(<Host frame={frame} />);
    await user.click(screen.getByText("Abrir"));
    const dialog = screen.getByRole("dialog", { name: "Meu diálogo" });
    expect(dialog.contains(document.activeElement)).toBe(true);
  });

  it("Esc fecha e devolve o foco ao botão de origem", async () => {
    const user = userEvent.setup();
    render(<Host frame={frame} />);
    const abrir = screen.getByText("Abrir");
    await user.click(abrir);
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(abrir);
  });

  it("Tab e Shift+Tab circulam dentro do diálogo", async () => {
    const user = userEvent.setup();
    render(<Host frame={frame} />);
    await user.click(screen.getByText("Abrir"));
    const dialog = screen.getByRole("dialog");
    for (let i = 0; i < 6; i++) {
      await user.tab();
      expect(dialog.contains(document.activeElement)).toBe(true);
    }
    for (let i = 0; i < 6; i++) {
      await user.tab({ shift: true });
      expect(dialog.contains(document.activeElement)).toBe(true);
    }
  });
});

describe("Alert", () => {
  it("erro usa role alert e sucesso usa role status", () => {
    const { rerender } = render(<Alert message="Falhou" type="error" />);
    expect(screen.getByRole("alert").textContent).toBe("Falhou");
    rerender(<Alert message="Salvo" type="success" />);
    expect(screen.getByRole("status").textContent).toBe("Salvo");
  });

  it("sem mensagem não renderiza nada", () => {
    const { container } = render(<Alert message={null} type="error" />);
    expect(container.innerHTML).toBe("");
  });
});

it("onClose é chamado ao clicar no fundo", async () => {
  const user = userEvent.setup();
  const onClose = vi.fn();
  render(<Modal title="X" onClose={onClose}><button>ok</button></Modal>);
  await user.click(document.querySelector(".modal-overlay")!);
  expect(onClose).toHaveBeenCalled();
});
