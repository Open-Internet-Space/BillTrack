# Private clean repository preparation

This document records the preparation of the public BillTrack source before its first release. For current installation, release and migration information, use the [v2.2.2 LTS guide](RELEASE-v2.2.2.md).

This is a new, initially private BillTrack repository for fresh installations. It contains a reviewed source snapshot, generic documentation/branding, synthetic tests and a new initial schema. Old Git history, tags, issues, Actions logs, deployment archives, institutional images and operational narratives are not imported.

Organisation identity, bank/tax/signing details and private logos are configured only in local SQLite/media. Runtime credentials stay in .env. Saving configuration must not change tracked source. Exports and backups still contain private data and are not publishing artifacts.

Before publishing the prepared source, verify a fresh migration/install, configuration persistence, invoice print guards/formats, private export/restore and backup round trips; run tests/builds and secret/identifier/image-metadata scans. Document actual results separately in private working evidence. A pattern scan is not a guarantee against every unknown private value and is not a full application vulnerability audit.

The public BillTrack repository and the original EstateManagement installation have separate migration histories. Updates to the daily installation use a separately validated compatibility build. See the [installation and update paths](SETUP.md).

## Initial clean-source preparation evidence

The isolated copy passed 208 backend tests, 60 frontend tests and 12 helper tests, plus a production frontend build and fresh migration check. Synthetic Admin configuration survived a process restart without changing source; version 1 export/import preserved the profile/logo, a verified SQLite backup restored its settings, and individual/consolidated/mixed invoice PDFs rendered. Institution-identifier and image-metadata checks passed before the initial commit. Five exact synthetic credential findings are individually reviewed; no test directory is excluded.

Windows and Linux operating-system installation procedures, physical printing/device scanning and public deployment were not certified by these checks. Python tests used an existing compatible dependency environment against an isolated new database; frontend packages were installed from the lockfile. No tasks, firewall rules or live installation were changed.

## Subsequent workflow updates

The maintained source now includes reusable templates and Mail Merge drafts, a described placeholder picker, optional allotment descriptions, mobile sign-in link spacing, and mandatory editable previews for SMTP reminders. Automatic reminder sending is disabled; verification/recovery codes retain their existing workflow. SMTP recipient partial acceptance stays held for review, and failed submissions preserve edited wording on screen.

The daily compatibility deployment passed authenticated localhost, LAN and Tailscale checks, Admin/preview rendering and unchanged-data/task checks. No mail was sent by deployment verification. Private snapshots retain rollback source/assets and data backups. Public-repository visibility, new release tags, real mailbox delivery and device visual certification remain outside this publication.
