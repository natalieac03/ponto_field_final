# Graph Report - Field_Ponto  (2026-11-30)

## Corpus Check
- 103 files · ~554,676 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 12 file(s) not represented in the graph (top: (none) 6, .example 2, .Dockerfile 2)

## Summary
- 1077 nodes · 3031 edges · 48 communities (38 shown, 10 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 305 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e132e6b1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- application/reports.py
- application/records.py
- MonthlyDashboardPDF.tsx
- application/employees.py
- Guia de Deploy — Ponto_Field na AWS (EC2)
- RelatorioMensal.tsx
- index.ts
- application/calendar.py
- App.tsx
- Configuracoes.tsx
- routers/calendar.py
- routers/auth.py
- package.json
- assets.ts
- Calendario.tsx
- EmployeePortal.tsx
- routers/employees.py
- deps.py
- period_stats
- storage.py
- dtos.py
- main.py
- accounting.py
- Modal
- field_validator
- ActivityLog
- compilerOptions
- application/activity.py
- security.py
- EmployeeProfileUpdate
- employee_reference
- ensure_self_or_admin
- compute_day
- conftest.py
- _build_employee_sheet
- time_utils.py
- RecordCreate
- ratelimit.py
- database.py
- backup.sh script
- auth_rate_limit
- list_leaves
- vite-env.d.ts
- docker-entrypoint.sh
- restore.sh
- setup-server.sh

## God Nodes (most connected - your core abstractions)
1. `EmployeeRepository` - 45 edges
2. `DailyRecord` - 39 edges
3. `RecordRepository` - 36 edges
4. `get()` - 34 edges
5. `NotFoundError` - 32 edges
6. `EmployeePortal()` - 29 edges
7. `react` - 28 edges
8. `SettingsRepository` - 23 edges
9. `App()` - 23 edges
10. `schedule_tuple()` - 22 edges

## Surprising Connections (you probably didn't know these)
- `Atualizar o sistema (nova versão)` --references--> `_ensure_columns()`  [INFERRED]
  docs/DEPLOY.md → backend/app/infrastructure/database.py
- `_to_read()` --uses--> `ActivityLog`  [INFERRED]
  backend/app/application/activity.py → backend/app/domain/models.py
- `authenticate_employee()` --uses--> `EmployeeRepository`  [INFERRED]
  backend/app/application/auth.py → backend/app/application/ports.py
- `authenticate_admin()` --uses--> `EmployeeRepository`  [INFERRED]
  backend/app/application/auth.py → backend/app/application/ports.py
- `add_shifts()` --uses--> `Employee`  [INFERRED]
  backend/app/application/calendar.py → backend/app/domain/models.py

## Import Cycles
- None detected.

## Communities (48 total, 10 thin omitted)

### Community 0 - "application/reports.py"
Cohesion: 0.05
Nodes (51): BankEntry, BankReport, MonthlyRecord, MonthlyReport, MonthlySummary, PendingPunch, SettingsRead, schedule_tuple() (+43 more)

### Community 1 - "application/records.py"
Cohesion: 0.07
Nodes (44): RecordRead, looks_like_allowed_attachment(), NotFoundError, RecordRepository, add_attachment(), _attachments_list(), _attachments_save(), backfill_missing_calculations() (+36 more)

### Community 2 - "MonthlyDashboardPDF.tsx"
Cohesion: 0.08
Nodes (66): AgendaColaboradorPDF(), COLS, CATEGORY_ABBR, CATEGORY_BG, CATEGORY_COLOR, CATEGORY_LEGEND, CategoryLegend(), arc() (+58 more)

### Community 3 - "application/employees.py"
Cohesion: 0.08
Nodes (33): is_valid(), mask(), normalize(), EmployeeRead, _apply_cpf(), change_password(), create(), deactivate() (+25 more)

### Community 4 - "Guia de Deploy — Ponto_Field na AWS (EC2)"
Cohesion: 0.04
Nodes (42): Atualizar o sistema (nova versão), Automação a partir do Windows (deploy.bat), Comandos úteis, Começar com o banco limpo (antes do go-live), Elastic IP (recomendado), Guia de Deploy — Ponto_Field na AWS (EC2), Opção A — Subdomínio grátis (DuckDNS) — recomendado para começar, Opção B — Domínio próprio (ex.: ponto.fieldtechnology.com.br) (+34 more)

### Community 5 - "RelatorioMensal.tsx"
Cohesion: 0.15
Nodes (29): api, Badge(), BadgeProps, fmtDate(), fmtMin(), fmtMinUnsigned(), alertDialog(), StatCard() (+21 more)

### Community 6 - "index.ts"
Cohesion: 0.10
Nodes (29): ApiError, authHeaders(), authToken, downloadFile(), EmployeeCreatePayload, ExportFilter, request(), setAuthToken() (+21 more)

### Community 7 - "application/calendar.py"
Cohesion: 0.14
Nodes (18): add_leave(), add_shifts(), delete(), delete_leave(), delete_shift(), get_all(), get_shifts(), import_year() (+10 more)

### Community 8 - "App.tsx"
Cohesion: 0.11
Nodes (25): setOnUnauthorized(), AdminTab, App(), fmtClock(), fmtDateFull(), loadStoredSession(), useNow(), ConfirmHost() (+17 more)

### Community 9 - "Configuracoes.tsx"
Cohesion: 0.13
Nodes (25): Alert(), AlertProps, Avatar(), initials(), Props, EmployeeFormModal(), Props, AlertState (+17 more)

### Community 10 - "routers/calendar.py"
Cohesion: 0.13
Nodes (17): require_auth(), add_leave(), add_shifts(), CalendarDayIn, CalendarDayOut, delete_day(), delete_leave(), delete_shift() (+9 more)

### Community 11 - "routers/auth.py"
Cohesion: 0.16
Nodes (13): authenticate_admin(), authenticate_employee(), AuthAdminRequest, AuthAdminResponse, AuthEmployeeRequest, AuthEmployeeResponse, _is_bcrypt(), needs_rehash() (+5 more)

### Community 12 - "package.json"
Cohesion: 0.08
Nodes (23): dependencies, react, react-dom, @react-pdf/renderer, devDependencies, @types/react, @types/react-dom, typescript (+15 more)

### Community 13 - "assets.ts"
Cohesion: 0.16
Nodes (21): adminIconUrl, breakInIconUrl, breakOutIconUrl, clockInIconUrl, clockOutIconUrl, employeeIconUrl, fieldTechLogoUrl, landingTopImageUrl (+13 more)

### Community 14 - "Calendario.tsx"
Cohesion: 0.22
Nodes (21): confirmDialog(), AccordionGroup(), EmptyGroupState(), GroupFilters(), ESCALA_COLOR, FERIAS_COLOR, fmtDeduct(), iso() (+13 more)

### Community 15 - "EmployeePortal.tsx"
Cohesion: 0.15
Nodes (22): ImageLightbox(), Props, IMAGE_EXTS, isImage(), isPdf(), ActionIcon(), brkDuration(), calcWorked() (+14 more)

### Community 16 - "routers/employees.py"
Cohesion: 0.15
Nodes (13): add_employee(), change_password(), _Deactivate, deactivate_employee(), delete_photo(), _log_emp(), reactivate_employee(), remove_employee() (+5 more)

### Community 17 - "deps.py"
Cohesion: 0.15
Nodes (12): UnauthorizedError, activity_repo(), attachment_storage(), _check_not_revoked(), employee_repo(), get_identity(), get_identity_flexible(), _identity_from_token() (+4 more)

### Community 18 - "period_stats"
Cohesion: 0.14
Nodes (9): partial_deduction(), is_closed(), iter_days(), period_stats(), RecordLike, week_label(), test_agosto_2026_sem_escala_fecha_em_188h_como_a_folha_oficial(), test_effective_do_periodo_usa_recalculo_nao_valor_persistido_antigo() (+1 more)

### Community 19 - "storage.py"
Cohesion: 0.14
Nodes (6): build_storage(), FileAttachmentStorage, _guess_type(), S3AttachmentStorage, _safe(), _stored_name()

### Community 20 - "dtos.py"
Cohesion: 0.14
Nodes (10): EmployeePasswordChange, EmployeePasswordSet, EmployeePublicRead, EmployeeRename, RecordPatchBreak, RecordPatchExit, RecordPatchNote, _validate_password() (+2 more)

### Community 21 - "main.py"
Cohesion: 0.12
Nodes (6): AppError, PreconditionRequired, TooManyRequests, app_error_handler(), root(), security_headers()

### Community 22 - "accounting.py"
Cohesion: 0.12
Nodes (10): _abs_interval(), calendar_kind(), DayResult, has_shift(), night_minutes(), _overlap(), reference_minutes(), shift_days() (+2 more)

### Community 23 - "Modal"
Cohesion: 0.20
Nodes (15): Modal(), Props, LeaveModal(), ABONOS, brDate(), EditRecordModal(), downloadVacationPdf(), br() (+7 more)

### Community 24 - "field_validator"
Cohesion: 0.16
Nodes (5): RecordPatchTimes, RecordRequestEdit, RecordReview, SettingsUpdate, _validate_hhmm_or_empty()

### Community 25 - "ActivityLog"
Cohesion: 0.17
Nodes (4): ActivityLog, Settings, SqlActivityLogRepository, SqlSettingsRepository

### Community 26 - "compilerOptions"
Cohesion: 0.11
Nodes (17): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleResolution, noEmit (+9 more)

### Community 27 - "application/activity.py"
Cohesion: 0.22
Nodes (8): list_for_employee_month(), list_recent(), log(), _to_read(), ActivityLogRead, ActivityLogRepository, recent_activity(), update_settings()

### Community 28 - "security.py"
Cohesion: 0.27
Nodes (5): _b64d(), _b64e(), create_token(), decode_token(), _sign()

### Community 29 - "EmployeeProfileUpdate"
Cohesion: 0.15
Nodes (6): _clean_contract(), _clean_email(), _clean_hire_date(), _clean_text(), EmployeeCreate, EmployeeProfileUpdate

### Community 30 - "employee_reference"
Cohesion: 0.16
Nodes (10): employee_reference(), set_shifts(), week_crosses_month(), test_semana_com_escala_sabado_e_fixa_8h_mais_4h(), test_semana_completa_soma_sempre_44h_mesmo_dividida_entre_meses(), test_semana_de_virada_de_mes_fixa_mesmo_com_escala_marcada(), test_semana_de_virada_de_mes_usa_referencia_fixa(), test_semana_interna_ao_mes_nao_e_afetada_pela_regra_de_virada() (+2 more)

### Community 31 - "ensure_self_or_admin"
Cohesion: 0.24
Nodes (8): ForbiddenError, ensure_self_or_admin(), is_admin(), owns(), require_admin(), employee_activity(), download_photo(), get_employee()

### Community 32 - "compute_day"
Cohesion: 0.26
Nodes (10): compute_day(), set_calendar(), test_abono_as_worked_credits_exact_reference_even_if_worked_more(), test_abono_as_worked_credits_exact_reference_even_if_worked_zero(), test_domingo_gera_extra100(), test_falta_injustificada_gera_debito_cheio(), test_feriado_nao_facultativo_gera_extra100(), test_folga_zera_referencia() (+2 more)

### Community 33 - "conftest.py"
Cohesion: 0.17
Nodes (4): set_leaves(), make_rec(), Rec, reset_domain_globals()

### Community 34 - "_build_employee_sheet"
Cohesion: 0.24
Nodes (9): active_holidays(), day_type(), is_on_leave(), weekday_reference_override(), _build_employee_sheet(), build_monthly_csv(), _hhmm(), _period_days() (+1 more)

### Community 35 - "time_utils.py"
Cohesion: 0.24
Nodes (4): calc_break_minutes(), calc_overtime(), calc_worked_minutes(), time_to_minutes()

### Community 38 - "database.py"
Cohesion: 0.33
Nodes (3): create_db_and_tables(), _ensure_columns(), get_session()

### Community 39 - "backup.sh script"
Cohesion: 0.33
Nodes (3): backup.sh script, reset-db.sh script, update.sh script

## Knowledge Gaps
- **3 isolated node(s):** `@types/react`, `@types/react-dom`, `typescript`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 316 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `_ensure_columns()` connect `database.py` to `Guia de Deploy — Ponto_Field na AWS (EC2)`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 32 inferred relationships involving `EmployeeRepository` (e.g. with `authenticate_admin()` and `authenticate_employee()`) actually correct?**
  _`EmployeeRepository` has 32 INFERRED edges - model-reasoned connections that need verification._
- **What connects `@types/react`, `@types/react-dom`, `typescript` to the rest of the system?**
  _3 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `application/reports.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05083986562150056 - nodes in this community are weakly interconnected._
- **Why does `Atualizar o sistema (nova versão)` connect `Guia de Deploy — Ponto_Field na AWS (EC2)` to `database.py`?**
  _High betweenness centrality (0.052) - this node is a cross-community bridge._
- **Are the 22 inferred relationships involving `DailyRecord` (e.g. with `add_attachment()` and `_attachments_list()`) actually correct?**
  _`DailyRecord` has 22 INFERRED edges - model-reasoned connections that need verification._
- **Should `application/records.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07198879551820728 - nodes in this community are weakly interconnected._