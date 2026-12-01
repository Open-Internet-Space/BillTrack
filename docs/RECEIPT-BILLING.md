# Receipt-confirmed billing

Invoice receipt confirmation and payment status are separate. The standard payment deadline is five calendar days after confirmed receipt. The interval is saved on each new legacy bill. See [Billing rules](BILLTRACK-RULES.md) for the Admin setting. Unconfirmed invoices remain outstanding without active overdue penalties. Principal and penalty payments are recorded separately. Existing calculations and validation are retained.

In **Bills**, the number below the penalty amount counts calendar days after the payment due date while the bill remains outstanding. To set the warning interval, open **Allotments → Edit → Billing settings → Due tolerance** or edit the allottee in Admin. The default is 50 calendar days. The first warning is on day 51 and the electricity disconnection notice is due on day 71. BillTrack shows these alerts in **Bills** and **Allotment and estate attention** for outstanding bills with confirmed receipt or email dispatch. Staff serve the notices using the institute’s normal process. The tolerance controls the warning and the original payment deadline and penalty rules continue to apply.

Email reminder submission is not proof that the original invoice was received and does not change receipt dates or deadlines. This fresh repository does not import historical receipt migrations or business records.

Bills can link to a term with no fixed end date or a term that runs until work completion. After a documented closure, the recorded date determines the last eligible billing month. Past bills stay linked to their original term.
