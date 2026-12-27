# ADR-007 — Phase 2, wave 2: Comissoes and Documentacao da Unidade DocTypes renamed to the `Gestor` prefix

- Status: accepted (L5 approved by the owner on 2026-12-07, run on a fresh production copy (backup of 2026-12-03); ADR accepted by the owner on 2026-12-07)
- Date: 2026-12-03
- Map approved by the owner on 2026-12-03.

## Context

[ADR-006](adr-006-phase-2-indicator-doctypes.md) renamed the ten Indicadores DocTypes (wave 1, L5 approved). The
standard ([naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md), "Domain prefixes" and "Renaming persisted names") gives this app the
`Gestor` prefix: DocTypes are English, ASCII, singular Title Case, and child tables end in `Item`. The pt-BR names stay
as Desk labels through `translations/pt-BR.csv`.

## Decision

Eight DocTypes in one wave: the four committee registry DocTypes and the four DocTypes of the `Documentacao da Unidade`
module. The remaining committee DocTypes (`Reuniao de Comissao`, `Comissao Pauta Item`, `Comissao Reuniao
Participante`, `Membros de Comissao`, `Comissao Membro`) are wave 3; their Link fields to the renamed DocTypes now point
to the new names (in the JSON and, on the site, through `rename_doc`). The Module Def `Documentacao da Unidade`, the
Workspace names, fieldnames, stored values and naming series keep their names.

| Old DocType | New DocType | Folder | pt-BR label |
| --- | --- | --- | --- |
| Categoria de Comissao | Gestor Committee Category | `comissoes/doctype/gestor_committee_category` | Categoria de Comissão |
| Tipo de Comissao | Gestor Committee Type | `comissoes/doctype/gestor_committee_type` | Tipo de Comissão |
| Comissao Regimento Alteracao (child) | Gestor Committee Bylaw Change Item | `comissoes/doctype/gestor_committee_bylaw_change_item` | Comissão Regimento Alteração |
| Mandato de Comissao | Gestor Committee Term | `comissoes/doctype/gestor_committee_term` | Mandato de Comissão |
| Documentacao da Unidade | Gestor Unit Document | `documentacao_da_unidade/doctype/gestor_unit_document` | Documentação da Unidade |
| Tipo de Documento da Unidade | Gestor Unit Document Type | `documentacao_da_unidade/doctype/gestor_unit_document_type` | Tipo de Documento da Unidade |
| Configuracoes Documentos da Unidade (Single) | Gestor Unit Document Settings | `documentacao_da_unidade/doctype/gestor_unit_document_settings` | Configurações Documentos da Unidade |
| Destinatarios Vencimento Documento (child) | Gestor Unit Document Expiry Recipient Item | `documentacao_da_unidade/doctype/gestor_unit_document_expiry_recipient_item` | Destinatários Vencimento Documento |

None of the eight is submittable (checked in the JSON and on the site), so the `amended_from` lesson of wave 1 does not
apply. Naming series: `CATCOM-.#####`, `TPCOM-.#####`, `MC-.YYYY.-.#####` and `DU-.YYYY.-.#####` do not contain the
DocType name, so the `tabSeries` counters keep working (L3: unchanged); `Gestor Unit Document Type` is named by field.

### Patch `pulse_gestor.patches.s04_rename_committee_and_unit_document_doctypes` (`[pre_model_sync]`)

`s03` is taken by the open PR #19 (sync of the naming series), so this patch is `s04`. Registered after the legacy
rename `rename_configuracoes_documentos_da_unidade` (`Configuracoes Pulse Gestor` -> `Configuracoes Documentos da
Unidade`), so a very old site is first brought to the name this patch expects. Same mechanics as `s02`: exact check
(`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized), rename when only the old name exists, skip
when only the new one exists, stop when both exist; developer mode off inside the patch.

Checklist of `naming-conventions.md` ("Renaming persisted names"):

| Item | Status |
| --- | --- |
| Table rename, DocField/DocPerm rows, child `parent` | done by `rename_doc` (L3: counts and rows identical) |
| `parenttype` of child rows (`assinatura_eletronica` ADR-007) | done by the patch for every Table field of each renamed parent (L3: 3 bylaw rows and 6 recipient rows under the new parenttype) |
| Single `Gestor Unit Document Settings`: `tabSingles` rows | moved by the DocType `after_rename`; the patch moves any leftover and the `name` value (L3: 8 values identical) |
| Single child rows: `parent` (the Single's document name is the DocType name; rename_doc keeps the old `parent`) | done by the patch (L3: 6 rows, `parent` and `parenttype` = new name; `get_single` returns the 6 rows) |
| Records pointing to the Single by name: Version `docname`, Comment/ToDo/Communication/Activity Log `reference_name`, File `attached_to_name`, DocShare, Document Follow | done by the patch (L3: 4 Versions, 1 Comment, 1 File) |
| Link/Table `options` (DocField, Custom Field, Property Setter), incl. wave 3 `Reuniao de Comissao`/`Membros de Comissao` | done by `rename_doc` and the JSON (L3: 9 DocField options, Custom Field Link on ToDo) |
| DocType `links` (connections) | JSON in the repository; synced |
| Property Setters `doc_type`, Custom Fields, Custom DocPerm | done by `rename_doc` (L3: 1 Property Setter, 1 Custom Field, 10 Custom DocPerm) |
| Link-to-DocType values: Version, Comment, File, ToDo, Report, Number Card, Dashboard Chart, Notification, Email Queue, Communication | done by `rename_doc` (L3) |
| Workspace links and shortcuts (Dynamic Link), `Gestor` and `ERPNext Settings` | done by `rename_doc`; `setup/gestor_links.json` and `setup/settings_workspace.py` use the new names, so `after_migrate` writes no duplicate (L3: 8 links, 4 shortcuts, same count) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart `filters_json` | done by the patch (exact-value JSON replace). New against `s02`: values under the keys that reference a Workspace block by label (`card_name`, `shortcut_name`, `number_card_name`, `chart_name`, `quick_list_name`, `custom_block_name`, `onboarding_name`, `label`) are never replaced, because a Card Break or shortcut label may equal a DocType name and the block would lose its card (L3: seeded Workspace with `card_name` = `Tipo de Comissao` kept) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document | done by the patch (L3: 31 user settings, 1 List View Settings, 1 Deleted Document) |
| Fixtures `number_card.json` (`document_type`, `filters_json`), `notification.json` (`document_type`) | updated to the new names; fixtures are imported with `force=True` after the patch, so the old names would come back otherwise. The `module` values stay (`Documentacao da Unidade` is the Module Def) |
| Standard Number Card `Gestor Active Mandates` (`document_type`, `filters_json`) | JSON updated and `modified` bumped |
| Scheduler/task constants | `tasks.py` `DOCTYPE`, the settings read in `send_expiry_notices`; `comissoes/dashboard.py` `COMMITTEE_TERM` and the type lookup; `setup/install.py` (`ensure_settings`, `sync_alert_days`); `signature_profiles.py`; print macros (`templates/print/comissoes_macros.html`); the `Gestor Committee Activities` report (SQL table names, filter options) |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output; search the production site before L5 |
| Standard JSON `modified` bumped | done (eight DocTypes, `Reuniao de Comissao`, `Membros de Comissao`, Number Card `Gestor Active Mandates`) |
| `__Auth` (Password fields) | not applicable |

Side effect, from Frappe and not from the rename: when a DocType with a `naming_series` field and existing records is
reloaded from a changed JSON, `DocType.before_reload` (`preserve_naming_series_options_in_property_setter`) writes
Property Setters `naming_series.options` and `naming_series.default` with the JSON values. L3 shows two such rows for
`Gestor Unit Document` (`DU-.YYYY.-.#####`); the values equal the JSON, so the form is unchanged. Not isolated by a
control run (read from the Frappe source).

### Code and compatibility

Folders and controllers moved (class names `GestorCommitteeCategory`, ...). None of the eight modules has a whitelisted
endpoint and no repository imports their module paths, so no alias is kept at the old paths (unlike wave 1). User
messages and labels in pt-BR are unchanged.

Legacy patches are not edited:

- `rename_configuracoes_documentos_da_unidade` (`[pre_model_sync]`, before `s04`): imports no module of these
  DocTypes; on a site still on `Configuracoes Pulse Gestor` it renames to the old name and `s04` continues from there;
  elsewhere it is a no-op.
- `v0_4_0_empresa_no_tipo_de_comissao` (`[post_model_sync]`) calls `frappe.db.has_column("Tipo de Comissao", ...)`,
  which raises when the table is missing. On a fresh install it never runs (every patch is recorded at install); on an
  upgrade it is already recorded on every site at `main` 1.0.2 (it is in `main`'s `patches.txt`; recorded on
  `dev.localhost` too). A site that has not run it must first migrate to the previous release (same rule as ADR-006).

## Consumers

No repository of the set (`develop` of assinatura_eletronica, bhcl_site, bhcl_theme, busca_cnpj, clm,
integracoes_customizadas, pdf_ocr, pulse_finance, pulse_process, rh_brasil; `pulse_point` local checkout) nor
`pulse_mobile` (HEAD) cites the eight names or their module paths (grep, 2026-12-03). Only
`LEDGER.md` of the standardization (now in `pulse_platform`) lists the wave as "map to be approved"; update it after the merge.
`pulse_platform` (dev-data seeders) is not checked out on this bench and was not searched.

## Verification ladder

Evidence in the PR (2026-12-03, `dev.localhost`, a local production copy, Frappe 15).

- [x] L0: pre-commit (ruff, ruff-format, prettier, eslint, JSON/AST checks) passed, compileall OK, JSON parse 45
  files, grep of old literals (left only in legacy patches, `patches.txt`, `s04` and its test, ADRs/CHANGELOG, and the
  Module Def / Workspace name `Documentacao da Unidade`), semgrep 0 findings on the branch and on `develop` (delta 0).
- [x] L2 (on `dev.localhost`, not on an empty CI site): `run-tests --app pulse_gestor` 87 tests, 1 error
  (`TestComissoesPrintFormats.setUpClass`, Employee mandatory fields on the site); the control run on `develop` (78
  tests) fails the same way, so it belongs to the site.
- [x] L3: production data (5 categories, 29 types, 2 terms, 37 documents, 13 document types, Single with 6 recipient
  rows) plus seeds on `develop` code (category, type with 3 bylaw rows, term, deleted category, Property Setter, Custom
  Field Link on ToDo, List View Settings, Comment and File on the Single, ToDo, saved Report, Dashboard Chart,
  Workspace whose card label equals an old name, disabled Server Script). After `migrate`: 269 rows citing an old name
  before, 0 after; every snapshot section equal with old names mapped except the four expected ones (Number Card
  `filters_json` and saved Report `json` rewritten by the patch; the two `naming_series` Property Setters above); the
  seeded Workspace kept `card_name`; the Server Script was listed.
- [x] L4: second `migrate` identical (0 differing sections); restore of the "before" dump: table set equal to the dump
  (1255 objects) and snapshot identical to "before" (0); `migrate` after the restore identical to the first (0).
- [ ] L5: **pending** (human staging). Before it, search the production site for Server Scripts, Client Scripts,
  Notifications and query Reports that cite the old names (the patch prints them) and run the SQL list of the PR.

## Rollback

Restore the pre-migrate backup and deploy the previous release. There is no reverse patch.
