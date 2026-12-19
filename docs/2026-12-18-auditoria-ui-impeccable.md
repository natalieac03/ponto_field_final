# Auditoria de UI do Ponto Field (Impeccable)

Data: 18/12/2026 · Branch `impeccable/auditoria-ui` · Modo: Operate (app de tarefa; celular para o colaborador, desktop para o gestor) · Padrão de referência: WCAG 2.2 AA (sem padrão formal definido).

## Atualização: passada renderizada com backend local (18/12/2026, 19:00)

Com OK do Marcos, subi o backend em SQLite vazio (`che.db`, ignorado pelo git) e o front, criei dois colaboradores fictícios ("Teste Um", "Teste Dois") e testei o portal do colaborador a 375 px nos dois temas. Dados reais não foram usados. O que isso confirmou ou mudou:
- **Detector na Landing (sem sessão), 1280x800 e 390x844:** 0 achados.
- **P1.3 confirmado em tela:** ao tocar em Entrar, o aviso "Entrada registrada às 18:58 ✓" é `alert alert-success` sem `role` e sem `aria-live`.
- **P1.2 confirmado em tela:** o campo "Observação" é exposto pelo placeholder, não pelo rótulo (o `<label>` aparece como elemento separado).
- **P1.1 medido:** a sessão carregou `desenho_claro.png` 2.324 KB, `breakout_claro.png` 2.063 KB, `logo_claro.png` 2.047 KB (três vezes em requisições), `ICON_ADM_claro.png` 1.351 KB, `breakin_claro.png` 1.219 KB e `ICON_claro.png` 1.196 KB. Em contraste, `clockin_claro.png` e `clockout_claro.png` têm 68 e 70 KB: dá para chegar nesse tamanho nos outros.
- **P1.4 ampliado (novo, medido no tema claro):** o botão ativo "Iniciar Intervalo" usa `#4a9eff` fixo (`EmployeePortal.tsx:738` e `:749`, também "Fim do Intervalo") sobre fundo azul claro: cerca de 2,4:1 em texto de 16 px. É o botão principal da tela de ponto no celular.
- **P2.1 confirmado no portal do colaborador:** abas com 35 px de altura e seletor de tema com 26x26 px.
- **P2.3 no portal:** o único texto abaixo de 12 px medido são as legendas de 11 px dos botões de ponto (passam o piso de 11 px).
- Sem overflow horizontal a 375 px no portal. Não foram abertas as abas Meu Espelho, Registros, Atividades e Calendário, nem as telas do administrador com dados.

## O que foi e o que não foi verificado (primeira passada)

- **Renderizado:** detector `impeccable detect` na URL `http://localhost:5173` (1280x800 e 390x844), sem achados; medição por JavaScript a 375px (tamanho de alvo, overflow, texto pequeno). Dados reais não foram usados: o backend não está no ar, então as telas abriram vazias.
- **Leitura de código (não renderizado):** tudo o mais, incluindo `EmployeePortal` (bater ponto), calendário, modais e os dois temas. Os achados abaixo marcados "código" precisam de conferência visual com dados antes de corrigir.
- A aba do painel mostrava o shell do administrador (há sessão salva nela); o navegador do detector não tem essa sessão, então o "0 achados" vale só para a tela sem sessão. "Sem overflow a 375px" vale só para o shell vazio. As notas de Responsivo e Tema são provisórias.
- Contraste foi calculado por script (WCAG) sobre os tokens de `index.css`, nos dois temas; não foi medido em tela com dados.
- O detector só vê o que o navegador renderiza sem login e sem API. Por isso "0 achados" no detector não vale como aprovação das telas internas.
- O verificador por regex sobre `frontend/src` (49 arquivos) também deu 0 achados, mas ele não roda as regras de contraste e texto pequeno.
- Nada foi alterado no código do app. `audit-storage write` não foi rodado (relatório fica só neste arquivo).

## Nota de saúde

| # | Dimensão | Nota | Achado principal |
|---|----------|:----:|------------------|
| 1 | Acessibilidade | 2 | Contraste do tema claro falha (verde e azul-info); rótulos sem vínculo; mensagens sem `aria-live` |
| 2 | Desempenho | 1 | PNGs de 1 a 2,4 MB cada e bundle JS único de 1,8 MB |
| 3 | Tema (provisória) | 2 | Tokens e tema escuro existem; badges fixos falham no escuro; cores fixas em vários TSX |
| 4 | Responsivo (provisória) | 3 | Sem overflow a 375px; alvos de toque pequenos (26 e 35 px) |
| 5 | Integridade de implementação | 3 | Sistema coerente (tokens, Modal, Alert); estilos inline duplicados |
| | **Total** | **11/20** | Aceitável: trabalho relevante em desempenho, contraste e acessibilidade |

## Fase 2: correções P1 aplicadas (19/12/2026)

- **P1.1:** 8 PNGs reduzidos (logo e imagem da Landing a 2x, ícones a 384 px), mesmo nome e formato: 12,8 MB para 0,55 MB no disco (`logo_claro` 2.047 para 69 KB; `desenho_claro` 2.323 para 176 KB). Originais ficam no histórico do git. Conferi o tema escuro em tela (logo e ícones nítidos); no navegador medi o tema claro (logo 54 KB, ícones de 16 a 116 KB, arquivos que quase não mudaram).
- **P1.2:** 70 rótulos vinculados ao campo (`htmlFor` e `id`) em 11 arquivos; conferi por script que nenhum par tem `</div>` ou `.map` entre rótulo e campo e que não há `id` duplicado em todas as abas do administrador (nos dois temas) nem no portal. Único campo visível ainda sem rótulo: a busca "Filtrar por nome" de Atividades. Ficaram sem vínculo 10 rótulos que nomeiam grupos de botões ou controles aninhados (ex.: "Tipo" em `LeaveModal.tsx:68`, `Calendario.tsx:473-540`, `CalendarioColaborador.tsx:271,283`, `EmployeeFormModal.tsx:138`, "Anexo" em `EmployeePortal.tsx:296`): pedem `role="group"` com `aria-labelledby`, fora desta rodada.
- **P1.3:** os 22 avisos `alert` ganharam `role="alert"` (erro) ou `role="status"` (sucesso e informação). No feedback da batida (`EmployeePortal.tsx:871`) o contêiner `aria-live="polite"` fica sempre montado e só o aviso entra e sai. Conferi os atributos na árvore de acessibilidade; não testei com leitor de tela de verdade.
- **P1.4:** `--success` claro `#166534`, `--info` claro `#0369a1`; novos tokens `--danger-text` e `--warn` nos dois temas, usados nos badges de `PendingApprovals` e `PendingPunches`; botões de ponto usam `var(--accent)` no lugar de `#4a9eff` (4,56:1 medido sobre o fundo do botão ativo); `.badge-neg` e os selos Aprovado, Pendente e Reprovado (`EmployeePortal.tsx:95`, `RelatorioMensal.tsx:19`) também passaram para os tokens. **Mudança visual a conferir:** o fundo e a borda dos botões de ponto eram montados como `${cor}18`, o que só funciona com cor hexadecimal; com `var(--accent)`/`var(--accent2)` (Entrar e Sair) o fundo nunca aparecia. Troquei por `color-mix(...)`, então Entrar e Sair agora têm o tom claro de fundo como Iniciar e Fim do intervalo. Varredura de contraste no tema claro do portal: sem falhas (restam 2 falsos positivos de texto branco sobre gradiente). Não revisados: cores fixas em `ActivityFeed.tsx` (ícones sobre pontos coloridos).
- **Achados novos da varredura (não corrigidos):** `badge-zero` 4,34:1 e `Tecnico` (cargo em Configurações, 11 px) 3,64:1 no tema claro; ícones de `ActivityFeed` em 2,96:1. As medidas de contraste dos textos do cabeçalho e das abas variaram com a transição de tema e não foram usadas.
- **Não feito:** o projeto não foi compilado (`npm run build` e `tsc` aguardam seu OK); só o servidor de desenvolvimento foi usado. Telas do administrador e demais abas do colaborador não foram revistas depois da mudança.

## Fase 2b: correções P2 aplicadas (19/12/2026)

- **P2.2:** `generate` (PDF) e as 6 abas do administrador agora usam `import()` sob demanda. Build: bundle inicial de 1.819 KB para 247 KB (72 KB com gzip); o chunk do PDF (1.479 KB) só baixa ao gerar PDF.
- **P2.1:** em telas de toque (`pointer: coarse`) as abas têm 44 px e o seletor de tema 36 px.
- **P2.3:** texto de 9 a 10 px subiu para 11 px (calendários, `tag-abono`, selos em Configurações, Landing e Relatório Mensal).
- **P2.5:** `Modal` com `aria-labelledby`, foco inicial dentro do diálogo e retorno do foco ao fechar. Sem trava de foco (Tab ainda pode sair). Os modais inline de `EmployeePortal` e `Configuracoes` seguem sem `role`.
- **P2.4 (cores fixas):** só parcial, ver fase 2. `npm run build` passou. Verificado no navegador: 9 abas sem erro de console, Esc e retorno do foco no modal, alvos de 44 px e sem overflow a 375 px.

## Fase 2c: restante (19/12/2026)

- **Cores fixas:** `ActivityFeed`, `.badge-zero`, `.tag-abono`, `.tag-status.pendente`, cargo em Configurações, selos de Agenda e Relatório Mensal passaram para os tokens (`--success`, `--info`, `--warn`, `--danger-text`, `--muted`); o fundo dos pontos do feed usa `color-mix`. Ficam de fora os gráficos de `MeuEspelho` (`POS` e `NEG`, barras) e o PDF.
- **Rótulos de grupo:** 6 grupos de botões ganharam `role="group"` com `aria-labelledby` (`LeaveModal`, `EmployeeFormModal`, `Calendario` x4, `CalendarioColaborador` x2); busca de Atividades com `aria-label`. Não revistos em tela: os grupos que só aparecem no modal do dia do calendário e na edição de colaborador. Sem alterar: os rótulos "Anexo(s)" de `EmployeePortal` e `EditRecordModal`.
- **Trava de foco:** `Modal` circula Tab e Shift+Tab dentro do diálogo (testado em "Adicionar colaborador"). Os modais inline de `EmployeePortal` e `Configuracoes` seguem fora do `Modal`.
- **P3 e pendências (fase 2d):** todas as 16 abas com `aria-current="page"` (inclui Ativos e Desligados em Configurações); pontos do feed de atividades com `aria-hidden`; `ImageLightbox` com `role="dialog"`; os 3 modais inline restantes (Pendências no ponto, Meu perfil e Alterar senha em `EmployeePortal`, Desligar colaborador em `Configuracoes`) agora têm `role="dialog"`, foco inicial, Esc, trava de Tab e retorno do foco, via `useDialogFocus` e `DialogFrame` (o `Modal` padrão usa o mesmo hook). Testado no navegador. `npm run build` e `pytest` (69 testes) passaram.
- **Fontes locais (P3.2):** Sora (400, 500, 600 e 700) e JetBrains Mono (400, 500 e 600), subconjunto latino, servidas pelos pacotes `@fontsource/sora` e `@fontsource/jetbrains-mono` 5.3.1 (licença OFL-1.1, versões exatas, instalados com `--ignore-scripts`). O `<link>` do Google Fonts saiu de `index.html`. No navegador: 0 requisições externas, fontes `.woff2` carregadas do próprio servidor (14 a 22 KB cada); `npm run build` passou. `npm audit` acusa avisos que já existiam em outras dependências e não foram tratados.
- **Aceito, sem alterar:** emojis dentro de botões e títulos continuam lidos pelo leitor de tela (ex.: "💾 Salvar observação"); é ruído, não bloqueio, e o texto ao lado dá o sentido. Gráficos de `MeuEspelho` e PDF mantêm cor fixa.

## Resumo executivo (antes das correções da fase 2)

- Nota 11/20 (Aceitável). Achados: 0 P0, 4 P1, 5 P2, 3 P3.
- Passada renderizada do portal feita (ver atualização acima).
- Top 4: (1) PNGs de 1 a 2,4 MB (o logo do cabeçalho baixa 2.047 KB, medido); (2) contraste do verde e do azul-info no tema claro e dos badges no escuro; (3) rótulos sem vínculo com o campo; (4) confirmação do ponto sem `role`/`aria-live`.
- Próximo passo: escolher quais correções aplicar (fase 2). Ainda sem renderizar: abas Meu Espelho, Registros, Atividades e Calendário do colaborador, e as telas do administrador com dados.

## Veredito de integridade

Passa. O app tem tokens de cor (`index.css:1-45`), tema claro e escuro por `data-theme`, foco visível por teclado (`index.css:73-79`), componentes reutilizáveis (`Modal`, `Alert`, `Badge`) e respeito a `prefers-reduced-motion`. Os problemas abaixo são de acabamento e peso, não de arquitetura.

## Achados por prioridade

### P1: maior impacto

**P1.1 PNGs de 1 a 2,4 MB no carregamento (desempenho, renderizado em `dist`, leitura de código)**
- Local: `frontend/imagens/*.png` (`desenho_claro.png` 2,4 MB, `breakout_claro.png` 2,1 MB, `logo_claro.png` 2,1 MB, `ICON_ADM_claro.png` 1,4 MB, `breakin.png` 1,4 MB, os 8 maiores têm entre 1,2 e 2,4 MB), referenciados em `frontend/src/assets.ts:9-30`. Medido no navegador: só o logo do cabeçalho carregou (`logo_claro.png`, 2.047 KB). O peso dos demais, ao renderizar, vem do tamanho do arquivo (não medido em rede).
- Impacto: o colaborador abre o app no celular, em campo, com 4G fraco. O logo exibido a 220 px (`Landing.tsx:167-172`) pesa 2 MB; a tela de ponto usa os ícones de batida (`clockin`, `breakin`, `breakout`, `clockout`, de 1 a 2 MB cada pelo tamanho do arquivo). É o maior custo de abertura do app.
- Correção: reexportar em WebP/AVIF ou PNG otimizado na largura exibida (2x), alvo abaixo de 60 KB por ícone; o logo em SVG se houver vetor. Manter os nomes ou ajustar `assets.ts`.
- Comando: `/impeccable optimize`.

**P1.2 Rótulos de campo sem vínculo (acessibilidade, código)**
- Local: 81 `<label>` sem atributo e 0 com `htmlFor`. Amostra lida (`EmployeePortal.tsx:247-248`, `:268-271`): o rótulo é irmão do campo, sem `htmlFor` e sem aninhar. Arquivos com o padrão: `EmployeePortal` (15), `EmployeeFormModal` (11), `Calendario` (10), `Configuracoes` (10), `RelatorioMensal` (8), `EditRecordModal` (7), `LeaveModal` (5), `Landing` (4) e mais quatro. Só a amostra foi lida; nos demais vale a contagem de `<label>` sem atributo.
- Impacto: leitor de tela não anuncia o nome do campo; clicar no texto não foca o campo; em celular o alvo de toque do rótulo é perdido. WCAG 1.3.1, 3.3.2, 4.1.2.
- Correção: um componente `Field` (rótulo + `id` gerado por `useId`) usado nos formulários, ou aninhar o campo dentro do `<label>`. Inputs sem rótulo (data em `EmployeePortal.tsx:248`, campos de `Configuracoes`) ganham `aria-label`.
- Comando: `/impeccable harden`.

**P1.3 Mensagens de erro e sucesso não são anunciadas (acessibilidade, código)**
- Local: `components/Alert.tsx:8` (`<div className="alert">` sem `role`); feedback da batida em `EmployeePortal.tsx:547` (`showFeedback`, some após `FEEDBACK_DURATION_MS`) exibido em `:871` como `<div className="alert alert-...">` sem `role`; erros do lançamento retroativo em `:323-324, 390`. Nenhum `role="alert"`, `role="status"` ou `aria-live` em todo `src` (busca).
- Impacto: o resultado da batida aparece só visualmente e some sozinho; usuário de leitor de tela não sabe se registrou. WCAG 4.1.3. O risco de batida dupla é hipótese, não verificado.
- Correção: `role="alert"` para erro e `role="status"` (`aria-live="polite"`) para sucesso em `Alert`; trocar os `div` inline por `<Alert>`.
- Comando: `/impeccable harden`.

**P1.4 Contraste insuficiente (acessibilidade e tema, calculado sobre os tokens)**
- Tema claro, texto pequeno sobre `--surface` branco: `--success #16a34a` 3,30:1 (usado em `.badge-pos` `index.css:434`, `.alert-success` `:497`, `.stat-value.pos` `:232`); `--info #0ea5e9` 2,77:1 (token; não achei uso como cor de texto em `index.css`, conferir nos TSX). Mínimo AA 4,5:1 (3:1 só para texto grande). WCAG 1.4.3.
- Botões de ponto: `#4a9eff` fixo (`EmployeePortal.tsx:738, 749`) no tema claro, cerca de 2,4:1 (medido em tela).
- Badges com cor fixa nos TSX, calculados sobre o fundo semitransparente: `#b45309` ("Lançamento", `PendingApprovals.tsx:94`, `PendingPunches.tsx:71`) 4,49:1 no claro e 2,49:1 no escuro; `#dc2626` ("Exclusão", "Falta") 4,01:1 no claro e 3,26:1 no escuro; `#0284c7` (abono, `PendingApprovals.tsx:101`) 3,64:1 no claro e 3,40:1 no escuro.
- Passam: `--text` (18,3 claro, 14,4 escuro), `--muted` (5,05 e 6,80), `--accent` (5,17 e 6,07), `--danger` (4,83 e 5,94) e `--success`/`--info` no tema escuro (8,4 e 7,9). Botão branco sobre `--btn-solid #2563eb`: 5,17.
- Correção: escurecer `--success` no tema claro (por exemplo `#15803d`) e `--info` (`#0369a1`) e validar de novo; trocar os hex dos badges por tokens com par claro/escuro.
- Comando: `/impeccable colorize`.

### P2

**P2.1 Alvos de toque abaixo do recomendado (responsivo, renderizado a 375px)**
- `.theme-seg-compact` 26x26 px (`index.css:1512-1530`; passa o mínimo AA de 24 px, mas falha o recomendado de 44 px) e `.tab` com 35 px de altura (`index.css:138-160`, padding 10px 16px), medidos no shell do administrador. Botões `btn` e inputs do portal do colaborador não foram medidos (sem login).
- Correção: `min-height: 44px` nas abas e nos botões de ação do celular; segmentos do tema com 36 a 44 px via `@media (pointer: coarse)`.
- Comando: `/impeccable adapt`.

**P2.2 Bundle JS único de 1,8 MB (desempenho, `dist/assets/index-*.js`, pode estar defasado)**
- `App.tsx:1-17` importa todas as páginas de forma estática e `@react-pdf/renderer` entra via `features/reports/pdf/generate.tsx` (importado por `MeuEspelho.tsx:3`, `RelatorioMensal.tsx:6`, `RelatorioAgenda.tsx:5`, `RelatorioFerias.tsx:4`). O colaborador baixa o gerador de PDF sem usar.
- Correção: `import()` dinâmico de `generate` no clique de "Baixar PDF" e `React.lazy` para as páginas de administrador.
- Comando: `/impeccable optimize`.

**P2.3 Texto funcional abaixo de 11 px (acessibilidade, código)**
- Só o que está abaixo de 11 px é achado (11 px é o piso do detector). CSS: `index.css:1323` (`.tag-abono`, 10 px). Inline `fontSize` de 9 a 10 px: `Calendario.tsx` 5 ocorrências (`:207` 9,5 px e `:213` 9 px, rótulos de feriado e escala), `CalendarioColaborador.tsx` 4, `Configuracoes.tsx` 2, `Landing.tsx` 1, `RelatorioMensal.tsx` 1.
- Atenuante: `index.css:1546` oculta `.cal-tag-text` a 640 px, então no celular o calendário do gestor não mostra esse texto. `CalendarioColaborador.tsx` (visão do colaborador) não foi lido para ver o efeito no celular.
- Correção: subir os itens abaixo de 11 px para 12 px; rótulo completo no tooltip.
- Comando: `/impeccable typeset`.

**P2.4 Cores fixas fora dos tokens (tema, código)**
- Hex em 12 arquivos TSX (maior concentração: `ActivityFeed.tsx:6-25` com 25 ocorrências; `Calendario.tsx` 12; `EmployeePortal.tsx` 6; `RelatorioMensal.tsx` 6; badges em `PendingApprovals.tsx:93-101` e `PendingPunches.tsx:70-71` com `#b45309`, `#0284c7`, `#dc2626` e fundos `rgba` fixos). 69 hex em `index.css` (muitos dentro de `:root`/tema escuro, legítimos).
- Impacto: o texto `#b45309`/`#0284c7` sobre fundo semitransparente não foi medido no tema escuro; cor fixa não acompanha o tema. Em `@react-pdf` cor fixa é correta (papel claro): não mexer em `features/reports/pdf/`.
- Correção: mapear para `--danger`, `--success`, `--info` e uma `--warn` (hoje inexistente); `Badge` único em vez de `span` inline duplicado.
- Comando: `/impeccable colorize`, depois `/impeccable extract`.

**P2.5 Modal sem gerenciamento de foco (acessibilidade, `components/Modal.tsx:20-29`, `ConfirmDialog.tsx`, `ImageLightbox.tsx`)**
- `Modal.tsx` tem `role="dialog"`, `aria-modal` e Esc, mas sem `aria-labelledby`, sem mover o foco para dentro ao abrir nem devolvê-lo ao fechar. `ConfirmDialog.tsx` usa o `Modal`, então herda isso. Modais inline em `EmployeePortal.tsx:71, 1147` e `Configuracoes.tsx:581` não têm `role`; `ImageLightbox` tem Esc (`:11`) mas não `role="dialog"`. Armadilha de foco não testada em tela.
- Correção: aproveitar o `Modal` nos três inline; foco inicial no primeiro campo e retorno ao botão de origem; `aria-labelledby` no título.
- Comando: `/impeccable harden`.

### P3

- **P3.1 Abas do administrador sem semântica de abas** (`App.tsx`, `.tab`): botões sem `role="tablist"`/`aria-selected`; usar `aria-current="page"` se for navegação. `/impeccable harden`.
- **P3.2 Fontes do Google no `<head>`** (`index.html:11`): bloqueia a primeira pintura e envia IP a terceiro; hospedar Sora e JetBrains Mono localmente (`font-display: swap`). `/impeccable optimize`.
- **P3.3 Ícones por emoji** (`ActivityFeed`, badges, abas): renderizam diferente por sistema e não têm texto alternativo; marcar `aria-hidden` e manter o texto ao lado. `/impeccable polish`.

## Padrões sistêmicos

- Formulários montados à mão em cada tela: o mesmo erro de rótulo se repete (81 vezes). Um único componente `Field` resolve de uma vez.
- Estilo inline repetido em badges e alertas: sinal para extrair `Badge`/`Alert` com variantes.
- Peso de ativos: política de imagens inexistente (qualquer PNG exportado do design entra como veio).

## Pontos positivos

- Tokens de cor, tema claro e escuro e tema "auto" funcionando (`theme.ts`, `ThemeToggle`).
- `:focus-visible` global, `viewport` correto, `prefers-reduced-motion` tratado.
- Sem overflow horizontal a 375 px; `Modal` com Esc; botão de logo com nome acessível; imagens com `alt` (a decorativa com `alt=""`).
- `autoComplete` correto nos campos de senha do portal (`EmployeePortal.tsx:1290-1314`).

## Notas (não são achados)

- `prefers-reduced-motion` com `0.01ms` global (`index.css:89-100`): mantém o estado final; aceitável enquanto o app tiver poucas animações de feedback.
- `<input name="username">` oculto em `EmployeePortal.tsx:1281` é intencional (gerenciador de senhas).
- Imagem decorativa da Landing com `alt=""` (`Landing.tsx:163-166`) está correta.
- Não verificado: máscara de CPF em tela (fora do escopo visual desta auditoria).
- Não foram criados cards no Trello nesta fase. A pasta `.impeccable/` não foi criada (config do modo ao vivo e `buildPath` ficaram sem definir).

## Ações recomendadas (ordem)

1. [P1] `/impeccable optimize`: otimizar os PNGs de `frontend/imagens` e carregar PDF e páginas sob demanda (P1.1, P2.2, P3.2). Maior ganho para o celular em campo.
2. [P1] `/impeccable colorize`: tokens de contraste (P1.4) e cores fixas dos badges (P2.4).
3. [P1] `/impeccable harden`: componente `Field` com `id`/`htmlFor`, `role="alert"/"status"` no `Alert`, foco e `aria-labelledby` nos modais (P1.2, P1.3, P2.6, P3.1).
4. [P2] `/impeccable adapt`: alvos de toque de 44 px em abas e botões do celular (P2.1).
5. [P2] `/impeccable typeset`: piso de 12 px nas etiquetas e no calendário (P2.3).
6. [P2] `/impeccable extract`: `Badge` único em vez de `span` inline (P2.4).
7. [P3] `/impeccable polish` por último.

Antes de aplicar, rodar a bateria de verificação do projeto (`npm run build` no frontend) só com OK do Marcos, e conferir visualmente com dados (copia de dados local) as telas marcadas como "código".

## Fase 2e: levantamento de pendências (19/12/2026)

- **CI do PR #3:** `backend`, `frontend` e `zap-baseline` passaram; o PR está sem conflito e sem comentários de revisão.
- **Rótulos de anexos:** os 4 grupos "Anexo(s)" (3 em `EmployeePortal`, 1 em `EditRecordModal`) agora têm `role="group"` e `aria-labelledby`. O checkbox de `Calendario` já é rotulado por envolver o input; nada a fazer.
- **`npm audit`:** `--omit=dev` (o que vai para produção) dá 0 vulnerabilidades. As 9 restantes (vite crítico, esbuild, postcss, browserslist, nanoid e outras) são do ferramental de desenvolvimento e já existem na `main`; a correção exige subir o vite para a versão 8 (mudança maior), fora do escopo da auditoria de UI. Fica como demanda própria.
- **Sem teste de leitor de tela real** e sem testes automatizados de frontend no repositório.
