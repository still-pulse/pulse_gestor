# ADR-009: Unit document Notification names

Status: Proposed

The app ships two Notification fixtures for expiring and expired unit documents. Their persisted names are now
`Gestor Unit Document Expiring` and `Gestor Unit Document Expired`, respectively. Their message content remains in
Portuguese. The fixture export filter and the settings synchronization use the new names.

Patch `s07_rename_unit_document_notifications` runs before model and fixture synchronization. It renames an existing
old record using Frappe, including its child recipient links. If both old and new names exist, it stops before renaming
either record so that a collision can be resolved without discarding configuration. A rerun after a successful rename
does nothing. Fixture synchronization can overwrite fixture-managed fields as it did before this change.

Migration validation must include a seeded production-baseline upgrade, a second migration and restoration of the
before backup. Check site-specific references and integrations before promotion; external free text is not rewritten.
