import { describe, expect, it } from "vitest";
import css from "./index.css?raw";

// Garante que os tokens de cor de texto continuam com contraste AA (4,5:1) nos dois temas.

function bloco(seletor: string): Record<string, string> {
  const i = css.indexOf(seletor);
  const corpo = css.slice(css.indexOf("{", i) + 1, css.indexOf("}", i));
  return Object.fromEntries([...corpo.matchAll(/(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b/g)].map(m => [m[1], m[2]]));
}

const lum = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(c => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const razao = (a: string, b: string) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
};

const TEXTOS = ["--text", "--muted", "--accent", "--success", "--info", "--danger-text", "--warn"];

describe.each([[":root {", "claro"], [':root[data-theme="dark"]', "escuro"]])("tema %s", (seletor, nome) => {
  const t = bloco(seletor);
  it.each(TEXTOS)(`${nome}: %s tem 4,5:1 sobre --surface`, token => {
    expect(t[token], `${token} ausente no tema ${nome}`).toBeTruthy();
    expect(razao(t[token], t["--surface"])).toBeGreaterThanOrEqual(4.5);
  });
});
