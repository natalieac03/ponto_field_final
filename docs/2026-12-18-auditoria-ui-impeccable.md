# Auditoria de UI do Ponto Field (Impeccable)

Data: 18/12/2026 · Branch `impeccable/auditoria-ui` · Modo: Operate (app de tarefa; celular para o colaborador, desktop para o gestor) · Padrão de referência: WCAG 2.2 AA (sem padrão formal definido).

## O que foi e o que não foi verificado

- **Renderizado:** detector `impeccable detect` na URL `http://localhost:5173` (1280x800 e 390x844), sem achados; medição por JavaScript a 375px (tamanho de alvo, overflow, texto pequeno). Dados reais não foram usados: o backend não está no ar, então as telas abriram vazias.
- **Leitura de código (não renderizado):** tudo o mais, incluindo `EmployeePortal` (bater ponto), calendário, modais e os dois temas. Os achados abaixo marcados "código" precisam de conferência visual com dados antes de corrigir.
- O detector só vê o que o navegador renderiza sem login e sem API. Por isso "0 achados" no detector não vale como aprovação das telas internas.
- O verificador por regex sobre `frontend/src` (49 arquivos) também deu 0 achados, mas ele não roda as regras de contraste e texto pequeno.
- Nada foi alterado no código do app. `audit-storage write` não foi rodado (relatório fica só neste arquivo).

## Nota de saúde

| # | Dimensão | Nota | Achado principal |
|---|----------|:----:|------------------|
| 1 | Acessibilidade | 2 | Rótulos de formulário sem vínculo com o campo; mensagens sem `aria-live` |
| 2 | Desempenho | 1 | PNGs de 1 a 2,4 MB cada e bundle JS único de 1,8 MB |
| 3 | Tema | 3 | Tokens e tema escuro existem; cores fixas em vários TSX |
| 4 | Responsivo | 3 | Sem overflow a 375px; alvos de toque pequenos (26 e 35 px) |
| 5 | Integridade de implementação | 3 | Sistema coerente (tokens, Modal, Alert); estilos inline duplicados |
| | **Total** | **12/20** | Aceitável: trabalho relevante em desempenho e acessibilidade |

## Veredito de integridade

Passa. O app tem tokens de cor (`index.css:1-45`), tema claro e escuro por `data-theme`, foco visível por teclado (`index.css:73-79`), componentes reutilizáveis (`Modal`, `Alert`, `Badge`) e respeito a `prefers-reduced-motion`. Os problemas abaixo são de acabamento e peso, não de arquitetura.

## Achados por prioridade

### P1: maior impacto

**P1.1 PNGs de 1 a 2,4 MB no carregamento (desempenho, renderizado em `dist`, leitura de código)**
- Local: `frontend/imagens/*.png` (`desenho_claro.png` 2,4 MB, `breakout_claro.png` 2,1 MB, `logo_claro.png` 2,1 MB, `ICON_ADM_claro.png` 1,4 MB, `breakin.png` 1,4 MB, mais de uma dúzia na faixa de 1 MB), importados em `frontend/src/assets.ts:9-30`.
- Impacto: o colaborador abre o app no celular, em campo, com 4G fraco. O logo exibido a 220 px (`Landing.tsx:167-172`) pesa 2 MB; a tela de ponto carrega os quatro ícones de batida em PNG grande. É o maior custo de abertura do app.
- Correção: reexportar em WebP/AVIF ou PNG otimizado na largura exibida (2x), alvo abaixo de 60 KB por ícone; o logo em SVG se houver vetor. Manter os nomes ou ajustar `assets.ts`.
- Comando: `/impeccable optimize`.

**P1.2 Rótulos de campo sem vínculo (acessibilidade, código)**
- Local: 81 usos de `<label>` sem `htmlFor` nem campo aninhado e 0 com `htmlFor` (ex.: `EmployeePortal.tsx:268-271`, `:248`, `:291`; padrão repetido em `Configuracoes`, `EmployeeFormModal`, `Calendario`).
- Impacto: leitor de tela não anuncia o nome do campo; clicar no texto não foca o campo; em celular o alvo de toque do rótulo é perdido. WCAG 1.3.1, 3.3.2, 4.1.2.
- Correção: um componente `Field` (rótulo + `id` gerado por `useId`) usado nos formulários, ou aninhar o campo dentro do `<label>`. Inputs sem rótulo (data em `EmployeePortal.tsx:248`, campos de `Configuracoes`) ganham `aria-label`.
- Comando: `/impeccable harden`.

**P1.3 Mensagens de erro e sucesso não são anunciadas (acessibilidade, código)**
- Local: `components/Alert.tsx:8` (`<div className="alert">` sem `role`) e `alert alert-error/success` inline em `EmployeePortal.tsx:260, 323-324, 390`.
- Impacto: ao bater o ponto, o resultado ("Entrada registrada" ou erro) aparece só visualmente; usuário de leitor de tela não sabe se registrou. Em campo, quem não vê a confirmação pode bater duas vezes. WCAG 4.1.3.
- Correção: `role="alert"` para erro e `role="status"` (`aria-live="polite"`) para sucesso em `Alert`; trocar os `div` inline por `<Alert>`.
- Comando: `/impeccable harden`.

### P2

**P2.1 Alvos de toque abaixo do recomendado (responsivo, renderizado a 375px)**
- `.theme-seg-compact` 26x26 px (`index.css:1512-1530`; passa o mínimo AA de 24 px, mas falha o recomendado de 44 px) e `.tab` com 35 px de altura (`index.css:138-160`, padding 10px 16px). Botões `btn` e inputs não foram medidos em tela cheia (sem login).
- Correção: `min-height: 44px` nas abas e nos botões de ação do celular; segmentos do tema com 36 a 44 px via `@media (pointer: coarse)`.
- Comando: `/impeccable adapt`.

**P2.2 Bundle JS único de 1,8 MB (desempenho, `dist/assets/index-*.js`, pode estar defasado)**
- `App.tsx:1-17` importa todas as páginas de forma estática e `@react-pdf/renderer` entra via `features/reports/pdf/generate.tsx` (importado por `MeuEspelho.tsx:3`, `RelatorioMensal.tsx:6`, `RelatorioAgenda.tsx:5`, `RelatorioFerias.tsx:4`). O colaborador baixa o gerador de PDF sem usar.
- Correção: `import()` dinâmico de `generate` no clique de "Baixar PDF" e `React.lazy` para as páginas de administrador.
- Comando: `/impeccable optimize`.

**P2.3 Texto funcional de 9 a 11 px (acessibilidade, código)**
- `index.css:216, 391, 427, 582, 887, 982, 995, 1323 (10px), 1331, 1346` (11 px; `.tag-abono` e etiquetas); inline em `Calendario.tsx:207` (9,5 px) e `:213` (9 px, escala), `:180` (11 px, dias da semana), `PendingApprovals.tsx:93-101`, `PendingPunches.tsx:70-71` (11 px).
- Impacto: etiquetas de feriado e escala no calendário ficam ilegíveis no celular. Piso recomendado 11 px, ideal 12 px.
- Correção: subir para 12 px; no calendário, mostrar o rótulo completo em tooltip e no detalhe do dia.
- Comando: `/impeccable typeset`.

**P2.4 Cores fixas fora dos tokens (tema, código)**
- Hex em 12 arquivos TSX (maior concentração: `ActivityFeed.tsx:6-25` com 25 ocorrências; `Calendario.tsx` 12; `EmployeePortal.tsx` 6; `RelatorioMensal.tsx` 6; badges em `PendingApprovals.tsx:93-101` e `PendingPunches.tsx:70-71` com `#b45309`, `#0284c7`, `#dc2626` e fundos `rgba` fixos). 69 hex em `index.css` (muitos dentro de `:root`/tema escuro, legítimos).
- Impacto: o texto `#b45309`/`#0284c7` sobre fundo semitransparente não foi medido no tema escuro; cor fixa não acompanha o tema. Em `@react-pdf` cor fixa é correta (papel claro): não mexer em `features/reports/pdf/`.
- Correção: mapear para `--danger`, `--success`, `--info` e uma `--warn` (hoje inexistente); `Badge` único em vez de `span` inline duplicado.
- Comando: `/impeccable colorize`, depois `/impeccable extract`.

**P2.5 Redução de movimento anula a animação inteira (acessibilidade, `index.css:89-100`)**
- O bloco usa `animation-duration: 0.01ms !important` em tudo. Mantém o estado final, mas elimina também transições úteis de feedback (aceitável aqui por serem poucas); apenas revisar se houver animação de confirmação do ponto.
- Comando: `/impeccable animate` (somente se for adicionar feedback de batida).

**P2.6 Modal sem gerenciamento de foco (acessibilidade, `components/Modal.tsx:20-29`, `ConfirmDialog.tsx`, `ImageLightbox.tsx`)**
- Há `role="dialog"`, `aria-modal` e Esc, mas sem `aria-labelledby`, sem mover o foco para dentro ao abrir e sem devolvê-lo ao fechar; modais inline em `EmployeePortal.tsx:71, 1147` e `Configuracoes.tsx:581` não têm `role` nem Esc. Lightbox não tem `role="dialog"`.
- Correção: aproveitar o `Modal` nos três inline; foco inicial no primeiro campo e retorno ao botão de origem; `aria-labelledby` no título.
- Comando: `/impeccable harden`.

### P3

- **P3.1 Abas do administrador sem semântica de abas** (`App.tsx`, `.tab`): botões sem `role="tablist"`/`aria-selected`; usar `aria-current="page"` se for navegação. `/impeccable harden`.
- **P3.2 Fontes do Google no `<head>`** (`index.html:11`): bloqueia a primeira pintura e envia IP a terceiro; hospedar Sora e JetBrains Mono localmente (`font-display: swap`). `/impeccable optimize`.
- **P3.3 Ícones por emoji** (`ActivityFeed`, badges, abas): renderizam diferente por sistema e não têm texto alternativo; marcar `aria-hidden` e manter o texto ao lado. `/impeccable polish`.
- **P3.4 `input` oculto de `username` em `EmployeePortal.tsx:1281`** é intencional (gerenciador de senhas); manter, sem ação.
- **P3.5 Imagem decorativa da Landing** (`Landing.tsx:163-166`) já tem `alt=""`: correto.

## Padrões sistêmicos

- Formulários montados à mão em cada tela: o mesmo erro de rótulo se repete (81 vezes). Um único componente `Field` resolve de uma vez.
- Estilo inline repetido em badges e alertas: sinal para extrair `Badge`/`Alert` com variantes.
- Peso de ativos: política de imagens inexistente (qualquer PNG exportado do design entra como veio).

## Pontos positivos

- Tokens de cor, tema claro e escuro e tema "auto" funcionando (`theme.ts`, `ThemeToggle`).
- `:focus-visible` global, `viewport` correto, `prefers-reduced-motion` tratado.
- Sem overflow horizontal a 375 px; `Modal` com Esc; botão de logo com nome acessível; imagens com `alt` (a decorativa com `alt=""`).
- CPF mascarado e `autoComplete` corretos nos campos de senha.

## Ações recomendadas (ordem)

1. [P1] `/impeccable optimize`: otimizar os PNGs de `frontend/imagens` e carregar PDF e páginas sob demanda (P1.1, P2.2, P3.2). Maior ganho para o celular em campo.
2. [P1] `/impeccable harden`: componente `Field` com `id`/`htmlFor`, `role="alert"/"status"` no `Alert`, foco e `aria-labelledby` nos modais (P1.2, P1.3, P2.6, P3.1).
3. [P2] `/impeccable adapt`: alvos de toque de 44 px em abas e botões do celular (P2.1).
4. [P2] `/impeccable typeset`: piso de 12 px nas etiquetas e no calendário (P2.3).
5. [P2] `/impeccable colorize` e `/impeccable extract`: cores fixas para tokens e `Badge` único (P2.4).
6. [P3] `/impeccable polish` por último.

Antes de aplicar, rodar a bateria de verificação do projeto (`npm run build` no frontend) só com OK do Marcos, e conferir visualmente com dados (copia de dados local) as telas marcadas como "código".
