# Bulk allotments and monthly utilities

Both workflows accept up to 500 rows at a time. Use **Enter rows in BillTrack** for direct entry or **Upload XLSX or XML** for a completed template. Select **Preview batch** to check each row before selecting **Save batch**. BillTrack saves the batch together once every row passes validation. Editing the entries or waiting more than 30 minutes requires a new preview.

If the toolbar still shows the previous layout, press **Ctrl+F5** and reopen the register.

## Create allotment profiles

1. Open **Allotments** from the sidebar. Select **Bulk allotments** immediately to the left of **+ Add Allotment**.
2. In the browser, select **Add row** for each profile. For file entry, select **Download XLSX template** or **Download XML template**, complete it, then select **Upload XLSX or XML** and choose the file.
3. Enter the allottee's name and type for each profile. Description, contact, email, GSTIN, and address are optional.
4. Select **Preview batch**, correct any rows listed in the preview, and select **Save batch**. Find the new profiles in the Allotments register.

Use distinct descriptions for separate allotments held by the same person or business. For example, enter `Example Books` with descriptions `Unit 12` and `Unit 14` on separate rows. BillTrack flags duplicate name and description pairs in the batch or existing register. Record award dates, terms, rent schedules, and security receipts when the supporting details are available. See the [estate workflow guide](ESTATE-WORKFLOW.md#allotment-and-renewal).

## Record monthly utilities and create bills

1. Open **Bills** from the sidebar. Select **Bulk monthly utilities** immediately to the left of **+ Raise Bill**.
2. Choose the billing month. For direct entry, select **Load allotment terms**, then use **Add all listed terms** or choose the term in each row. For file entry, download a template after choosing the month. It includes unbilled terms and their IDs. Keep each term ID paired with its allottee label.
3. Enter electricity and water charges in rupees. Enter `0` for a charge that does not apply. If you have meter readings, enter them in **Meter readings / units**, for example `Previous 1250, current 1318, units 68`. BillTrack uses the electricity charge you enter.
4. Select **Preview batch**. Check the billing month, the rent taken from the saved schedule, the invoice total, and any warnings.
5. Select **Save batch** and open the new bills in **Bills**. Bills governed by the notices are created as drafts for normal finalization and dispatch. Other bills follow their existing receipt workflow.

A term whose utility fields are all blank is skipped. An existing bill for the same term and month is protected. If a historical bill for that allottee and month is still unlinked, review its assignment before bulk billing. If a rent schedule is missing, record it from the term history and preview again. Use **Raise Bill** for a holiday waiver or a custom billing decision. See [how to record rates and finalize notice bills](ESTATE-WORKFLOW.md#record-rates-and-finalize-a-notice-bill).

## Fill the templates

- **XLSX.** Keep the first worksheet and the supplied headings in their original order. Enter plain values. Format contact numbers as text when they begin with zero.
- **XML.** Keep the document root and field names supplied by BillTrack. Duplicate the `<row>` element for each entry and save as UTF-8.
- **Either format.** Keep the file at or below 2 MB. Preview row numbers refer to worksheet rows or XML row elements. Leave optional values blank when unavailable.
