# Invoices and private settings

Use Admin → System Settings for organisation identity, logo, signing authority, GST registration, bank/payee details, reference format and printed wording. These values live only in the local database/private media. See [storage](PRIVATE-CONFIGURATION.md).

Print selections group by allottee and draft status. One selected bill uses the individual format. Multiple selected bills for the same allottee and draft status use the consolidated layout. Case-specific wording comes from the bill's **Notes** field. The organisation name must be configured before printing. Optional address and payment fields can be blank. A generic image is used if no logo is available.

GST/penalty settings affect calculations; invoice text changes wording only. Reprints use current settings, not an immutable historical brand snapshot. Bank numbers remain text so leading zeroes survive. Changing profile details does not update source files or require a restart.

## Earlier balances and billing rules

Individual and consolidated invoices include eligible prior principal, unpaid penalties and unapplied excess principal in the same billing scope. The printout does not post a receipt or spend a credit. When a consolidated notice invoice combines saved rules, verify the month-wise deadlines. Internal award references, approved rent evidence, and other-charge reasons stay in the record. Use **Notes** for wording to include in the printout. See [BillTrack rules](BILLTRACK-RULES.md).

## Extension fee demands

In **Bills**, use **Print extension fee demand** on an extension fee row. The printout uses Invoice Format 2 and leaves **Invoice Date** blank for completion. Enter payments through **Record charge receipt**. See the [extension fee and security deposit tutorial](EXTENSIONS-AND-SECURITY-DEPOSITS.md).
