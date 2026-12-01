# Export and import in Admin

Sign in as a superuser and open **Admin → Export / import data and settings**. Download the package you need. On the receiving installation, upload the file, select an import mode and enter the reason for the change. BillTrack reads the package type from the file.

| Package | Includes | Import modes |
| --- | --- | --- |
| Complete business backup | All estate and billing records, application settings and the invoice logo | Merge or Replace |
| Application settings | Billing rules, feature switches, invoice branding and logo, and email draft defaults | Apply |
| Email template configuration | Template names, subjects, bodies, CCs and availability flags | Merge or Apply |
| Users | Usernames, names and email addresses | Merge |
| Shops and premises | Premises codes, descriptions, hours and availability evidence | Merge |
| Estate and billing records | Allottees, premises, allotments and renewals, requirements, rent schedules, bills, payments, charges and security movements | Merge or Replace |

## Choose a mode

- **Merge** adds missing records and keeps matching records. Estate records match by UUID. Bills match their allottee, term, month and year. Reimporting a file leaves existing payments in place. An identity, period or invoice conflict stops the import. Users match by username, ignoring case. Existing accounts retain their details and access. New accounts are created inactive and pending with unusable passwords. A local administrator must review access and set up sign-in before use.
- **Apply** updates application settings, including the logo carried by the package, or adds and updates email templates by name. Unlisted templates are kept. Review the destination's invoice branding and communication switches before applying settings.
- **Replace** deletes and restores the reviewed business records in a complete or estate file. A complete backup replaces application settings. An estate file keeps the destination settings. Both preserve user accounts and audit history. Review the matching replacement list and tick the confirmation box.

A standalone premises package moves the premises register. To carry its linked contracts and bills, choose **Estate and billing records**. Paired security movements and receipts travel together. Existing historical invoice numbers, taxes, dates, receipts and links are retained as recorded in the package.

## Move records between production and test

Export only the package you intend to move. When transferring financial data with attributed actions, first merge a **Users** package or create the matching usernames on the receiving installation. Required attribution must resolve to a local username. Optional attribution is cleared when no matching username exists. Imported account setup and financial attribution are independent.

Passwords, password hashes, staff and superuser grants, tokens, authenticator secrets, machine configuration, SMTP credentials, the automatic-reminder scheduling switch and delivery history stay on their installation. Use the private [full backup and recovery workflow](BACKUP-RESTORE.md) for an installation move that needs those files and security records.

For example, to rehearse billing in a separate installation, merge **Users** first when required, then merge **Estate and billing records**. Keep the receiving installation’s own settings and keep mail delivery disabled. Apply an independent **Application settings** package only when those settings are part of the rehearsal. After import, compare allotments, invoice totals, payments and security movements with the chosen record set.

Compliance requirements and recorded evidence travel with the estate records. Older packages can omit the GST evidence type, food-sales start date and custom requirement title. These fields start empty on import and staff can complete them in [Compliance](ESTATE-WORKFLOW.md#compliance-in-the-frontend). Historical police-verification entries remain in the records.

## Safety and recovery

Before changes, BillTrack saves a private backup for the imported package in `backups/admin-imports/`. Download it from the import page after a successful import. Apply an earlier settings package to recover its values, or replace a reviewed estate or complete backup to restore its records. A users, premises or template package can add records, so restoring an earlier package does not remove later additions. Review those additions in Admin when correcting an import.

Version 1 and 2 full business files remain supported. Selective packages use version 3. JSON imports are limited to 25 MB, including the embedded logo, which must meet the existing image and 2 MB limits. Imports validate data before committing changes. Store exports privately and refresh the app after completing an import.

Allotment exports include the authority type, how the term ends, any recorded closure or completion evidence, and the security applicability decision. When an older export lacks these fields, BillTrack uses the existing order and fixed-end defaults and preserves older deposit records.
