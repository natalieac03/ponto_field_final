# Teste de leitor de tela (NVDA + Edge)

Abre o sistema local no Edge, liga o NVDA e confere **o que o leitor de tela fala** em cada passo (entrada,
campos de senha, abas, janelas "Pendências", "Alterar senha" e "Meu perfil"). Cobre o que o vitest e a árvore de
acessibilidade não provam. Complementa o roteiro manual `docs/qa/2026-12-19-roteiro-leitor-de-tela-teams.txt`.

**Roda só na máquina do desenvolvedor, no Windows. Não entra no CI.** Durante o teste (cerca de 1 minuto) o script
usa o teclado e o foco do computador: não mexa no mouse nem no teclado até ele terminar.

## Como funciona
- O NVDA portátil sobe com configuração temporária: sem voz (`synth = silence`), em inglês (para as verificações
  serem estáveis) e com log de depuração. O que ele "falaria" é lido do log.
- O Edge é aberto pelo Playwright (`playwright-core`, sem baixar navegador) só para abrir a página, clicar e ler o DOM.
- As teclas (Tab, Shift+Tab, Enter, Esc) vão como teclas reais do Windows (`SendKeys`), porque foco movido por
  script ou pelo protocolo do Playwright não chega ao leitor de tela.
- O relatório fica em `saida/` (ignorada pelo git) com a fala do NVDA de cada passo.

## Preparo (uma vez)
1. NVDA portátil: baixe o instalador oficial em nvaccess.org, confira o hash publicado e rode-o com
   `--create-portable-silent --portable-path=<pasta>` (não precisa de administrador).
2. `npm install --ignore-scripts` dentro desta pasta.
3. Um colaborador **de teste** no banco local (SQLite padrão, nunca a produção) que tenha pendência no ponto, para
   o cenário das Pendências também rodar. Sem pendência, esse cenário é pulado.

## Rodar
Suba o backend (`APP_ENV=development`, porta 8000) e o frontend (`npm run dev`, porta 5173); depois:

```powershell
$env:NVDA_DIR = "C:\caminho\do\nvda_portatil"
$env:HARNESS_USER = "Nome do colaborador de teste"
$env:HARNESS_PASS = "senha do colaborador de teste"
npm start
```

Variáveis opcionais: `PONTO_URL` (padrão `http://localhost:5173`; endereços de produção são recusados),
`ESPERA_FALA_MS` (padrão 1500; aumente em máquina lenta), `MANTER_LOG=1` (mantém o log do NVDA para investigar).
Código de saída 0 = todos os passos OK; 1 = algum passo falhou; 2 = preparo incorreto.

## O que confere
| Passo | Verificação |
|---|---|
| 0.1 | O NVDA lê o navegador (sanidade; sem isso o teste para) |
| 1.1, 1.2, 1.5 | Botões da tela inicial, campo "Senha" e aba atual ("current page") |
| 2.1 a 2.3 | Pendências no seu ponto: anunciado como diálogo com o nome, Tab não sai da janela, Esc fecha |
| 3.1 a 3.3 | Alterar senha: diálogo com nome, cada campo lido com o rótulo certo, Esc devolve o foco ao menu |
| 4.1 a 4.3 | Meu perfil: o mesmo |

Verificado (20/12/2026): 13 de 13 passos OK; removendo `role="dialog"` e o nome do `DialogFrame`, 6 passos falham.

## Limites
- Não testa TalkBack nem VoiceOver, nem o Narrador do Windows.
- Não substitui ouvir o leitor com voz: a fala é conferida pelo texto do log.
- Não cobre ainda o painel do administrador nem os formulários de registro.
