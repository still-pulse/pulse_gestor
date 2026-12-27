# Project memory of pulse_gestor

## Before any change: read pulse_platform

**In every session, before changing anything in this repository (code, documentation, CI, patches), read
[pulse_platform/docs/START-HERE.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/START-HERE.md)
and what it lists.** The private repository `still-pulse/pulse_platform` is the only home of the state, schedule,
decisions, plans, name maps and common conventions of all apps.

- Read it from the remote `develop`, never from `main`, an old clone or a copy:
  `gh api -H "Accept: application/vnd.github.raw" "repos/still-pulse/pulse_platform/contents/docs/START-HERE.md?ref=develop"`
- **No access? Stop and tell the owner.** Do not continue from memory or from this repository alone.
- Record state, plans and decisions there, not here. This repository keeps only how the app works, its ADRs, its product
  specifications and its changelog.

## Versions, tags and language

Common rules, the same for every app: [repository-workflow.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/repository-workflow.md).

## Language and naming

Common rules: [naming-conventions.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/naming-conventions.md) and [fixtures-and-migrations.md](https://github.com/still-pulse/pulse_platform/blob/develop/docs/standards/fixtures-and-migrations.md). Specific to this app:

- New DocTypes carry the app prefix (`Gestor `), with the folder
  in snake_case. Roles created by the app are prefixed with the app name (`Pulse Gestor Manager`, `Pulse Gestor
  Viewer`); renaming the roles is out of scope of Phase 2 so far.
- Custom Fields on `Employee`/`Designation` (and other core DocTypes) are `custom_pulse_gestor_<meaning>`.
- Patches live in `pulse_gestor/patches/`; those written before the `sNN_` convention use the `vX_Y_Z_` prefix.
- The ten Indicadores DocTypes carry the `Gestor` names since wave 1
  ([ADR-006](docs/adr-006-phase-2-indicator-doctypes.md)); the four committee registry DocTypes and the four Unit
  Documentation DocTypes since wave 2 ([ADR-007](docs/adr-007-phase-2-committee-and-unit-document-doctypes.md)); the
  five committee meeting/member DocTypes since wave 3
  ([ADR-008](docs/adr-008-phase-2-committee-meeting-and-member-doctypes.md)). The Module Defs, the fieldnames and the
  Custom Fields on `Asset`/`Location` are still in Portuguese.
- The `assinatura_eletronica_perfis`/`assinatura_eletronica_destinatarios` hooks keep the pre-wave-3 keys
  (`Reuniao de Comissao`, `Comissao Membro`) as deprecated aliases until every site has run `s06`; the old module path
  `comissoes/doctype/reuniao_de_comissao/reuniao_de_comissao.py` re-exports the whitelisted endpoints (ADR-008).

## App memory

- In this app, the unit is the ERPNext `Company` DocType. The `unidade` field of `Gestor Unit Triage Protocol Period` points to it.
- `Gestor Triage Protocol Level Item` is a child table of `Gestor Triage Protocol`; it gets no navigation link of its own in the Workspace.
- A link card in a Workspace needs **two** parts: `Card Break` and `Link` rows in `links`, and a `type: "card"` block in
  `content` whose `card_name` equals the `Card Break` label. Shortcuts in `shortcuts` do not create the card.
- New navigable DocTypes must include full `System Manager` and `Administrator` permissions. In Workspaces with role
  restrictions, include both in `roles`. Child tables inherit the permissions of the parent DocType.
- After changing metadata or the Workspace, run `bench --site dev migrate` on the bench and check the record on the site.
  Isolated JSON files do not show up in the UI before migration.
- On already installed Workspaces, migration may keep the old `content` even when the app's JSON changed. For new
  required blocks, use an idempotent adjustment in `after_migrate` (like `ensure_pulse_gestor_workspace`) and check
  the `content` directly on the site.
- The Query Builder of this Frappe 15 validates DocType names as ASCII only; the names of the indicator DocTypes must
  stay free of accents.
- All technical identifiers of DocTypes, Reports and routes must use ASCII only, with no accents, cedilla or other
  special characters. This includes `name`/`report_name`, `frappe.query_reports` keys, `link_to` in the Workspace and
  directory names. Labels visible to the user may have accents. Check this rule before migrating new metadata.
- `Gestor Daily Risk Classification` resolves the protocol by the unit's validity period on the date and requires one row
  per level, in protocol order. The server recalculates the total and validates the quantities; the screen only
  anticipates the filling.
- `Gestor Triage Protocol Level Item` and `Gestor Daily Risk Classification Level Item` use `editable_grid=1`. The color is stored on the daily row when
  the entry is generated, and migration fills old rows without color using the protocol available at that moment.
- The Frappe grid reserves a final cell for each row's action, aligned with the settings icon in the header. When hiding
  the expand action, keep that cell empty; removing it misaligns the columns. For the colored strip, use an inner
  shadow instead of a border so the row width does not change.
- The Patrimonio reports (`Gestor Asset List`, `Gestor Assets by Location`) use the `custom_empresa` field of `Location`, a
  Custom Field versioned in `fixtures/custom_field.json` (together with the four `Asset` fields; CI depends on these
  fixtures). The common query lives in `patrimonio/report/utils.py`;
  the location filter includes sublocations (lft/rgt).
- Custodian Responsibility Term: profiles `AssetTermProfile` (Asset, signed by the `custodian`) and
  `AssetMovementTermProfile` (Asset Movement, signed by each `to_employee`) in `signature_profiles.py`, with Templates
  seeded in `TEMPLATES`. The `Receipt` created by ERPNext when submitting the Asset is refused on movement: the initial
  custody is signed on the Asset itself. The Sheets (Fichas) remain the standard format; the Terms are the receipt format.

## Dependencies

- `required_apps = ["frappe/frappe@version-15", "frappe/erpnext@version-15", "still-pulse/clm@develop"]`. The Committees and
  Assets formats extend `clm_base.html`; the `Comissoes` and `Patrimonio` modules must remain in `PDF_ENGINE_MODULES`
  of `clm` (`clm/clm/services/pdf_engine.py`) and follow `docs/brand-manifesto.md` of `clm`.
- **Undeclared (weak) dependencies**: `assinatura_eletronica` (optional; `signature_profiles.py` imports inside `try`) and
  `integracoes_customizadas` (`phone.py` and the committee meeting import inside functions, guarded by
  `get_installed_apps()`). Full map: [docs/dependencies.md](docs/dependencies.md).

## Lint and pre-commit

- Run `pre-commit install` once after cloning the repository.
- CI (`.github/workflows/linter.yml`) runs pre-commit and semgrep (gate) and a separate, informational pip-audit; it
  also runs on `workflow_dispatch`.
- Lint and CI decisions: [docs/adr-003-lint-and-ci-standardization.md](docs/adr-003-lint-and-ci-standardization.md).
