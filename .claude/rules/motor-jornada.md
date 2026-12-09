---
paths:
  - "backend/app/**"
  - "backend/tests/**"
---

# Motor de jornada e banco (backend)

## Cálculo
- Cada dia é calculado pela regra vigente na data dele (`work_rules.effective_from`). Regra nova vale só da vigência
  em diante e nunca reescreve dias anteriores.
- H1 e H2 das Configurações são a regra legada e só afetam datas anteriores à vigência da regra atual. A jornada
  personalizada por colaborador (sem data) tem prioridade sobre qualquer regra.
- A regra 42h vale para contrato CLT (ou sem contrato informado) e para quem está escalado em plantão; os demais
  contratos seguem o legado.

## Estado entre workers
- A produção roda 4 workers, e cada um guarda em memória calendário, folgas, escalas, regras de jornada e tipo de
  contrato. Grave esses dados pela sessão ORM: o listener `before_flush` em `infrastructure/database.py` incrementa
  `engine_state.version`, e é assim que os outros workers sabem que devem recarregar. SQL direto só chega a eles na
  recarga completa (300 s).
- Entidade nova que alimenta o motor entra em `_TRACKED` no mesmo arquivo.
- O limitador de tentativas de login é em memória, por worker: não conte com ele como limite global.

## Schema
- Não há Alembic. No startup, `create_db_and_tables` cria as tabelas que faltam e aplica `_COLUMN_MIGRATIONS`, com os
  workers serializados por `pg_advisory_xact_lock`.
- Coluna nova em tabela existente entra em `_COLUMN_MIGRATIONS` com DDL que funcione no PostgreSQL e no SQLite (nula
  ou com `DEFAULT`). Só mudanças aditivas: o `create_all` não altera nem remove colunas.

## Testes
- O `conftest.py` zera as variáveis globais do `accounting` antes e depois de cada teste. Teste que instala estado
  (escala, folga, regra) usa os `set_*` do módulo, não um banco real.
