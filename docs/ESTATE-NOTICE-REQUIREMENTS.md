# Estate requirements from NIT Jamshedpur notices 368 and 369

Reviewed: 13 November 2026. These are requirements extracted for the estate application, not evidence that a listed space is currently allotted or occupied. No live records have been created or changed.

The user confirmed that multiple shops per allottee occur rarely, and directed that the notices' billing terms apply rather than the application's current five-days-after-confirmed-receipt rule. That is a confirmed policy change for the proposed work, not an instruction to silently recalculate saved bills.

For the currently implemented workflow and the treatment of historical police-verification records, see [Compliance in the frontend](ESTATE-WORKFLOW.md#compliance-in-the-frontend).

## Sources and verification

- [Notice NITJSR/PDD/368/2025, dated 23 June 2025](https://nitjsr.ac.in/backend/uploads/recruitments/296fb618-3621-49e3-a10f-f01b0a791d27-368---.pdf): 18 PDF pages, comprising the 13-page notice and five application/financial-bid pages.
- [Notice NITJSR/PDD/369/2025, dated 23 June 2025](https://nitjsr.ac.in/backend/uploads/recruitments/88bf7c6e-f38a-49fc-a632-61405e4dad39-369%20-%20EOI%20Notice%20-Night%20utility%20Shops.pdf): 12 PDF pages.

Text was extracted from both exact downloaded PDFs. Shop tables and key term/rent/deposit pages were also rendered and visually checked. Notice 368 page 10 is an image-only page, so text extraction alone would omit its hygiene/inspection conditions. The application/financial-bid appendices occur in notice 368; the exact supplied notice 369 does not include those five extra pages. Do not substitute an online combined copy's page numbering for these files.

Page references below are physical PDF pages. Retain the original source reference and relevant clause on each configured allotment policy; a notice is not the individual allotment letter.

## Locations listed in the notices

These are advertised approximate areas, not measured billing areas and not proof of present occupancy. Notice 368 lists four spaces and ten constructed rooms; notice 369 lists five spaces. The 19 locations are the scope of these notices, not a claim that the entire estate has only 19 units.

| Notice / page | Code | Location or purpose | Advertised area, sq ft | Advertised type |
| --- | --- | --- | ---: | --- |
| 368 / 1 | A-101 | Indian snacks, near Institute Canteen | 150 | Space |
| 368 / 1 | A-102 | Fruits and juice, near Institute Canteen | 150 | Space |
| 368 / 1 | A-103 | Dosa corner, near Institute Canteen | 200 | Space |
| 368 / 1 | A-104 | Local/indigenous food, near Institute Canteen | 200 | Space |
| 368 / 1 | A-301 | Fast food, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 368 / 1 | A-302 | Fruit and juice, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 368 / 1 | B-201 | General/stationery store, near BSNL Tower | 190 | Constructed room |
| 368 / 1 | B-202 | Hair salon, near BSNL Tower | 190 | Constructed room |
| 368 / 1 | B-203 | Photocopy, printing and computer/mobile services, near BSNL Tower | 190 | Constructed room |
| 368 / 1 | B-303 | Printing/photocopy, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 368 / 2 | B-304 | General/stationery store, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 368 / 2 | B-305 | Laundry/dry cleaning, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 368 / 2 | B-306 | Mobile accessories/laptop repair, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 368 / 2 | B-307 | Boys' salon, near Mega Mess / Hostels J and K | 80 | Constructed room |
| 369 / 1 | N-401 | Hostels A and B | 392 | Space |
| 369 / 1 | N-402 | Hostel M | 308 | Space |
| 369 / 1 | N-403 | Hostel H | 350 | Space |
| 369 / 1 | N-404 | Hostel I | 238 | Space |
| 369 / 1 | N-405 | Hostels AHR and RLB | 250 | Space |

Store authorized services as well as the label/location: a shop name alone does not express the notice's permitted activities. Do not create live allottees, dates, accepted bids or actual-area values from this table.

## Notice requirements and application consequences

| Source | Observed condition | Required application behavior |
| --- | --- | --- |
| Both, 2.4 | Separate application and bids for each location. | Keep each shop's award/reference and financial terms distinct even when the allottee is shared. A full tender-evaluation module is not implied. |
| Both, 7.1; 368 p8, 369 p7 | Initial one-year term from allotment-letter issuance, with yearly extensions for up to two further years, subject to performance and the notified fee; fee stated as Rs 1,000 in these notices. | Record letter issuance separately from possession and billing dates, original award lineage, extension number, approval/reference, performance decision, fee assessment and payment. Do not auto-renew on fee payment alone or reset the extension limit by creating another linked term. |
| Both, 7.3; 368 p8, 369 p7 | With no approved extension, removal/vacation is required within one month after expiry. | Track contractual expiry, vacation deadline, notice/action status and actual physical handover separately. Expired does not mean vacant. Do not assign an occupied unit to a new occupant solely because its contract date passed. Record any approved exception explicitly. |
| Both, shop-table notes; 368 financial bid p18 | Billing uses actual allotted area. The 2025-26 bid floor is Rs 10 per sq ft per month; accepted bid rate may be higher; GST is additional. | Store advertised area separately from measured/allotted area, measurement/reference, accepted rate and its effective date. Compute reviewed rent from actual area and the accepted rate. Never substitute the bid floor for the successful bidder's rate. |
| Both, 7.6; 368 p9, 369 p8; 368 financial bid p18 | Annual rent increase of 5% on 1 April after FY 2025-26. | Add an effective-dated rent schedule and a review of revisions due. Preserve each saved bill's rent; prevent double increases on repeated processing and retain the rate basis across extensions. Under the wording, the first post-2025-26 date is 1 April 2026; late awards and rounding need explicit office examples before automated posting. |
| Both, 7.6 and 7.15; 368 pp9/13, 369 pp8/11-12 | Seven-day payment deadline from raising an invoice; late payment has 12% simple interest calculated by days; email transmission is identified for commencement of dues/interest. | Replace the old five-day receipt rule in the new policy with the confirmed notice basis, retaining separate invoice-raised, email-dispatched and payment-receipt dates and evidence. Do not treat an edited email draft or an SMTP attempt as proven transmission. Reconcile differing raise/dispatch dates explicitly before final calculation design. Do not introduce compound interest or a 12%-per-day interpretation. |
| Both, 7.7; 368 p9, 369 p8 | Security is three months' rent, rounded to the next hundred, due within seven days of the allotment letter; approved time extensions are possible. Refund is described within three months after expiry, conditional on no pending issues/dues. | Track deposit required, due/extended due date, DD/payment reference, receipt, held balance, approved deductions/forfeitures, refund approval and payment separately. A deposit is not rental income or an automatic bill payment. Flag missing deposits and pending refund review; never refund or deduct automatically from a dashboard calculation. |
| Both, 2.22-2.24; 368 p5, 369 p4 | Police verification within 30 days; GST registration within 90 days if absent; food licence before selling processed food. | Record applicable requirements, due dates, submission/verification status and references; show outstanding items to staff. A blank GSTIN or absent document must not appear verified. The GST-registration deadline is unrelated to the proposed 90-day expiry warning. |
| Both, 7.4; 368 p8, 369 p7 | Day food shops: 07:00-21:00; night shops: 21:00-02:00 unless specifically permitted otherwise; breaches attract stated fines. | Record permitted hours and exceptions per shop/award, correctly representing an overnight interval. Log findings and approved fines; do not automatically issue a fine merely from the clock. |
| Both, 7.14; 368 pp12-13, 369 p11 | Incident fines are distinct from rent interest; appeal/waiver may be approved. | Keep incident, authority, amount, due/payment status and approved waiver history separately from calculated late-payment interest. Extension fees, assessed fines and damage recovery need traceable one-off obligations, not fictitious monthly rent or repeated penalty configuration. |
| Both, 7.13 and 7.15 | Cancellation notices and official communication affect administration. | Retain notice/reference, issue/dispatch dates, authority, effective termination and handover. A status change must not erase debt or imply legal eviction has happened. |

## Changes required to the earlier proposal

The existing separate Allottee -> Allotment -> Shop relationships remain appropriate, with the one-shop case prefilled visibly. The previous proposal is incomplete for these notices in five important respects:

1. A fixed monthly rent field alone loses actual area, accepted rate and annual revision history.
2. An end date alone cannot represent physical occupancy, vacation or deposit-refund review.
3. A generic renewal link alone does not enforce the original award's extension limit or record approval/performance/fee evidence.
4. Preserving the existing five-day receipt rule contradicts the user's direction to use the notices' terms. Financial changes need reviewed examples and a migration policy; this document does not recalculate saved records.
5. Bills/payments alone do not record held security, refunds, one-off extension fees or incident fines correctly. These obligations require distinct accounting treatment and export/audit coverage.

The revised design must include these records/workflows in staff screens, Admin, search, dashboard attention, dues reports, data transfer and correction history. It must not claim whole-estate readiness while excluding them. New calculations need Decimal arithmetic and focused tests, including date boundaries, April increases, extension limits, deposit rounding, partial payments, dispatch evidence and outstanding-debt visibility after handover.

## Remaining calculation decisions

The [staff workflow](ESTATE-WORKFLOW.md) explains the implemented rules. The notice review below preserves the source interpretation.

The notices specify the governing conditions but do not provide executable examples for every case. Before implementing the financial policy, settle:

- When invoice raising and email transmission occur on different dates, how do clauses 7.6 and 7.15 combine for the seven-day deadline and interest commencement? Record both dates rather than overwriting one with the other.
- Confirm the annual basis/day divisor and charge components for the 12% simple-interest calculation, partial-payment allocation and rounding. The sentence specifies daily calculation but does not itself spell out every algorithmic detail.
- Confirm annual-increase rounding, late-award treatment, and whether a rate already entered includes past April increases. Never apply an increase twice.
- Confirm the exact-hundred boundary for deposit rounding, approved security deductions and fee/fine tax treatment before posting those amounts.
- Agree whether existing saved bills need reviewed corrections under this policy, or whether their recorded financial values remain as the legacy history. Never infer replacement amounts from advertised areas or unfilled bid forms.

These are specific accounting/office decisions, not a reason to omit the shop, term, occupancy, source-reference and evidence records from the design.
