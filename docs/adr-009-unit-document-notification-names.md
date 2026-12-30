# ADR-009: Unit document Notification names

Status: Proposed

The app supplies `Gestor Unit Document Expiring` and `Gestor Unit Document Expired` with Portuguese messages.
These Notifications are site-editable settings. Their defaults are seed data, no longer fixtures: `after_install`
creates only missing records and leaves existing records unchanged. The seed JSON lives outside `fixtures/`, so
Frappe fixture synchronization cannot overwrite the subject or recipients on subsequent migrations. Other fixtures
are unchanged.

Patch `s07_rename_unit_document_notifications` runs before model synchronization and uses Frappe to rename the two
known old names, including their child recipient links. When an old and new name both exist, it stops before any
rename. A rerun after successful renaming does nothing. If neither known name exists, it creates nothing: a site may
have renamed or removed the record, and there is no reliable identifier to distinguish it from another rule. An
arbitrary site-renamed notification remains unchanged. The alert-days synchronization targets the canonical
expiring name, as it targeted the old canonical name before this change; an arbitrary site rename is not tracked.

Migration validation must include a seeded production-baseline upgrade, a second migration and restoration of the
before backup. Check site-specific references and integrations before promotion; external free text is not rewritten.
