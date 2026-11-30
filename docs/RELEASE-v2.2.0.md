# BillTrack v2.2.0 LTS

Released 30 November 2026. The BillTrack 2.2 line is for security and reliability maintenance. Future 2.2 patch releases should preserve the established estate and billing workflows.

## What’s included

- Fresh installations use a Windows batch file or Linux shell script. An offline bundle includes Python wheels and the built interface. [Windows setup](SETUP-WINDOWS.md) · [Linux setup](SETUP-LINUX.md) · [Offline setup](SETUP-OFFLINE.md)
- Staff can create allotments and enter monthly utilities in bulk, review compliance issues, and correct security deposit evidence with a recorded history. [Bulk entry](BULK-ENTRY.md) · [Estate workflow](ESTATE-WORKFLOW.md) · [Security deposits](EXTENSIONS-AND-SECURITY-DEPOSITS.md)
- The dashboard loads summary data first, shows collection progress in the Collected card, and lets staff move or resize the attention panels. [Dashboard guide](DASHBOARD.md)
- Windows full-setup backups include a consistent database snapshot and retain the last three days of eligible archives. [Backup and recovery](BACKUP-RESTORE.md)
- The release pins Brotli **1.2.1** for CVE-2026-111497, Pillow **13.0.0**, WeasyPrint **70.0**, and Django **5.2.19 LTS**. The Windows runtime rehearsal used Python **3.11.18**, pip **26.2**, and setuptools **84.1.0**. The application dependency file controls the application packages. Maintain Python and packaging tools in the installation’s host environment. [Security policy](../SECURITY.md) · [Brotli advisory](https://github.com/advisories/GHSA-9v8h-qqgm-4m35)

## Upgrade from public BillTrack v2.1.0

1. Take a verified backup of the database, uploaded media, private settings, and the running source and generated static files. Verify that you can restore it in isolation. [Backup and recovery](BACKUP-RESTORE.md)
2. Record the current database history with `python manage.py showmigrations estate_app` using the installation’s virtual environment. A public v2.1.0 database ends at `0033_configurable_billing_rules`. This release adds `0034_allotment_compliance` and `0035_requirement_details`. The older EstateManagement office install has a separate migration history and needs its corresponding update. [Installation and update paths](SETUP.md)
3. Rehearse the migration with a private copy of the database, media and settings. Install the released `requirements.txt` into the candidate environment. **Do not upgrade Django independently.**
4. Build the Vite frontend and collect static files. Review the proposed migration with `python manage.py migrate --plan`, then apply it with `python manage.py migrate`. Run `python manage.py check` and `python manage.py migrate --check` before opening the candidate to users. [Build commands and migration checks](UPGRADE-V2.1.md)
5. Verify sign-in, the dashboard, allottees, bills and payments, compliance, a generated invoice PDF, and bulk-entry preview. Apply the verified update during a maintenance window, restart the existing service and repeat those checks.

For recovery after a database migration, use a known compatible combination of source, assets, settings and database. Preserve any records written after the upgrade before restoring an earlier snapshot. [Rollback and recovery](BACKUP-RESTORE.md)

For a fresh copy, download the tagged source archive and use the platform launcher. [BillTrack v2.2.0 LTS on GitHub](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.2.0)
