# Graph Report - Field_Ponto  (2026-11-30)

## Corpus Check
- 103 files · ~558,001 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 6, .example 2, .Dockerfile 2)

## Summary
- 1105 nodes · 3097 edges · 65 communities (55 shown, 10 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 311 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `241771a4`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- application/reports.py
- application/records.py
- MonthlyDashboardPDF.tsx
- application/employees.py
- Guia de Deploy — Ponto_Field em um VPS Linux (Hostinger, AWS EC2 ou outro)
- RelatorioMensal.tsx
- client.ts
- application/calendar.py
- App.tsx
- Configuracoes.tsx
- routers/calendar.py
- application/auth.py
- package.json
- routers/records.py
- index.ts
- EmployeePortal.tsx
- routers/employees.py
- deps.py
- period_stats
- storage.py
- dtos.py
- main.py
- accounting.py
- RelatorioFerias.tsx
- field_validator
- DailyRecord
- compilerOptions
- application/activity.py
- security.py
- EmployeeProfileUpdate
- employee_reference
- RecordRepository
- compute_day
- conftest.py
- export_xlsx.py
- time_utils.py
- RecordCreate
- ratelimit.py
- routers/reports.py
- backup.sh script
- Employee
- MeuEspelho.tsx
- vite-env.d.ts
- docker-entrypoint.sh
- restore.sh
- setup-server.sh
- Ponto Field
- routers/settings.py
- EmployeeCreate
- cpf.py
- export_afd.py
- README.md
- Migrando do Railway (produção atual) para este servidor
- night_minutes
- vacation_csv
- Ajustes de performance no Railway (produção atual)
- WeeklySchedule
- week_crosses_month
- Passo 1 — Criar o servidor (AWS EC2 — veja a alternativa Hostinger logo abaixo)
- Passo 2 — Definir o hostname (DNS)
- Passo 8 — Backup automático (importante!)
- 🚀 Rodando localmente
- ✨ Funcionalidades

## God Nodes (most connected - your core abstractions)
1. `EmployeeRepository` - 46 edges
2. `DailyRecord` - 40 edges
3. `RecordRepository` - 36 edges
4. `get()` - 34 edges
5. `NotFoundError` - 32 edges
6. `EmployeePortal()` - 29 edges
7. `react` - 28 edges
8. `schedule_tuple()` - 24 edges
9. `SettingsRepository` - 23 edges
10. `App()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `Atualizar o sistema (nova versão)` --references--> `_ensure_columns()`  [INFERRED]
  docs/DEPLOY.md → backend/app/infrastructure/database.py
- `authenticate_employee()` --uses--> `AuthEmployeeRequest`  [INFERRED]
  backend/app/application/auth.py → backend/app/application/dtos.py
- `authenticate_employee()` --uses--> `EmployeeRepository`  [INFERRED]
  backend/app/application/auth.py → backend/app/application/ports.py
- `authenticate_admin()` --uses--> `AuthAdminRequest`  [INFERRED]
  backend/app/application/auth.py → backend/app/application/dtos.py
- `authenticate_admin()` --uses--> `EmployeeRepository`  [INFERRED]
  backend/app/application/auth.py → backend/app/application/ports.py

## Import Cycles
- None detected.

## Communities (65 total, 10 thin omitted)

### Community 0 - "application/reports.py"
Cohesion: 0.16
Nodes (16): MonthlyRecord, MonthlyReport, MonthlySummary, _assemble_monthly(), _attachments_list(), build_employee_month(), build_monthly(), build_range() (+8 more)

### Community 1 - "application/records.py"
Cohesion: 0.14
Nodes (20): delete(), looks_like_allowed_attachment(), NotFoundError, AttachmentStorage, add_attachment(), _attachments_list(), _attachments_save(), delete() (+12 more)

### Community 2 - "MonthlyDashboardPDF.tsx"
Cohesion: 0.06
Nodes (87): adminIconUrl, breakInIconUrl, breakOutIconUrl, clockInIconUrl, clockOutIconUrl, employeeIconUrl, fieldTechLogoUrl, landingTopImageUrl (+79 more)

### Community 3 - "application/employees.py"
Cohesion: 0.19
Nodes (23): EmployeeRead, _apply_cpf(), change_password(), create(), deactivate(), get_all(), get_all_public(), get_one() (+15 more)

### Community 4 - "Guia de Deploy — Ponto_Field em um VPS Linux (Hostinger, AWS EC2 ou outro)"
Cohesion: 0.15
Nodes (13): Atualizar o sistema (nova versão), Automação a partir do Windows (deploy.bat), Comandos úteis, Começar com o banco limpo (antes do go-live), Guia de Deploy — Ponto_Field em um VPS Linux (Hostinger, AWS EC2 ou outro), Passo 3 — Conectar e instalar o Docker, Passo 4 — Colocar o código no servidor, Passo 5 — Configurar as variáveis (.env) (+5 more)

### Community 5 - "RelatorioMensal.tsx"
Cohesion: 0.16
Nodes (24): api, Badge(), BadgeProps, fmtDate(), fmtMin(), fmtMinUnsigned(), ImageLightbox(), Props (+16 more)

### Community 6 - "client.ts"
Cohesion: 0.13
Nodes (18): ApiError, authHeaders(), authToken, downloadFile(), EmployeeCreatePayload, ExportFilter, request(), setAuthToken() (+10 more)

### Community 7 - "application/calendar.py"
Cohesion: 0.15
Nodes (18): add_leave(), add_shifts(), delete(), delete_leave(), delete_shift(), get_all(), get_leaves(), get_shifts() (+10 more)

### Community 8 - "App.tsx"
Cohesion: 0.12
Nodes (23): setOnUnauthorized(), AdminTab, App(), fmtClock(), fmtDateFull(), loadStoredSession(), useNow(), ConfirmHost() (+15 more)

### Community 9 - "Configuracoes.tsx"
Cohesion: 0.13
Nodes (25): Alert(), AlertProps, Avatar(), initials(), Props, EmployeeFormModal(), Props, AlertState (+17 more)

### Community 10 - "routers/calendar.py"
Cohesion: 0.12
Nodes (18): require_auth(), add_leave(), add_shifts(), CalendarDayIn, CalendarDayOut, delete_day(), delete_leave(), delete_shift() (+10 more)

### Community 11 - "application/auth.py"
Cohesion: 0.24
Nodes (8): authenticate_admin(), authenticate_employee(), PreconditionRequired, hash_password(), _is_bcrypt(), needs_rehash(), _to_bytes(), verify_password()

### Community 12 - "package.json"
Cohesion: 0.08
Nodes (23): dependencies, react, react-dom, @react-pdf/renderer, devDependencies, @types/react, @types/react-dom, typescript (+15 more)

### Community 13 - "routers/records.py"
Cohesion: 0.16
Nodes (19): RecordRead, record_to_read(), add_record(), delete_attachment(), _dm(), edit_times(), list_by_employee(), list_pending() (+11 more)

### Community 14 - "index.ts"
Cohesion: 0.14
Nodes (31): Modal(), Props, AccordionGroup(), EmptyGroupState(), GroupFilters(), LeaveModal(), ESCALA_COLOR, FERIAS_COLOR (+23 more)

### Community 15 - "EmployeePortal.tsx"
Cohesion: 0.14
Nodes (25): confirmDialog(), ABONOS, brDate(), EditRecordModal(), IMAGE_EXTS, isImage(), isPdf(), ActionIcon() (+17 more)

### Community 16 - "routers/employees.py"
Cohesion: 0.14
Nodes (16): ensure_self_or_admin(), add_employee(), change_password(), _Deactivate, deactivate_employee(), delete_photo(), download_photo(), get_employee() (+8 more)

### Community 17 - "deps.py"
Cohesion: 0.13
Nodes (13): AppError, ForbiddenError, TooManyRequests, UnauthorizedError, is_admin(), owns(), attachment_storage(), auth_rate_limit() (+5 more)

### Community 18 - "period_stats"
Cohesion: 0.14
Nodes (10): is_closed(), iter_days(), month_range(), period_stats(), RecordLike, week_label(), test_agosto_2026_sem_escala_fecha_em_188h_como_a_folha_oficial(), test_effective_do_periodo_usa_recalculo_nao_valor_persistido_antigo() (+2 more)

### Community 19 - "storage.py"
Cohesion: 0.14
Nodes (6): build_storage(), FileAttachmentStorage, _guess_type(), S3AttachmentStorage, _safe(), _stored_name()

### Community 20 - "dtos.py"
Cohesion: 0.15
Nodes (15): AuthAdminRequest, AuthAdminResponse, AuthEmployeeRequest, AuthEmployeeResponse, BankReport, EmployeePublicRead, EmployeeRename, PendingPunch (+7 more)

### Community 21 - "main.py"
Cohesion: 0.11
Nodes (7): backfill_missing_calculations(), create_db_and_tables(), _ensure_columns(), get_session(), app_error_handler(), lifespan(), security_headers()

### Community 22 - "accounting.py"
Cohesion: 0.13
Nodes (8): active_holidays(), day_type(), has_shift(), reference_minutes(), shift_days(), week_bounds(), week_has_shift(), weekday_reference_override()

### Community 23 - "RelatorioFerias.tsx"
Cohesion: 0.50
Nodes (7): br(), EspelhoCard(), hm(), RelatorioFerias(), ResumoSaldo(), VacationReport, VacationReportItem

### Community 24 - "field_validator"
Cohesion: 0.16
Nodes (5): RecordPatchTimes, RecordRequestEdit, RecordReview, SettingsUpdate, _validate_hhmm_or_empty()

### Community 25 - "DailyRecord"
Cohesion: 0.13
Nodes (4): DailyRecord, Settings, SqlRecordRepository, SqlSettingsRepository

### Community 26 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+9 more)

### Community 27 - "application/activity.py"
Cohesion: 0.15
Nodes (11): list_for_employee_month(), list_recent(), log(), _to_read(), ActivityLogRead, ActivityLogRepository, ActivityLog, SqlActivityLogRepository (+3 more)

### Community 28 - "security.py"
Cohesion: 0.25
Nodes (5): _b64d(), _b64e(), create_token(), decode_token(), _sign()

### Community 29 - "EmployeeProfileUpdate"
Cohesion: 0.20
Nodes (5): _clean_contract(), _clean_email(), _clean_hire_date(), _clean_text(), EmployeeProfileUpdate

### Community 30 - "employee_reference"
Cohesion: 0.17
Nodes (11): employee_reference(), set_boundary_week_by_schedule(), set_shifts(), _com_flag(), test_corte_preserva_dias_anteriores_na_regra_legada(), test_semana_com_escala_sabado_e_fixa_8h_mais_4h(), test_semana_completa_soma_sempre_44h_mesmo_dividida_entre_meses(), test_semana_de_virada_de_mes_fixa_mesmo_com_escala_marcada() (+3 more)

### Community 31 - "RecordRepository"
Cohesion: 0.13
Nodes (14): BankEntry, schedule_tuple(), RecordRepository, SettingsRepository, create(), get_all(), get_by_employee(), list_pending() (+6 more)

### Community 32 - "compute_day"
Cohesion: 0.18
Nodes (14): calendar_kind(), compute_day(), DayResult, partial_deduction(), set_calendar(), test_abono_as_worked_credits_exact_reference_even_if_worked_more(), test_abono_as_worked_credits_exact_reference_even_if_worked_zero(), test_domingo_gera_extra100() (+6 more)

### Community 33 - "conftest.py"
Cohesion: 0.18
Nodes (4): set_leaves(), make_rec(), Rec, reset_domain_globals()

### Community 34 - "export_xlsx.py"
Cohesion: 0.16
Nodes (14): is_on_leave(), _apply_print(), _br_date(), _build_employee_sheet(), build_monthly_csv(), build_monthly_xlsx(), _build_resumo(), _hhmm() (+6 more)

### Community 35 - "time_utils.py"
Cohesion: 0.24
Nodes (4): calc_break_minutes(), calc_overtime(), calc_worked_minutes(), time_to_minutes()

### Community 38 - "routers/reports.py"
Cohesion: 0.12
Nodes (13): get(), root(), employee_repo(), record_repo(), settings_repo(), list_employees(), list_employees_public(), afd_export() (+5 more)

### Community 39 - "backup.sh script"
Cohesion: 0.33
Nodes (3): backup.sh script, reset-db.sh script, update.sh script

### Community 40 - "Employee"
Cohesion: 0.23
Nodes (5): find_by_photo(), Employee, SqlEmployeeRepository, _check_not_revoked(), get_identity_flexible()

### Community 41 - "MeuEspelho.tsx"
Cohesion: 0.20
Nodes (13): alertDialog(), DialogOptions, DialogRequest, brDate(), hm(), hmSigned(), MeuEspelho(), MONTHS (+5 more)

### Community 48 - "Ponto Field"
Cohesion: 0.17
Nodes (12): 🏗️ Arquitetura, Calendário que muda o cálculo, 🧮 Como o cálculo funciona, ⚙️ Configuração, 📦 Deploy, 📌 O que é, 🎨 Personalização visual, Ponto Field (+4 more)

### Community 49 - "routers/settings.py"
Cohesion: 0.27
Nodes (5): SettingsRead, to_read(), update(), get_settings(), update_settings()

### Community 50 - "EmployeeCreate"
Cohesion: 0.22
Nodes (4): EmployeeCreate, EmployeePasswordChange, EmployeePasswordSet, _validate_password()

### Community 51 - "cpf.py"
Cohesion: 0.33
Nodes (3): is_valid(), mask(), normalize()

### Community 52 - "export_afd.py"
Cohesion: 0.47
Nodes (3): build_afd(), _num(), _txt()

### Community 53 - "README.md"
Cohesion: 0.33
Nodes (3): Como rodar o Ponto Field localmente, Terminal 1 — Backend, Terminal 2 — Frontend

### Community 54 - "Migrando do Railway (produção atual) para este servidor"
Cohesion: 0.33
Nodes (6): 1. Baixe o banco com `pg_dump`, 2. Converta para SQLite no servidor novo, 3. Baixe os anexos/fotos, 4. Coloque os arquivos no servidor novo, 5. Depois de subir (Passo 6) e conferir que está tudo certo, Migrando do Railway (produção atual) para este servidor

### Community 55 - "night_minutes"
Cohesion: 0.40
Nodes (3): _abs_interval(), night_minutes(), _overlap()

### Community 57 - "Ajustes de performance no Railway (produção atual)"
Cohesion: 0.40
Nodes (5): Ajustes de performance no Railway (produção atual), Decidido, O que já foi feito, Pendente / a avaliar, Recursos órfãos identificados (seguros para remover)

### Community 59 - "week_crosses_month"
Cohesion: 0.50
Nodes (3): week_crosses_month(), test_semana_de_virada_de_mes_usa_referencia_fixa(), test_semana_interna_ao_mes_nao_e_afetada_pela_regra_de_virada()

### Community 60 - "Passo 1 — Criar o servidor (AWS EC2 — veja a alternativa Hostinger logo abaixo)"
Cohesion: 0.67
Nodes (3): Alternativa — VPS da Hostinger, Elastic IP (recomendado), Passo 1 — Criar o servidor (AWS EC2 — veja a alternativa Hostinger logo abaixo)

### Community 61 - "Passo 2 — Definir o hostname (DNS)"
Cohesion: 0.67
Nodes (3): Opção A — Subdomínio grátis (DuckDNS) — recomendado para começar, Opção B — Domínio próprio (ex.: ponto.fieldtechnology.com.br), Passo 2 — Definir o hostname (DNS)

### Community 62 - "Passo 8 — Backup automático (importante!)"
Cohesion: 0.67
Nodes (3): Passo 8.1 — Cópia off-site no S3 (recomendado), Passo 8 — Backup automático (importante!), Restaurar um backup

### Community 63 - "🚀 Rodando localmente"
Cohesion: 0.67
Nodes (3): Backend, Frontend (em outro terminal), 🚀 Rodando localmente

### Community 64 - "✨ Funcionalidades"
Cohesion: 0.67
Nodes (3): ✨ Funcionalidades, Para o colaborador, Para o gestor

## Knowledge Gaps
- **3 isolated node(s):** `@types/react`, `@types/react-dom`, `typescript`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 333 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_ensure_columns()` connect `main.py` to `Guia de Deploy — Ponto_Field em um VPS Linux (Hostinger, AWS EC2 ou outro)`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 33 inferred relationships involving `EmployeeRepository` (e.g. with `authenticate_admin()` and `authenticate_employee()`) actually correct?**
  _`EmployeeRepository` has 33 INFERRED edges - model-reasoned connections that need verification._
- **What connects `@types/react`, `@types/react-dom`, `typescript` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `application/records.py` be split into smaller, more focused modules?**
  _Cohesion score 0.14082503556187767 - nodes in this community are weakly interconnected._
- **Why does `Atualizar o sistema (nova versão)` connect `Guia de Deploy — Ponto_Field em um VPS Linux (Hostinger, AWS EC2 ou outro)` to `main.py`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `DailyRecord` (e.g. with `add_attachment()` and `_attachments_list()`) actually correct?**
  _`DailyRecord` has 23 INFERRED edges - model-reasoned connections that need verification._
- **Should `MonthlyDashboardPDF.tsx` be split into smaller, more focused modules?**
  _Cohesion score 0.05623762376237624 - nodes in this community are weakly interconnected._