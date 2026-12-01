# BillTrack rules reference

Use this guide to check how BillTrack calculates dates and amounts. The billing and estate guides explain how to record the evidence behind those calculations. A signed award, approved exception or historical invoice can carry its own terms.

## Allotment and first billing

| Rule | Standard rule | Applies to |
| --- | --- | --- |
| Tender evidence | Record the H1 or L1 selection, reference and date. | Tender finalisation |
| Offer deposit deadline | Use the communication date plus 7 calendar days. Use the offer issue date when no separate communication date is recorded. | Offer of allotment |
| Deposit evidence | Record the actual Money Receipt Voucher number, date, amount and transaction ID. | Original award and renewals sharing its deposit |
| Institute-built premises | Add 15 calendar days to the final order date. If the result falls on days 1–15, start billing on the 16th. If it falls later, start on the 1st of the next month. | Terms marked Institute |
| Allottee-built premises | Start on the actual date the allottee opens for retail operations. Record that date before raising a bill. | Terms marked Allottee |
| First-month rent | Charge the approved monthly rent for the eligible days, including the first billing day, divided by the actual days in the month. | Terms with a calculated first billing date |
| Expiry alerts | Include terms ending within 90 days. | Estate attention dashboard |
| Contract dates | A fixed end date is inclusive. The standard limit is one year, with up to two extensions. For an applicable MoU, use the dates stated in the agreement. A non-notice term can be open-ended or end on work completion. | Allotment and renewal |

A 31 May order gives a checkpoint of 15 June and billing starts on 16 June. A 1 June order gives a checkpoint of 16 June and billing starts on 1 July. For the first example, ₹3,000 monthly rent across 15 of June’s 30 days gives ₹1,500. If the premises were closed from 14 through 19 June, only 16–19 June count against chargeable days. Net rent is ₹1,100 before GST. Recorded utilities are still payable.

## Rent, invoices and collection

| Rule | Standard rule |
| --- | --- |
| Monthly rent basis | Use a flat monthly amount or multiply allotted square feet by the approved rate. Use approved effective-date revisions for the applicable month. |
| Notice rent revisions | Review the 5% April increase for the applicable notices. A different date or rate needs an approved exception. |
| Holiday waiver | Count actual closure days within the billable period, including both closure dates. Waive their share of rent using each month's calendar days. Utilities retain their entered amounts. |
| GST | The standard configuration charges 18% on rent, usually split into 9% CGST and 9% SGST for intrastate treatment. Use the applicable GST settings and approved allottee or invoice treatment. |
| Legacy bill deadline | Five days after confirmed receipt. |
| Notice bill deadline | Seven calendar days after the invoice was raised. Delayed email transmission leaves the deadline as recorded. |
| Notice interest | Simple 12% per annum on unpaid principal using actual days divided by 365. Interest starts after the later of the due date and successful email dispatch. Principal receipts reduce the interest basis from their payment dates. |
| Prior dues and credit | Invoice printing includes eligible prior balances, unpaid penalties and available excess principal payments in the same billing scope. Printing creates no receipt or transfer. |
| Internal evidence | Award references, rent basis evidence and other-charge reasons are internal. Print any case-specific explanation through invoice Notes. |

See [Legacy bill receipt and deadlines](RECEIPT-BILLING.md) and [Print invoices and set invoice layout](INVOICES-AND-SETTINGS.md).

## Security, renewals and charges

| Rule | Standard rule |
| --- | --- |
| Security calculation | Propose three initial monthly rents, rounded upward to the next ₹100 increment. A superuser records the approved requirement and authority. |
| Deposit timing | The usual sequence is offer, deposit, then final order. A reviewed pre-order deposit accepts the approved deadline on or before the order. For post-order deposits the baseline is order date plus seven days. Approved extensions retain their own evidence. |
| Deposit not applicable | Record the exemption authority on the original award. The decision applies across its extensions and preserves existing ledger entries. |
| Carry forward | A renewal can carry the amount already held on the original award when the allottee chooses to retain it. |
| Vacation window | The standard deadline is one calendar month after the term ends. An approved alternative can carry its own date and reference. |
| Refund review | Review is due three calendar months after the last term ends. Review holds, debts and required clearance before recording an actual refund or an approved exception. |
| Extension charge | A notice-governed extension has a ₹1,000 net fee with explicitly reviewed tax. Review the preceding term's fee before recording its renewal. |
| Other one-off charges | Record the decided amount, reviewed tax, due date and authority. No automatic late interest applies to an assessment. |
| GSTIN evidence | Record a GST registration certificate or a documented basis for non-registration by the Institute deadline. The default is 90 calendar days after the allotment order. |
| FSSAI evidence | Required by default. Track the licence or registration before food sales start and any Institute submission deadline. Record a reason for non-food allotments. |
| Performance review | Due two calendar months before a fixed term ends. For an undated term, review becomes due on the recorded closure or completion date. |

See [Extensions and security deposits](EXTENSIONS-AND-SECURITY-DEPOSITS.md) and [Allotment register and estate workflows](ESTATE-WORKFLOW.md).

## Change estate rules in Admin

Open **Admin → System Settings → Allotment and estate rules**. Enter the approved values and record why you changed them when saving.

| Setting | Standard value | When a change applies |
| --- | --- | --- |
| Days to add to final allotment order | 15 days | New terms |
| Monthly checkpoint cutoff day | 15th | New terms. Choose day 1–27 so the following day exists in every calendar month. |
| Offer deposit deadline | 7 calendar days | New terms. The form previews the current value while recording a new offer. |
| Post-order deposit deadline | 7 calendar days | New terms that use post-order deposit timing |
| Refund review window | 3 calendar months | Based on the final term in the award history |
| Initial monthly rents in security requirement | 3 | New original awards |
| Security rounding multiple | ₹100 | New original awards. An exact multiple stays unchanged. |
| Notice extension fee before tax | ₹1,000 | Notice extension fees for new terms. Enter the amount in rupees. |
| Vacation window | 1 calendar month | New terms, unless they have an approved alternative deadline. |
| GST registration deadline | 90 calendar days | Default for new terms |
| FSSAI submission interval after allotment order | 0 days | New terms. Zero tracks the food-sales start date. A positive value also sets an Institute submission deadline. |
| Expiry alert window | 90 calendar days | Dashboard as soon as the setting is saved |

Existing terms retain their original rules when you edit a date. Older terms recorded before these controls retain the standard values in this guide. Reload BillTrack after changing settings to refresh form previews. A previously issued bill retains its saved billing start.

## Change billing rules in Admin

Open **Admin → System Settings → Billing deadlines and notice rules**.

| Setting | Standard value | When a change applies |
| --- | --- | --- |
| Legacy receipt deadline | 5 calendar days after confirmed receipt | Newly raised legacy bills. Their saved interval is used when staff confirm receipt. |
| Notice invoice deadline | 7 calendar days after raising | Bills for new notice terms |
| Notice simple interest rate | 12% per annum | Bills for new notice terms |
| Annual interest denominator | 365 days | Bills for new notice terms. Actual elapsed days still count. |
| Annual notice rent increase | 5% | New original notice awards and their renewals. Enter 0 to disable the automatic proposal. An approved revision still requires its record. |
| Annual revision month | April | New original notice awards and their renewals. Review falls on the first day of the selected month. |

Historical invoices keep their attached billing rule. Notice invoices print the saved deadline and interest terms. For a legacy bill with a nonstandard interval, BillTrack prints the saved interval with the configured invoice wording. Review corrections and any legacy-to-notice conversion before confirming.

## Other admin controls

Under **Admin → System Settings**, the **GST calculation** and **Penalty calculation** sections hold system defaults. Allottee overrides and notice billing conditions can determine the applicable calculation. Legacy penalty defaults can affect open legacy dues. GST is stored in saved invoices and recalculated when a bill’s taxable inputs change. **Estate features** controls premises, additional contract and handover details, new signups, reminder sending, and copying formatted bill emails. **Email reminder settings** separately controls scheduled delivery. Save settings changes with a reason to record them in Activity History.
