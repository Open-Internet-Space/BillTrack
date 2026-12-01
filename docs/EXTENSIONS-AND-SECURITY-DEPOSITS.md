# Extensions and security deposits

Start in **Allotments → View term history** for the allottee. Each row represents one recorded contract term.

## MoU or go-ahead allotments and extensions

In **Record allotment** or **Record renewal**, choose **MoU or go-ahead** under **Allotment basis**. Enter the authorising document’s reference and date, and the term dates stated in it. For a MoU outside the notice-based workflow, this document serves as renewal evidence and the recorded agreement determines the term length. Notice-governed allotments continue to use their approval and applicable extension-fee rules.

On any original allotment, select **Security deposit not applicable** and enter the MoU clause or other authority. The decision also applies to its extensions. BillTrack suppresses deposit requirements and alerts and preserves posted receipts, refunds and the amount already held. A change to a saved decision uses the usual correction and justification workflow.

## Raise and print an extension fee

1. Open **Details** on the preceding term. Under **One-off charges and receipts**, select **Assess extension fee**. Enter the approved assessment, tax, deadline, and reference.
2. Open the saved charge and select **Print extension fee demand**. The demand uses Invoice Format 2 and leaves the standard **Invoice Date** line blank for completion. You can also find it in **Bills** by searching for **Extension fee demand**.
3. Use **Record charge receipt** to record the payment. **Charge details** from the Bills list opens the original assessment and its receipt history. The same charge is shown in both places.
4. When the new term is recorded, BillTrack links the fee from the preceding term. Notice-based renewals require the assessed extension fee to be settled before approval is recorded.

## Temporary extension pending the meeting

1. Open the preceding term in **Allotments → View term history**. Choose **Record renewal** and tick **Temporary extension pending meeting approval**. Enter the temporary order date and reference, start date, and last authorised day.
2. Open the temporary term and select **Raise bill for term**. The existing rent and billing rules apply to eligible months within the term. The fee can be assessed on the preceding term while the meeting decision is pending.
3. After approval, use **Regularise extension** on the temporary term. Enter the meeting approval date and reference, satisfactory performance reference, approved end date, and justification. For notice-based renewals, settle the extension fee on the preceding term before saving. BillTrack retains the temporary order, temporary end date, and existing bill links. The approved end date must cover the authorised temporary period.

Pending temporary terms appear in **Allotment and estate attention**. If approval is denied, the temporary term remains in history and expires on its recorded end date unless it is formally terminated earlier. Retain its issued bills.

## Link a term entered as a separate award

A superuser opens the later term’s **Actions → Link as extension** and selects the preceding term. Enter the renewal approval reference, satisfactory performance reference, and reason for correcting the link. If the fee for this renewal was assessed on the later term, select **Use the existing fee on this term for this extension**. The linkage preserves invoice and receipt records and puts the later term’s rates on the original award’s schedule.

If the link is blocked, review whether both terms belong to the same allotment, their dates overlap, their recorded rent schedules conflict, or the later term has its own security history. See the [estate workflow](ESTATE-WORKFLOW.md#allotment-and-renewal) for term details.

## Calculate and review a security deposit

1. Open the original award’s **Details → Security deposit → Edit deposit requirement** as a superuser. Check the **initial monthly rent** and **Approved required deposit**. BillTrack fills these from the initial rent schedule or a previous review. Clear the required amount to recalculate it from the rent. BillTrack uses three months’ rent rounded up to the next ₹100. An exact multiple of ₹100 stays the same. For example, ₹2,850 × 3 = ₹8,550, which rounds up to ₹8,600.
2. Choose **Before allotment order** for the usual offer → deposit → final order sequence. Check the prefilled offer date and deadline or enter them if available. When the deadline is blank, BillTrack uses the order date as the cutoff. **After allotment order** uses the order date plus the saved interval, normally seven calendar days. See [BillTrack rules reference](BILLTRACK-RULES.md) for related defaults.
3. Review the prefilled **Deposit approval reference** and reason. If a different document approves the requirement, enter its reference. Edit any values that need correcting, choose **Preview security decision**, and confirm the reviewed amount. **Not reviewed** means there is no saved requirement yet. If the initial rent schedule is available, BillTrack displays **Calculated deposit for review** and prefills the initial rent and calculated amount in the review form. Until approval is recorded, **Requirement still due** shows **Pending review**. A receipt recorded in the term form or security ledger appears under **Received** and **Currently held**. Enter that receipt once.

## Record a receipt and carry the deposit forward

When the allotment form already recorded the receipt, a superuser can choose **Edit deposited amount**, select the receipt if there are several, and enter the corrected amount and a reason. Activity History keeps the previous amount and the correction. BillTrack rejects a correction that would leave a negative historical deposit balance.

Use **Record deposit receipt** when the original award has no receipt. For a separate payment, open **Additional deposit payment → Record additional receipt**. Enter the actual amount, payment date, and voucher or DD reference. The payment date can precede the allotment order.

When the allottee chooses to retain the deposit, open **Record renewal** or **Edit term** on the linked extension and select **Carry forward existing security deposit**. Once saved, the extension’s security section shows **Deposit carry-forward for this extension · Recorded**. The held amount remains on the original award’s ledger, so record the receipt once.

## Save an approved date exception

If the term starts before the allotment letter was issued or exceeds the allowed duration, saving opens **Record date exception**. Enter the approval reference and reason and select **Save with exception**. Cancel to revise the dates with the rest of your form intact. This prompt works with additional allotment details switched off.
