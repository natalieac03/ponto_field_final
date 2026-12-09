# Ponto Field

Sistema web de ponto e banco de horas da Field Technology (fora do FieldPec): backend FastAPI + SQLModel (Python 3.12),
frontend React + Vite + TypeScript, produção em PostgreSQL. Visão geral e regras de jornada no `README.md`;
infraestrutura e solução de problemas em `docs/DEPLOY.md`.

## Verificar (o mesmo que o CI roda em `.github/workflows/tests.yml`)
- Backend: `python -m pytest -q` dentro de `backend/`.
- Frontend: `npm run build` dentro de `frontend/` (roda `tsc` e o build do Vite).
- Mudança de cálculo leva teste em `backend/tests/` com um dia antes e um depois da vigência da regra afetada.
- As regras do motor de jornada estão em `.claude/rules/motor-jornada.md` e carregam ao editar o backend.

## Dados e ambientes
- O banco tem dados de RH (CPF, jornada, atestados). Nunca versione `.db`, `.sql`, `.dump` nem anexos: o `.gitignore`
  já barra, não force com `git add -f`.
- Nunca aponte o `backend/.env` para a `DATABASE_URL` de produção: qualquer teste local gravaria no banco real. Use o
  SQLite vazio padrão ou uma cópia restaurada num Postgres local.
- CPF sai sempre mascarado (`cpf.mask`) em tela, exportação e PDF; o número completo fica só no banco.
- Os valores de jornada em `settings` na produção foram mantidos de propósito; não os altere por script nem por
  migração.
- Pontos que aguardam DP ou jurídico (adoção da 42h em 04/11/2026, folga compensatória do plantão de sábado, 50% ou
  100% em dia de `folga_comp`, alerta de 10h ou 10h24): não mude esse comportamento sem confirmação de Marcos.

## Entrega
- Trabalhe em branch de feature e entregue por PR para a `main` do repositório compartilhado. Não faça push direto na
  `main`: o repositório é do time e cada mudança passa pela revisão do PR.
- Commits no padrão `feat:`, `fix:`, `perf:`, `chore:` com descrição em PT-BR, como no histórico.
- Textos da interface, relatórios e mensagens de erro em PT-BR.
