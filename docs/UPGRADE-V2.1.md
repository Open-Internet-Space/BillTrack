# Upgrade BillTrack from v2.0.0 to v2.1.0

BillTrack v2.1.0 introduced Django 5.2 LTS and the Vite frontend build. It uses Django 5.2.19. Use the release source and package pins together. **Do not upgrade Django independently.** The v2.2.1 LTS guide covers upgrades from v2.1.0. [BillTrack v2.1.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.1.0) · [v2.2.1 LTS upgrade guide](RELEASE-v2.2.1.md)

## Choose the right upgrade path

| Starting point | Procedure |
| --- | --- |
| New installation with no database | Follow the [Windows setup](SETUP-WINDOWS.md) or [Linux setup](SETUP-LINUX.md). |
| Existing installation from the public BillTrack v2.0.0 release | Rehearse migrations 0030–0033 against a private copy before rollout. |
| Historical EstateManagement or office installation with a different migration chain | Use an update prepared for that installation. Check its migration history and follow [Office operation and updates](PRODUCTION-WINDOWS.md). |

Before changing source or packages, run `python manage.py showmigrations estate_app` with the installation’s current Python environment. The public v2.0.0 lineage ends at `0029_allotment_exception_reason`. If the recorded lineage differs, resolve compatibility before running migrations against that database.

## Rehearse the upgrade

1. Take a verified backup of the database, private configuration and uploaded media. Restore it in a separate folder. Use a separate virtual environment and local address for the rehearsal. Keep account and reminder email disabled. Follow [Backup and recovery](BACKUP-RESTORE.md).
2. Install v2.1.0 into the rehearsal folder. Create a new Python environment and install with `python -m pip install -r requirements.txt`. Run `python -m pip check`. Use the Node versions listed in `frontend/package.json` and run `npm ci` inside `frontend`.
3. In `frontend`, build with `BUILD_PATH=../frontend_build npm run build` on Linux. In PowerShell, set `$env:BUILD_PATH = '../frontend_build'` before `npm run build` and remove that environment variable afterward. The build also regenerates the in-app Knowledge Base.
4. Return to the folder containing `manage.py`. Run the commands below with the rehearsal virtual environment active.

```text
python manage.py migrate --plan
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py check
python manage.py migrate --check
```

Collect static files from v2.1.0 so Django Admin and the browser serve matching assets.

## Verify representative workflows

- Sign in and check the allottee, term, bill, receipt and security-deposit registers. Compare saved amounts and existing links with the pre-upgrade copy.
- Test the tender, offer, voucher and final-order sequence. Preview the first bill for both Institute-built and allottee-built premises. Check the first billing date, the overlap with holiday closure dates, and rent versus utilities.
- Review the configured billing deadlines, notice interest, deposit rules, extension fee and expiry window. Use a synthetic new term to check a rules change and compare an existing term’s saved rules.
- Preview and confirm linking a synthetic set of historical bills. Compare invoice amounts, deadlines and receipts before and after. Try a selective package in the receiving test installation, including any required matching usernames.
- Print a single invoice, a consolidated invoice and an extension fee demand. Check the PDFs in the destination environment, where WeasyPrint depends on native libraries and fonts.

See [BillTrack rules](BILLTRACK-RULES.md), [Allotment workflow](ESTATE-WORKFLOW.md), and [Export and import](ADMIN-DATA-TRANSFER.md).

## Maintain Pillow and WeasyPrint on an existing installation

The reviewed versions are Pillow **13.0.0** and WeasyPrint **70.0**. Keep **Django 5.2.19**. If the installation already has the matching BillTrack source and schema, the two-package maintenance update needs only the tested Python environment and a short restart of the existing service.

1. Record the installed versions. Prepare the two pinned packages in a separate virtual environment using the same Python version and native PDF libraries. Run `python -m pip check` and compare installed versions with the baseline. Review any differences before cutover.
2. Use Django's in-process test client and a private SQLite backup. Keep mail disabled during rehearsal. Generate individual, consolidated, and extension-fee PDFs directly to files. Compare layouts, page counts, logos, and totals. Verify logo upload and XLSX import preview. This rehearsal uses no secondary web server or port.
3. After staff finish saving, take a fresh verified backup. Retain the previous packages and requirements, switch to the tested packages, and restart BillTrack on its existing port. Verify authenticated access, saved registers, and an invoice PDF.
4. If a live check fails, restore the previous packages and requirements and restart the same service. A package-only rollback keeps the current database and its ledger entries.

## Roll out and retain a recovery path

Pause the application and any scheduled writers. Take a fresh verified backup. Keep the prior runtime, source and collected assets. Apply the rehearsed update, restart the service and repeat the local sign-in, Admin, bill and PDF checks before resuming scheduled work.

If recovery requires restoring the pre-upgrade database, preserve a fresh copy of the current database first. Reconcile records written since the upgrade before reopening the restored installation. Retain the associated source and runtime with each database snapshot. Follow [Backup and recovery](BACKUP-RESTORE.md).
