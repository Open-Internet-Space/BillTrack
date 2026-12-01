# BillTrack v2.2.2 LTS

Released 1 December 2026. BillTrack v2.2.2 is the current stable release and the LTS release for the 2.2 maintenance line. It adds flexible term authority and duration handling while retaining the existing application and dependency pins.

## Highlights

- Record allotments and renewals under MoU or go-ahead authority, including the authority reference and date.
- Explicitly record when no security deposit is applicable. Exempt terms do not create a deposit requirement or accept deposit receipts.
- Record open-ended government programme allotments and contractor terms that run until work completion. Billing continues while the term remains open, and a recorded closure stops future billing and expiry alerts.
- Preserve previous bills and term history when recording these arrangements.
- Keep Django pinned to **5.2.19**. No Django version update is included in this release.

## Upgrade from a public BillTrack installation

1. Back up the database, media, settings, and running installation. Confirm that the backup restores in isolation. [Backup and recovery](BACKUP-RESTORE.md)
2. Run `python manage.py showmigrations estate_app` in the installation’s virtual environment. A v2.2.1 database ends at migration `0038_due_tolerance`. This release adds `0039_mou_and_security_applicability` and `0040_open_ended_allotments`. Earlier supported public releases apply their remaining migrations in order.
3. Rehearse the migration with a private copy. Install the exact application dependencies from `requirements.txt`. **Do not upgrade Django independently.** This release continues to pin Django **5.2.19**.
4. Build the frontend, collect static files, inspect `python manage.py migrate --plan`, then run `python manage.py migrate`, `python manage.py check`, and `python manage.py migrate --check`. [Build instructions](UPGRADE-V2.1.md)
5. Verify sign-in, bills and payments, reports, term history, deposit exemption, and open-ended terms. Confirm that closing an open-ended term prevents subsequent billing and expiry alerts.

For recovery, use the source, static files, settings and database that belong together. Preserve any new records before restoring an older backup. [Rollback and recovery](BACKUP-RESTORE.md)

## Fresh installation

Download the tagged source archive. Follow the [Windows setup](SETUP-WINDOWS.md), [Linux setup](SETUP-LINUX.md), or [offline setup](SETUP-OFFLINE.md) guide. [BillTrack v2.2.2 LTS download](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.2.2)
