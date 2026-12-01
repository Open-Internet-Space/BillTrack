# Changelog

## v2.2.2 LTS — 1 December 2026

- Added MoU or go-ahead authority for allotments and renewals. Staff can record a referenced decision that a security deposit does not apply.
- Added open-ended government programme allotments and contractor terms that end on recorded work completion. Billing observes the recorded closure and keeps previous invoices linked.
- Updated the estate workflow, rules, API, billing, and data transfer guides. Django remains pinned to 5.2.19 LTS.

See the [release and upgrade guide](docs/RELEASE-v2.2.2.md).

## v2.2.1 — 1 December 2026

- Added temporary extensions that can be billed pending a meeting decision. Regularise the same term after approval and settlement of the applicable fee.
- Added per-allottee warning tolerance and overdue-day counts. Bills and the estate dashboard flag payment warnings and electricity disconnection notices.
- Added the Admin corrections switch, direct exception editing, and audited corrections for security evidence.
- Added 33 email placeholders and a picker for inserting resolved values into a generated draft.
- Displayed confirmed receipt dates in report previews and downloads and added bottom navigation to multi-page lists.

See the [v2.2.1 release and upgrade guide](docs/RELEASE-v2.2.1.md). The pinned dependencies, including Django 5.2.19 LTS, carry forward.

## v2.2.0 LTS — 30 November 2026

BillTrack's 2.2 maintenance line focuses on security and reliability fixes. See the [release and upgrade guide](docs/RELEASE-v2.2.0.md).

- Pinned Brotli **1.2.1**, which addresses CVE-2026-111497. Documented the verified Windows runtime with Python 3.11.18, pip 26.2 and setuptools 84.1.0. Django stays pinned to **5.2.19 LTS**.
- Added fresh-install launchers for Windows and Linux. They install the pinned dependencies, build the interface, verify PDF support, initialize a new database and prompt for an administrator login.
- Added offline bundle preparation and installation, with platform prerequisite instructions, first-run checks and troubleshooting in the documentation and Knowledge Base.

- Documented the verified Pillow 13.0.0 and WeasyPrint 70.0 office rollout, offline PDF rehearsal, rollback, and Dependabot graph discrepancy. Django remains pinned to 5.2.19.
- Move and resize the Dashboard attention, overdue, and upcoming dates panels. Layout preferences are saved in the current browser. Collection progress appears inside **Collected**. Use estate reports for detailed charges and security liability.
- Create allotment profiles and bill monthly utilities in batches from in-app tables or downloadable XLSX and XML templates. Monthly utility bills use the recorded rent schedule.
- Edit the prefilled deposit requirement from the saved offer and rent schedule. A superuser can correct the amount of an existing receipt, with the original amount and reason retained in Activity History.

- The Dashboard opens with a summary and compact due-item data, so sign-in no longer waits for the full bills and allottee registers. Registers load when opened, with their existing filters and refresh controls. The first dashboard read also handles the default penalty rate when no settings row has been saved.
- Staff can add named compliance requirements to an allotment term, flag non-compliance, revise a shortfall, or mark it resolved. Admin lists the shortfall alongside each requirement and links directly to its editable record. The audit history records the written reasons.
- Public BillTrack adds migration `0035_requirement_details` for the optional requirement title. Existing compliance, billing and payment records are preserved.

- Added a frontend **Compliance** dashboard with GSTIN and FSSAI evidence tracking, configurable submission intervals, and performance review due two calendar months before each term ends. New terms and live-term upgrades receive default requirements. Historical police verification records stay in Admin.
- Added a verified full-setup Windows ZIP with runtime, configuration, uploaded data and a consistent SQLite snapshot. After publishing and testing a successful archive, the tool removes recognised full-backup ZIPs older than 72 hours.
- Updated the estate, API, Knowledge Base, setup and recovery guides. The public BillTrack migration is `0034_allotment_compliance`. The historical office lineage uses its matching migration.

## v2.1.0 — 29 November 2026

Promoted from v2.1.0-rc.1.

- Upgraded to Django 5.2.19 LTS and the tested REST Framework, PDF and frontend build dependencies. Vite builds the frontend and Knowledge Base.
- Added the tender, offer, deposit voucher and final-order workflow. Billing uses the applicable commencement rule, with first-month rent prorated by calendar days and actual holiday closure.
- Added Admin controls for billing dates, deposits, extension fees, notice interest, annual revisions and expiry alerts, with a searchable rules guide.
- Added reviewed batch linking for historical bills. Invoice amounts and receipts are retained.
- Added separate import and export packages for settings, email templates, users, premises, and estate and billing records. Selective packages use format 3. Older complete business backups remain supported, and required financial attribution still needs matching local usernames.

GitHub BillTrack installations upgrading from v2.0.0 apply migrations 0030–0033. The historical EstateManagement installation has a different migration history and requires a compatible update. Keep the Django 5.2.19 pin and rebuild the frontend, Knowledge Base and collected static assets. See the [upgrade checklist](docs/UPGRADE-V2.1.md).

## 27 November 2026 — Allotments, extension fees and deposits

- Record and search allotment terms from the allottee register. Admin can switch the premises register and additional allotment fields on or off. The term form opens an approval and reason prompt for date exceptions. Term history supports reviewed deletion of records without protected links.
- Record a flat monthly rent or calculate it from area and rate. Maintain effective-dated rent revisions in the allottee's rent schedule.
- Find extension fee demands in **Bills**, print them using Invoice Format 2, and record receipts. A superuser can link a term previously entered as a separate original award and associate the existing fee with the extension.
- Consolidated printing groups monthly bills by allottee and draft status and keeps internal award and rate evidence out of invoices.
- Review deposits based on three times initial rent rounded upward to ₹100. Choose pre-order or post-order timing, record actual receipts, and record the allottee's decision to carry held security into a linked extension.
- Added admin switches for new signups, bill email communication and copying email drafts. The Gmail draft workflow supports configurable recipients and editable templates.
- Expanded the in-app Knowledge Base and GitHub guides with a searchable extensions and security deposits tutorial.

### Upgrade

Existing **BillTrack** installations on migration `0017_security_decision_operation` apply migrations `0018` through `0029`. Back up the database, rebuild the frontend, run migrations and collect static files before restarting. The historical EstateManagement installation has a separate migration history. See [setup and updates](docs/SETUP.md) and [backup and recovery](docs/BACKUP-RESTORE.md).

## 23 November 2026 — Estate management and Knowledge Base

### Added

- Searchable shop and allotment registers, including multiple shops per allottee, renewals, possession, handover and compliance records.
- Dashboard attention for allotments ending within 90 days, outstanding dues and other follow-up actions.
- Shop-wise bills, payment adjustments, assessed fees and fines, and separate security deposit tracking. The estate statement separates outstanding dues, cash received and deposits applied to obligations.
- Notice-based invoices with a seven-day deadline, confirmed email dispatch and simple interest on overdue principal. Holiday closures reduce rent by the actual number of closed days in each billing month.
- A sidebar Knowledge Base with 14 searchable staff guides and installation tutorials.

### Changed

- Existing bills and receipts retain their historical values. Review shop assignments and any policy conversion against office records.
- Invoice selections group by allottee and allotment term. Printed invoices show the applicable rent and staff-entered notes.
- Version 2 business exports include the estate records and financial links. The legacy receipt-policy workflow remains available for older bills.

### Upgrade

Back up and rehearse restoring the database before applying estate migrations 0006–0017. Rebuild and collect the frontend assets before restarting the application. After cutover, register shops and record terms from signed allotment letters. See the [estate workflow](docs/ESTATE-WORKFLOW.md), [backup guide](docs/BACKUP-RESTORE.md) and [setup and updates guide](docs/SETUP.md).
