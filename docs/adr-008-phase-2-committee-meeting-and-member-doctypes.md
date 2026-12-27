# ADR-008 — Phase 2, wave 3: committee meeting and member DocTypes renamed to the `Gestor` prefix

- Status: accepted (L5 approved by the owner on 2026-12-26; run of 2026-12-22 on a fresh production copy, develop 5e5256c).
- Date: 2026-12-07
- Map approved by the owner on 2026-12-07.

## Context

[ADR-006](adr-006-phase-2-indicator-doctypes.md) (wave 1) and
[ADR-007](adr-007-phase-2-committee-and-unit-document-doctypes.md) (wave 2) renamed eighteen DocTypes. The standard
([naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md), "Domain prefixes" and "Renaming persisted names") gives this app the `Gestor` prefix:
DocTypes are English, ASCII, singular Title Case, and child tables end in `Item`. This is the last wave of the app's
DocTypes. Unlike the earlier waves, two of these names are API keys of another app: `assinatura_eletronica` finds the
signature profile and the signer resolver by DocType name, and stores the DocType name in its own records.

## Decision

| Old DocType | New DocType | Folder | pt-BR label |
| --- | --- | --- | --- |
| Reuniao de Comissao | Gestor Committee Meeting | `comissoes/doctype/gestor_committee_meeting` | Reunião de Comissão |
| Comissao Pauta Item (child) | Gestor Committee Meeting Agenda Item | `comissoes/doctype/gestor_committee_meeting_agenda_item` | Comissão Pauta Item |
| Comissao Reuniao Participante (child) | Gestor Committee Meeting Attendee Item | `comissoes/doctype/gestor_committee_meeting_attendee_item` | Comissão Reunião Participante |
| Membros de Comissao | Gestor Committee Member | `comissoes/doctype/gestor_committee_member` | Membros de Comissão |
| Comissao Membro (child) | Gestor Committee Member Item | `comissoes/doctype/gestor_committee_member_item` | Comissão Membro |

None of the five is submittable or a Single (JSON and site), so no `amended_from` is needed (the #19 fix does not
apply). Naming: `Gestor Committee Meeting` uses `RC-.YYYY.-.#####` and `Gestor Committee Member` is named by
`mandato_comissao`; neither contains the DocType name, so the `tabSeries` counter is unchanged (L3).

### Patch `pulse_gestor.patches.s06_rename_committee_meeting_and_member_doctypes` (`[pre_model_sync]`)

`s05` is taken by PR #22 (standard Number Cards, `[post_model_sync]`), so this patch is `s06`. Registered after `s04`. Same
mechanics as `s04`: exact check (`SELECT 1 FROM tabDocType WHERE BINARY name = BINARY %s`, parameterized), rename when
only the old name exists, skip when only the new one exists, stop when both exist; developer mode off inside the patch.
All "both exist" checks (the five DocTypes and the Sign Template record) run before the first rename.

Checklist of `naming-conventions.md` ("Renaming persisted names"):

| Item | Status |
| --- | --- |
| Table rename, DocField/DocPerm rows, child `parent` | done by `rename_doc` |
| `parenttype` of child rows | done by the patch for every Table field of each renamed parent |
| Link/Table `options` (DocField, Custom Field, Property Setter); DocType `links` (connections of `Gestor Committee Term`, `Gestor Committee Member`) | done by `rename_doc` and the JSON |
| Link-to-DocType values (Version, Comment, File, ToDo, Report, Print Format, Number Card, Notification, Communication...) | done by `rename_doc` |
| `assinatura_eletronica` Link-to-DocType values: `Sign Process.reference_doctype`, `Sign Dispatch.reference_doctype`, `Sign Signer Item.tipo_parte`, `Sign Template Signer Item.tipo_parte`, `Sign Template.documento`; `integracoes_customizadas` `Modelo WhatsApp.documento` | done by `rename_doc` (all are `Link` to `DocType`; checked on the site) |
| `Sign Template` record name (`autoname: field:documento`): rename_doc rewrites `documento` and leaves the name `Reuniao de Comissao`, so `obter_modelo("Gestor Committee Meeting")` (`perfil.py`) and the seed `ensure_signature_templates` would insert a second template and fail on the unique `documento` | done by the patch: `frappe.rename_doc(<template DocType>, old, new, force=True)` when the old record exists exactly and the new one does not (the template DocType is resolved at runtime: `Sign Template` or the older `Modelo de Assinatura`) |
| `assinatura_eletronica` registry cache (Redis `assinatura_eletronica:modelos_com_signatarios` and request cache) | cleared by the patch (`perfil.limpar_cache_do_registro()`, guarded import, only when the app is installed) |
| `hooks.py` `assinatura_eletronica_perfis` / `assinatura_eletronica_destinatarios` keys (looked up by name: `perfil._perfis_em_codigo`, `destinatarios.resolver`) | new keys added; the old keys stay registered to the same handlers until every site has run `s06` (between the deploy of the code and `migrate`, stored records and the template still carry the old names). The extra key only adds a non-existent DocType to the registry set (`bootinfo` list, dict lookups); nothing iterates it as a DocType. `signature_profiles.member_item_doctype()` resolves the member DocType at runtime for the same window |
| Workspace links and shortcuts (`Gestor`) | done by `rename_doc`; `setup/gestor_links.json` uses the new names, so `after_migrate` writes no duplicate |
| Workspace `content`, saved Report `json`, Number Card / Dashboard Chart `filters_json` | done by the patch (exact-value JSON replace; label keys never replaced, as in `s04`) |
| `__UserSettings`, `List View Settings`, `__global_search`, Deleted Document | done by the patch |
| Standard Number Cards (`comissoes/number_card/*`: `document_type`, `filters_json`), Print Formats (`doc_type`), Report `Gestor Committee Activities` (`ref_doctype`, SQL tables and `parenttype`, filter options) | JSON/code updated and `modified` bumped |
| Code constants | `comissoes/dashboard.py` `MEETING` and the attendee table, `signature_profiles.py` `MEETING` and the member DocType, the meeting/member controllers and form JS |
| Server/Client Scripts, Notification texts, query Reports | listed only in the migrate output; search the production site before L5 |
| Standard JSON `modified` bumped | five DocTypes, `Gestor Committee Term` (links), 5 Number Cards, 2 Print Formats, 1 Report |
| `__Auth` (Password fields) | not applicable |

### Code and compatibility

Folders and controllers moved (`GestorCommitteeMeeting`, `GestorCommitteeMeetingAgendaItem`,
`GestorCommitteeMeetingAttendeeItem`, `GestorCommitteeMember`, `GestorCommitteeMemberItem`). The meeting module has two
whitelisted endpoints (`fetch_members`, `send_convocation`) called by the form JS; as in wave 1,
`comissoes/doctype/reuniao_de_comissao/reuniao_de_comissao.py` stays as a thin deprecated alias (folder without JSON,
ignored by the model sync) re-exporting the same function objects, so cached form assets keep working. The other four
modules have no endpoint and nobody imports them, so they get no alias. User messages and labels in pt-BR are unchanged.

Removal plan for the deprecated names (a later PR): after every site has run `s06`, drop the old keys in `hooks.py`,
`OLD_MEMBER_ITEM` in `signature_profiles.py` and the alias module, after grepping the repositories of the set and
`pulse_mobile`.

Legacy patches are not edited. `s01` renames Print Formats only (no DocType import); `s04`'s docstring mentions the
wave 3 names as they were; no legacy patch imports these modules or reads these tables.

## Consumers

Compatibility PRs already merged on `develop`: `integracoes_customizadas` (`tests/test_template_sandbox.py` uses
whichever meeting DocType exists), `assinatura_eletronica` (README) and `clm` (`docs/print-formats.md`). No other
repository of the set nor `pulse_point` cites the five names or their module paths (grep of `develop`, 2026-12-07).
`LEDGER.md` of the standardization (now in `pulse_platform`) lists wave 3 as "map to be approved"; update it after the merge.

## Verification ladder

Evidence in the PR (2026-12-07, `dev.localhost`, a local production copy, Frappe 15).

- [x] L0: pre-commit (ruff, ruff-format, prettier, eslint, JSON/AST/TOML/YAML checks) passed, compileall OK, JSON
  parse 45 files, grep of old literals (left only in the deprecated `hooks.py` keys and `OLD_MEMBER_ITEM`, the alias
  module, `s06` and its test, legacy patches, ADRs/CHANGELOG), semgrep 0 findings on the branch and on `develop`
  (delta 0).
- [x] L2 (on `dev.localhost`, not on an empty CI site): `run-tests --app pulse_gestor` 107 tests, 1 error
  (`TestComissoesPrintFormats.setUpClass`, Employee mandatory fields on the site: the same error as the `develop`
  control of PR #20, site data). The 12 `s06` tests pass. `assinatura_eletronica` `test_motor` (40) and `test_canais`
  (43) OK after the rename.
- [x] L3: production data, no seed (1 meeting with 1 agenda row and 5 attendees, 2 member records with 7 rows,
  1 Sign Template with 40 message variants, 1 Sign Process, 17 Sign Dispatch, 5 Sign Signer Item, 1 Modelo WhatsApp).
  Snapshot on `develop`, then `migrate` on the branch (rc 0, `s06` executed): exact scan of every varchar column of the
  database (10941 columns, 1050 tables): cells holding an old name 203 -> 1 (the Workspace label `Membros de Comissão`,
  a pt-BR label matched by the accent-insensitive collation, intentionally kept); every column equal after mapping old
  to new (Sign Process/Dispatch `reference_doctype` 1/17, Sign Signer Item `tipo_parte` 5, Sign Template `documento`
  and `name` 1, Modelo WhatsApp `documento` 1, Number Card 5, Print Format 2, Report 1, Workspace links 2,
  `__UserSettings` 11, Comment 49, Version 6, File 3, DocType links 3). Row counts and content hashes of the five
  tables identical; child `parenttype` 1 + 5 + 7 rows under the new names; `RC-2026-` counter unchanged (1). Only new
  rows: the six "renamed from" Comments that `rename_doc` writes (five DocTypes and the Sign Template).
  Usage: `obter_modelo("Gestor Committee Meeting")` returns the original template (no insert),
  `tem_perfil`/`obter_perfil` resolve `CommitteeMeetingProfile`, `destinatarios.resolver` resolves a member under the
  new and the old key, the seed runs without IntegrityError, the old whitelisted path `fetch_members` answers, the
  report and dashboard card run.
- [x] L4: second `migrate` (rc 0, `s06` not re-executed): every section identical except one new Version of Workspace
  `Gestor` per migrate (`after_migrate` re-saves it; the same happens on migrates of `develop` code, 4 earlier today).
  Rollback: no DB root password on the bench, so the "before" dump `20261207_115628-dev_localhost-database.sql.gz`
  was imported as the site user (`zcat | bench mariadb`) and the five tables created after it were dropped (base
  table set equal to the dump: 1056; 24 sequences). Snapshot identical to "before" (0 differing sections, 203 old-name
  cells as before). `migrate` after the restore: identical to the first `migrate` (0 differing sections).
- [x] L5: run on 2026-12-22 on a local copy of production (dump of 2026-12-17), approved by the owner on 2026-12-26. Row
  counts and the `RC-` series are unchanged, the Sign Template was renamed without a duplicate and no old table is left. It
  found a patch order defect, fixed in #24. Accepted caveat: links tested by API, not in the web UI; checked in production
  after the deploy.

## Rollback

Restore the pre-migrate backup and deploy the previous release. There is no reverse patch.
