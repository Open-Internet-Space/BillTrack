# BillTrack — Estate Management & Billing

BillTrack helps estate offices manage allotments, renewals, rent, and collections. Staff can track upcoming expiries, apply rent revisions and holiday waivers, raise invoices and extension fee demands, and record payments and security deposits. The dashboard brings outstanding dues and follow-up actions into view, and the searchable Knowledge Base guides staff through daily workflows.

Estate management, allotment-wise billing and staff guides. See the [changelog](CHANGELOG.md), [estate workflow](docs/ESTATE-WORKFLOW.md), [business rules](docs/BILLTRACK-RULES.md), [selective transfer](docs/ADMIN-DATA-TRANSFER.md), and [extensions and security deposits tutorial](docs/EXTENSIONS-AND-SECURITY-DEPOSITS.md).

Superuser corrections and retained before/after snapshots: [Activity log](docs/ACTIVITY-HISTORY.md).

Every bill. Every payment. In view.

An [Open Internet](https://www.anopeninternet.eu.org/) Project, developed independently as a personal project for billing and estate management.

## Screenshot demo

Explore BillTrack's dashboard layouts, bulk entry, billing, deposit corrections, compliance and administration. The gallery uses fictional records.

[![BillTrack dashboard showing collection totals, upcoming allotment expiries and outstanding bills](docs/images/demo/dashboard.png)](docs/DEMO.md)

[View all demo screenshots](docs/DEMO.md) · [Dashboard guide](docs/DASHBOARD.md) · [Bulk entry guide](docs/BULK-ENTRY.md)

## Releases

- **Current stable and LTS release** is BillTrack v2.2.2. It adds MoU and go-ahead allotments, explicit security deposit exemptions, and open-ended government programme and contractor terms. Windows, Linux and offline installation remain supported. [Download v2.2.2 LTS](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.2.2)
- **Previous stable releases** include [v2.2.1](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.2.1), [v2.2.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.2.0), [v2.1.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.1.0), and [v2.0.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.0.0).

Use the release guide to check migration compatibility and verify an upgrade. The staff guides cover [Compliance](docs/ESTATE-WORKFLOW.md#compliance-in-the-frontend) and the [full Windows recovery archive](docs/BACKUP-RESTORE.md#full-setup-backup-on-windows). [v2.2.2 LTS release and upgrade guide](docs/RELEASE-v2.2.2.md)

## Deployment scope

BillTrack is intended for local or access-controlled private installations. Keep databases, private configuration, uploads, exports and backups with the installation.

BillTrack v2.2.2 pins **Django 5.2.19 LTS**. Install from the selected release’s requirements file and keep its exact pins. **Do not upgrade Django independently.** Move to a newer Django pin through a tested BillTrack update. [Security policy](SECURITY.md)

## Which folder is for what?

| Folder | What it is for |
| --- | --- |
| Development checkout | Clone or extract BillTrack into a folder you choose. Make and test source changes here. |
| Live installation | The folder used by the running service. It holds live records, uploads and private settings. Apply only updates tested against that installation's database history. |

These folders can be on any drive. Run commands from the folder containing `manage.py` unless a step specifies another location.

The normal order is: **make a change → test it → publish the source to GitHub → install a compatible update in the office application**. Uploading code to GitHub does not update the office application automatically.

**Important:** the historical EstateManagement installation uses a different database migration history from this repository. Confirm the lineage and protect the live database and private files before updating. Follow the [setup and update guide](docs/SETUP.md).

## Start here

- For a fresh install from source that includes the new launchers, double-click `install_billtrack.bat` on Windows or run `sh install_billtrack.sh` on Linux after installing the prerequisites.
- Prepare a transferable bundle when the destination has no internet connection. [Offline installation](docs/SETUP-OFFLINE.md)
- [Understand the two folders and choose the right instructions](docs/SETUP.md).
- [Set up a new Windows copy](docs/SETUP-WINDOWS.md) or [a new Linux copy](docs/SETUP-LINUX.md).
- [Use or update the existing office application](docs/PRODUCTION-WINDOWS.md).
- [Set your organisation details and private settings](docs/PRIVATE-CONFIGURATION.md).
- [Find all user and technical guides](docs/README.md).

## What BillTrack does

BillTrack manages allotments, expiry alerts, bills, receipts, payments, penalties and reports. The optional premises register covers shops, offices, canteens and other units. Use **Knowledge Base** in the sidebar for staff guides. BillTrack prints individual, bulk and consolidated invoices and extension fee demands. It also includes account approval and recovery, private data export/import, backups and email tools.

A new installation starts without business records or a default account. Enter your organisation details in **Admin → System Settings** before printing. Uploaded logos and saved details belong to that installation; they are not part of the source published to GitHub.

## Email workflows

- [Manual email drafts](docs/EMAIL-DRAFTS.md): choose a saved template, fill in an allottee's details, edit the draft and copy it into your mailbox. This does not send mail.
- [SMTP reminders](docs/EMAIL-REMINDERS.md): choose a template and allottees, open **Preview selected emails**, check the recipients and message, then **Confirm and send**. Automatic sending is disabled.
- [Allotment descriptions](docs/LISTS-AND-FILTERS.md#distinguishing-multiple-allotments): distinguish separate allotments belonging to the same person.

Developers can use the [feature-to-file guide](docs/COMPONENT-MAP.md) to find code. Read [development checks](docs/DEVELOPMENT.md), [security](SECURITY.md) and [publication guidance](docs/PUBLICATION-REVIEW.md) before sharing changes. Keep databases, passwords, uploads, exports and backups outside GitHub. Publishing source does not make the application safe to host on the public internet.
