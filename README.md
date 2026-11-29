# BillTrack — Estate Management & Billing

BillTrack helps estate offices manage allotments, renewals, rent, and collections. Staff can track upcoming expiries, apply rent revisions and holiday waivers, raise invoices and extension fee demands, and record payments and security deposits. The dashboard brings outstanding dues and follow-up actions into view, and the searchable Knowledge Base guides staff through daily workflows.

Estate management, allotment-wise billing and staff guides. See the [changelog](CHANGELOG.md), [estate workflow](docs/ESTATE-WORKFLOW.md), and [extensions and security deposits tutorial](docs/EXTENSIONS-AND-SECURITY-DEPOSITS.md).

Superuser corrections and retained before/after snapshots: [Activity log](docs/ACTIVITY-HISTORY.md).

Every bill. Every payment. In view.

An [Open Internet](https://www.anopeninternet.eu.org/) Project, developed independently as a personal project for billing and estate management.

## Releases

- **Stable release** — [BillTrack v2.0.0](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.0.0).
- **Prerelease** — [BillTrack v2.1.0-rc.1](https://github.com/Open-Internet-Space/BillTrack/releases/tag/v2.1.0-rc.1) includes Django 5.2 LTS and the latest estate workflows. Follow its [upgrade guide](https://github.com/Open-Internet-Space/BillTrack/blob/v2.1.0-rc.1/docs/UPGRADE-V2.1.md) to try it in a separate installation.

## Deployment scope

BillTrack v2.0.0 is intended for local or access-controlled private installations. Keep the live application, database, uploaded files, credentials, logs, exports, and backups private.

**Do not update Django for this release.** Use the tested dependencies in `requirements.txt`, including `Django==4.2.11`. Django 4.2 no longer receives security fixes. Keep BillTrack off the public internet until a separately tested dependency upgrade is available. See the [Django support notice](https://www.djangoproject.com/weblog/2026/apr/07/security-releases/) and [security policy](SECURITY.md).

## Which folder is for what?

| Folder | What it is for |
| --- | --- |
| Development checkout | Clone or extract BillTrack into a folder you choose. Make and test source changes here. |
| Live installation | The folder used by the running service. It holds live records, uploads and private settings. Apply only updates tested against that installation's database history. |

These folders can be on any drive. Run commands from the folder containing `manage.py` unless a step specifies another location.

The normal order is: **make a change → test it → publish the source to GitHub → install a compatible update in the office application**. Uploading code to GitHub does not update the office application automatically.

**Important:** the historical EstateManagement installation uses a different database migration history from this repository. Confirm the lineage and protect the live database and private files before updating. Follow the [setup and update guide](docs/SETUP.md).

## Start here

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
