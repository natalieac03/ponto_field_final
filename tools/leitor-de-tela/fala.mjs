// Leitura do log de depuração do NVDA: extrai o que ele falou (sem som, a voz é "silence").
import fs from "node:fs";

export function tamanhoLog(arquivo) {
  try { return fs.statSync(arquivo).size; } catch { return 0; }
}

// Texto do log a partir de um deslocamento em bytes.
export function lerDesde(arquivo, desde) {
  const buf = fs.readFileSync(arquivo);
  return buf.subarray(desde).toString("utf8");
}

// O log do NVDA tem blocos que começam em "NIVEL - modulo (hora) - thread:".
// A fala sai como "Speaking [ ... ]" (lista no formato Python).
export function extrairFalas(texto) {
  const blocos = texto.split(/\r?\n(?=[A-Z]+ - )/);
  const falas = [];
  for (const bloco of blocos) {
    if (!/speech\.speech\.speak|speech\.speak/.test(bloco.split(/\r?\n/)[0] ?? "")) continue;
    const corpo = bloco.split(/\r?\n/).slice(1).join(" ");
    if (!corpo.startsWith("Speaking [")) continue;
    const itens = [];
    const re = /'((?:[^'\\]|\\.)*)'|"((?:[^"\\]|\\.)*)"/g;
    let m;
    while ((m = re.exec(corpo))) {
      const t = (m[1] ?? m[2]).replace(/\\'/g, "'").replace(/\\"/g, '"').replace(/\\u([0-9a-f]{4})/gi, (_, h) => String.fromCharCode(parseInt(h, 16)));
      // descarta o idioma de comandos como LangChangeCommand ('pt_BR')
      if (/^[a-z]{2}(_[A-Z]{2})?$/.test(t)) continue;
      if (t.trim()) itens.push(t.trim());
    }
    if (itens.length) falas.push(itens.join(" "));
  }
  return falas;
}
