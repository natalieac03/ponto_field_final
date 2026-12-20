# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- Colaborador de campo (técnico): bate o ponto pelo celular em 4 toques (entrada, início e fim do intervalo, saída), consulta o próprio espelho e saldo, lança dia esquecido e anexa justificativa ou atestado.
- Gestor e RH: acompanham o banco de horas, aprovam lançamentos, edições e exclusões, mantêm calendário e perfis, e fecham o mês com relatório para assinatura.

## Product Purpose
Sistema web de ponto eletrônico e banco de horas da Field Technology para equipes de campo. Substitui planilha manual: aplica automaticamente as regras de jornada (42h semanais desde 04/11/2026, plantão de sábado, feriados, adicional noturno, horas extras), dia a dia, pela regra vigente na data. Sucesso: o colaborador registra o ponto sem fricção e o gestor fecha o mês sem retrabalho.

## Positioning
Motor de jornada com vigência por data (`work_rules`), que nunca reescreve dias anteriores, mais fila de aprovação e trilha de auditoria; relatórios prontos para imprimir e assinar.

## Operating Context
Colaborador usa celular em campo; gestor usa desktop. Produção em Railway (serviços `back` e `front`) com PostgreSQL no Neon. Relatórios em XLSX, CSV e PDF executivo.

## Capabilities and Constraints
- Frontend React + Vite + TypeScript; backend FastAPI. Textos da interface, relatórios e erros em PT-BR.
- CPF sempre mascarado em tela, exportação e PDF.
- Em aberto (DP/jurídico, não alterar comportamento): adoção da 42h em 04/11/2026, folga compensatória do plantão de sábado, 50% ou 100% em dia de `folga_comp`, alerta de 10h ou 10h24.

## Brand Commitments
Marca FieldTechnology; logotipo em `frontend/imagens/FieldTech_Logo.png`. Tema claro e escuro já existentes.

## Evidence on Hand
Dados reais são de RH (CPF, jornada, atestados): não usar capturas ou exemplos com dados de pessoas. Sem depoimentos nem métricas de uso registrados; não inventar.

## Product Principles
- Registrar o ponto é a tarefa crítica: poucos toques, legível ao sol, no celular.
- O número mostrado precisa ser confiável e rastreável (regra vigente, auditoria).
- Dado de RH é sensível: mostrar o mínimo necessário.
- Clareza em PT-BR acima de ornamento.

## Accessibility & Inclusion
Sem padrão formal definido (confirmado por Marcos em 18/12/2026). Adotar WCAG AA como referência da auditoria.
