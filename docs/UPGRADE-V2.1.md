# BillTrack v2.1.0-rc.1 upgrade guide

[v2.0.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.0.0) is the stable release. The v2.1 release candidate upgrades BillTrack to Django 5.2 LTS and Vite. Use a separate folder, Python environment and private database copy for the rehearsal.

1. Back up the current database, media and private configuration. Verify that the backup restores to a separate folder. Follow [Backup and recovery](BACKUP-RESTORE.md).
2. Check the database lineage with `python manage.py showmigrations estate_app`. The public BillTrack lineage adds migrations `0030` through `0033` after `0029_allotment_exception_reason`. Legacy EstateManagement databases need a separately prepared compatibility update.
3. Create a new Python environment and install `requirements.txt`. Keep its Django and dependency pins together. Use the supported Node version in `frontend/package.json`, run `npm ci` in `frontend`, and build with `BUILD_PATH` pointing to the root `frontend_build` directory. See [Development and testing](DEVELOPMENT.md).
4. Apply migrations to the rehearsal copy, collect static files, and run `python manage.py check`. Django 5.2 requires the refreshed Admin static assets. Verify sign-in, bill and payment lists, selected bill linking, and individual and consolidated PDF output with the destination's native libraries.
5. Review application settings and retry workflow steps with representative private records. Confirm that saved amounts and existing links are retained. Keep mail delivery disabled during rehearsal.
6. For an approved rollout, retain the prior runtime and collected assets, take a fresh stopped backup, apply the reviewed update and verify the service. A database rollback may omit later writes. Follow the installation's recovery procedure before restoring older data.

See [BillTrack rules](BILLTRACK-RULES.md) for configurable calculations and [Export and import](ADMIN-DATA-TRANSFER.md) for the new package formats.
