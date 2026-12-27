# ADR-006 — Phase 2, wave 1: Indicadores DocTypes renamed to the `Gestor` prefix

- Status: accepted (L5 approved by the owner on 2026-12-03, run on a local production copy; ADR accepted by the owner on 2026-12-03)
- Date: 2026-12-02
- Map and prefix approved by the owner on 2026-12-02.

## Context

[ADR-004](adr-004-language-and-naming-standardization.md) left the persisted names for Phase 2 and
[ADR-005](adr-005-persisted-names-phase-2-wave-2.md) renamed the Reports, Print Formats and Number Cards. The standard
([naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md), "Domain prefixes" and "Renaming persisted names") gives this app the `Gestor` prefix:
DocTypes are English, ASCII, singular Title Case, and child tables end in `Item`. The pt-BR names stay as Desk labels
through `translations/pt-BR.csv` (same words as before, with their accents).

## Decision

The ten DocTypes of the `Indicadores` module in one wave (children and parents together). The Comissoes and
Documentacao da Unidade DocTypes are later waves; the roles `Pulse Gestor Manager`/`Pulse Gestor Viewer` keep their
names (out of scope). `AGENTS.md` now documents `Gestor ` as the DocType prefix of the app.

| Old DocType | New DocType | Folder | pt-BR label |
| --- | --- | --- | --- |
| Atendimento Medico Diario (submittable) | Gestor Daily Medical Attendance | `gestor_daily_medical_attendance` | Atendimento Médico Diário |
| Atendimento Medico Diario Especialidade (child) | Gestor Daily Medical Attendance Specialty Item | `gestor_daily_medical_attendance_specialty_item` | Atendimento Médico Diário Especialidade |
| Classificacao de Risco Diaria (submittable) | Gestor Daily Risk Classification | `gestor_daily_risk_classification` | Classificação de Risco Diária |
| Classificacao Diaria Nivel (child) | Gestor Daily Risk Classification Level Item | `gestor_daily_risk_classification_level_item` | Classificação Diária Nível |
| Especialidade | Gestor Medical Specialty | `gestor_medical_specialty` | Especialidade |
| Protocolo de Triagem | Gestor Triage Protocol | `gestor_triage_protocol` | Protocolo de Triagem |
| Protocolo Nivel (child) | Gestor Triage Protocol Level Item | `gestor_triage_protocol_level_item` | Protocolo Nível |
| Unidade Especialidade Vigencia | Gestor Unit Specialty Period | `gestor_unit_specialty_period` | Unidade Especialidade Vigência |
| Vigencia Especialidade (child) | Gestor Unit Specialty Period Item | `gestor_unit_specialty_period_item` | Vigência Especialidade |
| Unidade Protocolo Vigencia | Gestor Unit Triage Protocol Period | `gestor_unit_triage_protocol_period` | Unidade Protocolo Vigência |

Fieldnames, stored values (`Rascunho`/`Enviado`), naming series (`ATD-`, `CRD-`, `UEV-`, `UPV-`), the Module Def
`Indicadores` and the Python function names keep their names; they are other waves.

### Patch `pulse_gestor.patches.s02_rename_indicator_doctypes` (`[pre_model_sync]`)

Registered after the legacy renames (`v0_2_6_rename_indicadores_doctypes`, `v0_9_0_atendimento_medico_diario`), so a
site still on a legacy name is first brought to the name this patch expects.

- For each pair: `frappe.rename_doc("DocType", old, new, force=True)` when the old name exists exactly
  (`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized, as in `v0_2_6_rename_indicadores_doctypes`)
  and the new one does not; skip when only the new one exists; stop with an error when both exist (manual merge).
  Developer mode is switched off inside the patch so `rename_doc` never exports JSON under the old folder names.
- Then, idempotent steps that move only rows still carrying an old name (checklist below).

Checklist of `naming-conventions.md` ("Renaming persisted names"):

| Item | Status |
| --- | --- |
| Table rename, DocField/DocPerm rows, child `parent` | done by `rename_doc` (L3: counts and rows identical) |
| `parenttype` of child rows (the bug found in `assinatura_eletronica` ADR-007) | done by the patch for every Table field of each renamed parent, standard and custom (L3: all child rows joined to their parent under the new `parenttype`) |
| Link/Table `options` (DocField, Custom Field, Property Setter) | done by `rename_doc` (L3: Custom Field Link on ToDo) |
| DocType `links` (connections, `Gestor Triage Protocol` -> period) | JSON in the repository; synced |
| Property Setters `doc_type` | done by `rename_doc` (L3) |
| Custom Fields (`dt`/`options`) | done by `rename_doc` (L3); this app ships no Custom Field on these DocTypes |
| Custom DocPerm (incl. the Data Import permission of `ensure_classification_import_permissions`) | done by `rename_doc` (L3) |
| Link-to-DocType values: Version, Comment, File, ToDo, Report `ref_doctype`, Number Card / Dashboard Chart `document_type`, Notification `document_type`, Data Import, Kanban Board | done by `rename_doc` (L3 for Version, Comment, File, ToDo, Report, Number Card, Dashboard Chart, Notification) |
| Workspace links and shortcuts (Dynamic Link) | done by `rename_doc`; `setup/gestor_links.json` uses the new names, so `ensure_pulse_gestor_workspace` writes no duplicate (L3) |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart `filters_json` and `dynamic_filters_json` | done by the patch (exact-value JSON replace) (L3) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document | done by the patch (L3 for the first three that had rows, and Deleted Document) |
| Singles, `__Auth` | not applicable (no Single, no Password field) |
| Submittable DocTypes: docstatus, `amended_from`, naming series | docstatus kept (L3: distribution identical); the two DocTypes have **no** `amended_from` field (in the JSON and on the site), so there is no amendment chain to keep: a cancelled entry is replaced by a new one for the same date; `tabSeries` counters unchanged (L3) |
| Standard Reports (`ref_doctype`) | JSON updated and `modified` bumped; also rewritten on the site by `rename_doc` |
| Fixtures (`number_card.json`, `notification.json`, `custom_field.json`, `role.json`) | checked: none cites these DocTypes; not applicable |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output; search the production site before L5 |
| Standard JSON `modified` bumped | done (ten DocTypes, two Reports) |

### Code

Folders and controllers moved (class names `GestorDailyMedicalAttendance`, ...); Link/Table options, the DocType link
of `Gestor Triage Protocol`, the two Script Reports (SQL table names, `ref_doctype`, filter options),
`setup/install.py` (`INDICATORS_ENTRY_DOCTYPE` and the backfills), `setup/gestor_links.json`, form and list JS, and
tests (`tests/test_validate_flows.py` dotted paths, `tests/test_whitelist_argument_hints.py`). User messages and labels
in pt-BR are unchanged.

Compatibility:

- `indicadores/doctype/atendimento_medico_diario/atendimento_medico_diario.py` and
  `indicadores/doctype/classificacao_de_risco_diaria/classificacao_de_risco_diaria.py` stay as thin deprecated
  aliases (folders without JSON, ignored by the model sync) re-exporting the same function objects, so the old
  whitelisted paths `...fetch_validity_and_specialties` and `...fetch_protocol_and_levels` keep the same whitelist and
  permission check (cached browser assets). Remove after grepping every repository of the set and `pulse_mobile`.
- Legacy patches are not edited and import no module of these DocTypes. `v0_2_6_rename_indicadores_doctypes` and
  `v0_9_0_atendimento_medico_diario` (`[pre_model_sync]`) run before `s02` and work on any site. The legacy
  `[post_model_sync]` patches `v0_2_6_remove_triagem_fields` and `v0_9_0_remove_metas_e_setor_especialidades` call
  `frappe.db.has_column` on the old names: on a fresh install they never run (all patches are recorded at install);
  on an upgrade they are already recorded on every site at `main` 1.0.2 (both are in `main`'s `patches.txt`; on the
  `dev` site too). A site that has not run them must first migrate to the previous release.

## Consumers

No repository of the set (`origin/develop` of assinatura_eletronica, bhcl_site, busca_cnpj, clm, integracoes_customizadas,
pdf_ocr, pulse_finance, pulse_process, rh_brasil, theme_bhcl_erp_next) nor `pulse_mobile` (HEAD) cites the ten names or
their module paths (grep, 2026-12-02). `pulse_platform/tools/dev-data/seeders/pulse_gestor.py` (a dev-data seeding tool,
not an app) still creates records under the old names and needs a follow-up there.

## Verification ladder

Evidence (2026-12-02, local `dev` site, Frappe 15.128.0); the full numbers and the L5 SQL list are in the PR.

- [x] L0: ruff check/format, compileall, JSON parse (45 files), grep of old literals (left only in the legacy patches,
  `patches.txt`, the compat aliases, `s02` and its test, and pt-BR labels), semgrep 0 findings on the branch and on
  `develop` (delta 0).
- [x] L1/L2 (on `dev`, not on an empty CI site): `bench run-tests --app pulse_gestor` 78 tests, 1 error in
  `test_print_formats.TestComissoesPrintFormats.setUpClass` (`Gender: Other` missing on the site); the control run on
  `develop` fails the same way, so it belongs to the site, not to the rename.
- [x] L3: seeded on `develop` code (5 + 5 submittable entries each with docstatus 0/1/1/1/2, 15 + 15 child rows,
  protocol with 3 levels, 3 specialties, 2 periods, Comment, File, Version, ToDo, Property Setter, Custom Field,
  Custom DocPerm, Number Card, Dashboard Chart, Notification, saved Report, `__UserSettings`, List View Settings,
  Deleted Document, Workspaces); after `migrate` every section of the snapshot equals "before" with old names mapped
  (0 differing sections); no old table or DocType remains; `tabSeries` unchanged; the Notification condition was listed.
- [x] L4: second `migrate` identical (0 differences); restore of the "before" dump identical to "before" (0); a third
  `migrate` after the restore identical to the first (0).
- [ ] L5: **pending** (human staging). Before it, search the production site for Server Scripts, Client Scripts,
  Notifications and query Reports that cite the old names (the patch prints them) and run the SQL list of the PR.

## Rollback

Restore the pre-migrate backup and deploy the previous release. There is no reverse patch.
