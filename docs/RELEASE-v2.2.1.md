# BillTrack v2.2.1 LTS

Released 1 December 2026. BillTrack v2.2.1 is the current stable release in the 2.2 LTS line. It includes the installers, offline setup, compliance workflows and security pins from v2.2.0.

## What changed

- Record an authorised temporary extension, raise bills while approval is pending, and regularise the same term after approval. Existing bill links and temporary order details stay with the term. [Extensions and security deposits](EXTENSIONS-AND-SECURITY-DEPOSITS.md#temporary-extension-pending-the-meeting)
- Track the calendar days that a bill is overdue. Set an allottee’s payment-warning tolerance, which defaults to 50 days. Review the electricity disconnection notice alert after 70 days. Staff serve notices through their normal process. [Receipt and billing guide](RECEIPT-BILLING.md)
- Correct contract exceptions and security evidence with a recorded justification. The Admin switch for corrections defaults to on. [Activity History](ACTIVITY-HISTORY.md#corrections-and-exception-evidence)
- Insert 33 additional fields into saved email templates and resolved values into a generated draft. [Email drafts and examples](EMAIL-DRAFTS.md)
- See confirmed receipt dates in bill reports and navigate from the bottom of multi-page lists. [Reports](REPORTS.md) · [Lists and filters](LISTS-AND-FILTERS.md)

## Upgrade from a public BillTrack installation

1. Back up the database, media, settings, and running installation. Confirm that the backup restores in isolation. [Backup and recovery](BACKUP-RESTORE.md)
2. Run `python manage.py showmigrations estate_app` using the installation’s virtual environment. The public v2.2.0 migration history ends at `0035_requirement_details`. This update adds `0036_record_corrections_enabled`, `0037_temporary_extensions`, and `0038_due_tolerance`. A public v2.1.0 install also applies migrations 0034 and 0035. The older EstateManagement installation uses a separate migration history and needs its corresponding update.
3. Rehearse the migration with a private copy. Install the exact application dependencies from `requirements.txt`. **Do not upgrade Django independently.** This release pins Django **5.2.19 LTS**.
4. Build the frontend, collect static files, inspect `python manage.py migrate --plan`, then run `python manage.py migrate`, `python manage.py check`, and `python manage.py migrate --check`. [Build instructions](UPGRADE-V2.1.md)
5. Verify sign-in, bills and payments, reports, email drafts, and term history. On the test copy, check that bills raised during a temporary extension still appear after regularisation. Repeat the checks after updating the existing service.

For recovery, use the source, static files, settings and database that belong together. Preserve any new records before restoring an older backup. [Rollback and recovery](BACKUP-RESTORE.md)

## Fresh installation

Download the tagged source archive. Follow the [Windows setup](SETUP-WINDOWS.md), [Linux setup](SETUP-LINUX.md), or [offline setup](SETUP-OFFLINE.md) guide. [BillTrack v2.2.1 LTS download](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.2.1)
