// Teste de leitor de tela real: NVDA portátil lendo o sistema aberto num Edge controlado por Playwright.
// Roda só na máquina do desenvolvedor. Leia o README.md antes.
import { chromium } from "playwright-core";
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { tamanhoLog, lerDesde, extrairFalas } from "./fala.mjs";

const NVDA_DIR = process.env.NVDA_DIR;
const URL_APP = process.env.PONTO_URL ?? "http://localhost:5173";
const USUARIO = process.env.HARNESS_USER;
const SENHA = process.env.HARNESS_PASS;
const ESPERA_FALA_MS = Number(process.env.ESPERA_FALA_MS ?? 1500);

function abortar(msg) { console.error(`\nERRO: ${msg}\n`); process.exit(2); }

if (process.platform !== "win32") abortar("o harness usa NVDA e só roda no Windows.");
if (!NVDA_DIR || !fs.existsSync(path.join(NVDA_DIR, "nvda.exe"))) abortar("defina NVDA_DIR com a pasta do NVDA portátil (onde está o nvda.exe).");
if (!USUARIO || !SENHA) abortar("defina HARNESS_USER e HARNESS_PASS com um colaborador de TESTE do banco local (nunca de produção).");
if (/railway|neon|\.app\b|https:\/\/(?!localhost)/i.test(URL_APP)) abortar("PONTO_URL deve apontar para o sistema local, nunca para produção.");
try { await fetch(URL_APP); } catch { abortar(`sistema fora do ar em ${URL_APP}. Suba o backend e o frontend antes (veja o README).`); }
const nvdaAberto = spawnSync("tasklist", ["/FI", "IMAGENAME eq nvda.exe", "/FO", "CSV", "/NH"], { encoding: "utf8" }).stdout;
if (/nvda\.exe/i.test(nvdaAberto)) abortar("já existe um NVDA aberto. Feche-o para o teste usar o dele, sem voz.");

// Configuração temporária do NVDA: sem voz, em inglês (asserções estáveis), log de depuração.
const pastaTmp = fs.mkdtempSync(path.join(os.tmpdir(), "ponto-nvda-"));
const cfg = path.join(pastaTmp, "config");
fs.mkdirSync(cfg);
fs.writeFileSync(path.join(cfg, "nvda.ini"), `schemaVersion = 25
[general]
\tlanguage = en
\tloggingLevel = DEBUG
\tshowWelcomeDialogAtStartup = False
\tplayStartAndExitSounds = False
\taskToExit = False
[speech]
\tsynth = silence
[update]
\tautoCheck = False
\tallowUsageStats = False
\taskedAllowUsageStats = True
\tstartupNotification = False
`);
const LOG = path.join(pastaTmp, "nvda.log");

const nvda = spawn(path.join(NVDA_DIR, "nvda.exe"), ["-c", cfg, "-f", LOG, "-l", "10", "--minimal"], { stdio: "ignore", detached: false });
let browser;
function encerrar() {
  try { teclado?.kill(); } catch {}
  try { browser?.close(); } catch {}
  if (nvda.pid) spawnSync("taskkill", ["/PID", String(nvda.pid), "/T", "/F"], { stdio: "ignore" });
}
process.on("exit", encerrar);
process.on("SIGINT", () => { encerrar(); process.exit(130); });

// Espera o NVDA iniciar (o log passa a existir e crescer).
for (let i = 0; i < 60 && tamanhoLog(LOG) < 500; i++) await new Promise(r => setTimeout(r, 500));
if (tamanhoLog(LOG) < 500) abortar("o NVDA não iniciou (log vazio).");
await new Promise(r => setTimeout(r, 2500));

browser = await chromium.launch({ channel: "msedge", headless: false });
const page = await (await browser.newContext({ viewport: { width: 1280, height: 800 } })).newPage();
await page.goto(URL_APP);
await page.bringToFront();
// O Windows só entrega o foco a outro programa se ele for ativado pelo próprio sistema: ativa a janela pelo título.
const titulo = await page.title();
spawnSync("powershell", ["-NoProfile", "-Command", `(New-Object -ComObject WScript.Shell).AppActivate('${titulo.replace(/'/g, "''")}') | Out-Null`], { stdio: "ignore" });
await page.waitForTimeout(2000);

// Teclas reais do Windows (SendKeys) na janela ativa: só elas movem o foco de verdade e chegam ao NVDA.
// Um PowerShell fica aberto lendo as teclas da entrada padrão, para não pagar a partida a cada tecla.
const teclado = spawn("powershell", ["-NoProfile", "-Command",
  "Add-Type -AssemblyName System.Windows.Forms; while (($l = [Console]::In.ReadLine()) -ne $null) { [System.Windows.Forms.SendKeys]::SendWait($l) }"],
  { stdio: ["pipe", "ignore", "ignore"] });
const TECLAS = { "Tab": "{TAB}", "Shift+Tab": "+{TAB}", "Enter": "{ENTER}", "Escape": "{ESC}" };
const tecla = async nome => { teclado.stdin.write(`${TECLAS[nome]}\n`); await page.waitForTimeout(250); };
const resultados = [];
const dentroDoDialogo = () => page.evaluate(() => !!document.activeElement?.closest('[role="dialog"]'));

async function passo(id, descricao, acao, esperados = [], extra) {
  let desde = tamanhoLog(LOG);
  let erro = "";
  try { const o = await acao(); if (typeof o === "number") desde = o; } catch (e) { erro = `a ação falhou: ${String(e.message).split("\n")[0]}`; }
  await page.waitForTimeout(ESPERA_FALA_MS);
  const falas = extrairFalas(lerDesde(LOG, desde));
  const texto = falas.join(" | ");
  const faltou = esperados.filter(re => !re.test(texto)).map(String);
  let notas = [];
  if (extra) { try { notas = (await extra(texto)) ?? []; } catch (e) { notas = [`verificação extra falhou: ${e.message}`]; } }
  const ok = !erro && faltou.length === 0 && notas.length === 0;
  resultados.push({ id, descricao, ok, falas, faltou, erro, notas });
  console.log(`${ok ? "OK    " : "FALHOU"} ${id} ${descricao}`);
  if (!ok) {
    if (erro) console.log(`        ${erro}`);
    if (faltou.length) console.log(`        não foi lido: ${faltou.join(", ")}`);
    for (const n of notas) console.log(`        ${n}`);
    console.log(`        NVDA leu: ${texto || "(nada)"}`);
  }
  return ok;
}

// O foco precisa vir de teclas reais: foco por script (element.focus) não chega ao leitor de tela.
// Anda com Tab até o elemento cujo nome (aria-label, texto ou rótulo) contém o texto; devolve a posição do
// log antes do Tab final, para o passo avaliar só o que o NVDA falou ao chegar nele.
async function tabAte(texto) {
  const bate = () => page.evaluate(t => {
    const a = document.activeElement;
    if (!a || a === document.body) return false;
    const rot = a.id ? (document.querySelector(`label[for="${a.id}"]`)?.textContent ?? "") : "";
    return `${a.getAttribute("aria-label") ?? ""} ${a.innerText ?? ""} ${rot}`.includes(t);
  }, texto);
  if (await bate()) { await tecla("Shift+Tab"); await page.waitForTimeout(400); }
  for (let i = 0; i < 80; i++) {
    const desde = tamanhoLog(LOG);
    await tecla("Tab");
    await page.waitForTimeout(500);
    if (await bate()) return desde;
  }
  throw new Error(`o Tab não chegou em "${texto}"`);
}

// Cada Tab dentro de um diálogo: o foco não pode sair e o NVDA precisa falar algo.
async function percorrerDialogo(idBase, nome, rotulosEsperados, voltas) {
  const lidos = [];
  let escapou = false, mudo = 0;
  for (let i = 0; i < voltas; i++) {
    const desde = tamanhoLog(LOG);
    await tecla("Tab");
    await page.waitForTimeout(ESPERA_FALA_MS / 2);
    if (!(await dentroDoDialogo())) escapou = true;
    const t = extrairFalas(lerDesde(LOG, desde)).join(" | ");
    if (!t) mudo++;
    lidos.push(t);
  }
  const todo = lidos.join(" | ");
  const faltou = rotulosEsperados.filter(re => !re.test(todo)).map(String);
  const ok = !escapou && mudo === 0 && faltou.length === 0;
  resultados.push({ id: idBase, descricao: `Tab em "${nome}": foco não escapa e cada campo é lido`, ok, falas: lidos, faltou, erro: "", notas: [escapou ? "o foco saiu do diálogo" : "", mudo ? `${mudo} Tab(s) sem fala` : ""].filter(Boolean) });
  console.log(`${ok ? "OK    " : "FALHOU"} ${idBase} Tab em "${nome}": foco não escapa e cada campo é lido`);
  if (!ok) { if (escapou) console.log("        o foco saiu do diálogo"); if (mudo) console.log(`        ${mudo} Tab(s) sem fala`); if (faltou.length) console.log(`        não foi lido: ${faltou.join(", ")}`); console.log(`        NVDA leu: ${todo}`); }
}

// ---------- Cenários ----------
const botaoColab = page.getByRole("button", { name: /Colaborador/ });
const ouviu = await passo("0.1", "sanidade: o NVDA lê o navegador (botão Colaborador)", () => tabAte("Colaborador"), [/Colaborador/i, /button/i]);
if (!ouviu) {
  if (process.env.MANTER_LOG) console.log(`Log do NVDA mantido em ${LOG}`);
  console.log("\nO NVDA não leu o navegador: sem isso o teste não vale. Confira se a janela do Edge está em primeiro plano e sem outro programa tomando o foco.");
  resultados.push({ id: "0", descricao: "abortado", ok: false, falas: [], faltou: [], erro: "NVDA não ouviu o navegador", notas: [] });
} else {
  await passo("1.1", "tela inicial: Administrador anunciado como botão", () => tabAte("Administrador"), [/Administrador/i, /button/i]);
  await botaoColab.click();
  await page.getByRole("button", { name: USUARIO, exact: false }).first().click();
  const campoSenha = page.getByLabel("Senha", { exact: true });
  await passo("1.2", "campo de senha anunciado como Senha", () => tabAte("Senha"), [/Senha/i, /edit/i]);
  await campoSenha.fill(SENHA);
  const desdeLogin = tamanhoLog(LOG);
  await tecla("Enter");
  await page.getByRole("button", { name: "Menu do perfil" }).waitFor({ timeout: 15000 });
  await page.waitForTimeout(3000);

  // Janela de pendências abre sozinha ao entrar (só se o colaborador de teste tiver pendência).
  const pend = page.getByRole("dialog", { name: /Pendências/ });
  if (await pend.count()) {
    const falaLogin = extrairFalas(lerDesde(LOG, desdeLogin)).join(" | ");
    const nomeOk = /Pendências no seu ponto/i.test(falaLogin) && /dialog/i.test(falaLogin);
    resultados.push({ id: "2.1", descricao: "Pendências no seu ponto: anunciado como diálogo com o nome", ok: nomeOk, falas: [falaLogin], faltou: nomeOk ? [] : ["Pendências no seu ponto + dialog"], erro: "", notas: [] });
    console.log(`${nomeOk ? "OK    " : "FALHOU"} 2.1 Pendências no seu ponto: anunciado como diálogo com o nome${nomeOk ? "" : `\n        NVDA leu: ${falaLogin || "(nada)"}`}`);
    await percorrerDialogo("2.2", "Pendências no seu ponto", [], 8);
    await passo("2.3", "Esc fecha as Pendências", () => tecla("Escape"), [], async () => (await pend.count()) ? ["o diálogo continuou aberto"] : []);
  } else {
    console.log("INFO   2.x Pendências: o colaborador de teste não tem pendência, cenário pulado.");
  }

  await passo("1.5", "aba atual anuncia a página atual", () => tabAte("Bater Ponto"), [/Bater Ponto/i, /current/i]);

  const menu = page.getByRole("button", { name: "Menu do perfil" });
  async function viaMenu(idBase, itemRe, textoItem, nomeDialogo, rotulos, voltas) {
    await menu.click();
    const item = page.getByRole("button", { name: itemRe });
    await item.waitFor();
    await passo(`${idBase}.1`, `${nomeDialogo}: abre anunciado como diálogo com o nome`, async () => { await tabAte(textoItem); const o = tamanhoLog(LOG); await tecla("Enter"); return o; },
      [new RegExp(nomeDialogo, "i"), /dialog/i], async () => (await dentroDoDialogo()) ? [] : ["o foco não foi para dentro do diálogo"]);
    await percorrerDialogo(`${idBase}.2`, nomeDialogo, rotulos, voltas);
    await passo(`${idBase}.3`, `${nomeDialogo}: Esc fecha e o NVDA anuncia o botão do menu (foco devolvido)`, () => tecla("Escape"), [/Menu do perfil/i],
      async () => (await page.getByRole("dialog", { name: nomeDialogo }).count()) ? ["o diálogo continuou aberto"] : []);
  }
  await viaMenu("3", /Alterar senha/, "Alterar senha", "Alterar senha", [/Fechar/i, /Senha atual/i, /Nova senha/i, /Confirme a nova senha/i, /Cancelar/i], 6);
  await viaMenu("4", /Gerenciar perfil/, "Gerenciar perfil", "Meu perfil", [], 8);
}

// ---------- Relatório ----------
const total = resultados.length, falhas = resultados.filter(r => !r.ok).length;
const dir = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\//, "")), "saida");
fs.mkdirSync(dir, { recursive: true });
const arq = path.join(dir, `relatorio-${new Date().toISOString().replace(/[:.]/g, "-")}.md`);
fs.writeFileSync(arq, [
  `# Teste de leitor de tela (NVDA + Edge)`, ``,
  `Sistema: ${URL_APP} | passos: ${total} | falhas: ${falhas}`, ``,
  ...resultados.flatMap(r => [`## ${r.ok ? "OK" : "FALHOU"} ${r.id} ${r.descricao}`, ...(r.faltou.length ? [`- Não foi lido: ${r.faltou.join(", ")}`] : []), ...r.notas.map(n => `- ${n}`), ...(r.erro ? [`- ${r.erro}`] : []), `- NVDA leu: ${r.falas.join(" | ") || "(nada)"}`, ``]),
].join("\n"), "utf8");
console.log(`\n${total - falhas}/${total} passos OK. Relatório (com a fala do NVDA): ${arq}`);
encerrar();
if (process.env.MANTER_LOG) console.log(`Log do NVDA mantido em ${LOG}`); else fs.rmSync(pastaTmp, { recursive: true, force: true });
process.exit(falhas ? 1 : 0);
