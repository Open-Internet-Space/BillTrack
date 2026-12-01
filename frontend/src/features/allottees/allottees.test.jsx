import { act, sampleTenant, sampleBill, fillInput, choose, signedInApp } from "../../test-support/app";

test('a new allotment can save the documents before the final order', async () => {
  const { container, close } = await signedInApp();
  const button = label => [...container.querySelectorAll('button')].find(item => item.textContent === label);
  try {
    await act(async () => button('Allotments').click());
    const add = [...container.querySelectorAll('button')].find(item => item.textContent.includes('Add Allotment'));
    await act(async () => add.click());
    const include = [...container.querySelectorAll('label')].find(item => item.textContent.includes('Include contract details'));
    act(() => include.querySelector('input').click());
    const find = id => container.querySelector('#' + id);
    act(() => {
      fillInput(find('tenantform-name'), 'Example shop');
      fillInput(find('tenantform-type'), 'Shop');
      fillInput(find('term-offer_reference'), 'Offer 12');
      fillInput(find('term-offer_issued_on'), '2026-05-20');
      fillInput(find('term-offer_communicated_on'), '2026-05-22');
      choose(find('term-tender-selection'), 'H1');
    });
    expect(container.querySelector('dialog').textContent).toContain('Security deposit due');
    await act(async () => button('Save progress').click());
    const request = global.fetch.mock.calls.find(([url, options]) => url === '/api/tenants/' && options?.method === 'POST');
    expect(JSON.parse(request[1].body).contract).toMatchObject({
      in_progress: true, offer_reference: 'Offer 12', offer_communicated_on: '2026-05-22', tender_selection: 'H1',
    });
  } finally { close(); }
});

test('View term history warns only when no recorded term exists', async () => {
  const { container, close } = await signedInApp(url => url === '/api/tenants/'
    ? Promise.resolve({ ok: true, json: async () => [
      { ...sampleTenant, name: 'No terms', has_term_history: false },
      { ...sampleTenant, id: 2, name: 'Recorded term', has_term_history: true },
    ] }) : null);
  try {
    const nav = [...container.querySelectorAll('button')].find(button => button.textContent === 'Allotments');
    await act(async () => nav.click());
    const buttons = [...container.querySelectorAll('tbody button')]
      .filter(button => button.textContent === 'View term history');
    expect(buttons).toHaveLength(2);
    expect(buttons[0].classList.contains('term-history-missing')).toBe(true);
    expect(buttons[0].getAttribute('aria-label')).toContain('No term recorded');
    expect(buttons[1].classList.contains('term-history-missing')).toBe(false);
  } finally { close(); }
});

test('Allotments can deactivate and reactivate a record without deleting it', async () => {
  let tenant = sampleTenant;
  const changes = [];
  const reply = data => Promise.resolve({ ok: true, json: async () => data });
  const { container, close } = await signedInApp((url, options) => {
    if (url === '/api/tenants/1/' && options.method === 'PATCH') {
      const change = JSON.parse(options.body);
      changes.push(change);
      tenant = { ...tenant, active: change.active };
      return reply(tenant);
    }
    if (url === '/api/tenants/') return reply([tenant]);
  });
  const button = (label, parent = container) => [...parent.querySelectorAll('button')].find(node => node.textContent === label);
  const update = async (action, reason) => {
    await act(async () => button(action).click());
    const dialog = container.querySelector('dialog');
    expect(button(`${action} allotment`, dialog).disabled).toBe(true);
    act(() => fillInput(dialog.querySelector('textarea'), reason));
    await act(async () => button(`${action} allotment`, dialog).click());
    expect(container.querySelector('dialog')).toBeNull();
  };
  try {
    await act(async () => button('Allotments').click());
    await update('Deactivate', 'Contract closed');
    expect(container.querySelector('tbody').textContent).toContain('○ INACTIVE');
    expect(button('Raise Bill').disabled).toBe(true);
    await update('Activate', 'Approved to resume');
    expect(container.querySelector('tbody').textContent).toContain('● ACTIVE');
    expect(button('Raise Bill').disabled).toBe(false);
    expect(changes).toEqual([
      { active: false, change_reason: 'Contract closed' },
      { active: true, change_reason: 'Approved to resume' },
    ]);
  } finally { close(); }
});

test('Allotments displays the last billed month and never-billed state', async () => {
  const { container, close } = await signedInApp(url => url.includes('/tenants/')
    ? Promise.resolve({ ok: true, json: async () => [
      { ...sampleTenant, last_billed_month: 'January 2026' },
      { ...sampleTenant, id: 2, name: 'Unbilled allottee', last_billed_month: 'Never billed' },
    ] }) : null);
  try {
    await act(async () => [...container.querySelectorAll('button')].find(node => node.textContent === 'Allotments').click());
    expect(container.querySelector('h1').textContent).toBe('Allotments');
    expect(container.querySelector('thead').textContent).toContain('LAST BILLED MONTH');
    expect(container.querySelector('tbody').textContent).toContain('January 2026');
    expect(container.querySelector('tbody').textContent).toContain('Never billed');
  } finally { close(); }
});

test('refresh preserves tenant filters and shows a retry when loading fails', async () => {
  let fail = false;
  const { container, close } = await signedInApp(url => fail && url.includes('/tenants/')
    ? Promise.resolve({ ok: false, json: async () => ({ detail: 'Refresh unavailable' }) }) : null);
  const button = label => [...container.querySelectorAll('button')].find(node => node.textContent === label);
  try {
    await act(async () => button('Allotments').click());
    act(() => fillInput(container.querySelector('#tenants-search'), 'Test'));
    fail = true;
    await act(async () => button('↻ Refresh').click());
    expect(container.querySelector('[role="alert"]').textContent).toContain('Refresh unavailable');
    fail = false;
    await act(async () => button('Retry').click());
    expect(container.querySelector('#tenants-search').value).toBe('Test');
  } finally { close(); }
});

test("tenant filters combine search, type and activity and reset pagination", async () => {
  const tenants = Array.from({ length: 22 }, (_, index) => ({ ...sampleTenant,
    id: index + 1, name: `Allottee ${index + 1}`, type: index === 21 ? 'Canteen' : 'Shop',
    active: index !== 21, email: index === 21 ? 'special@example.com' : '',
  }));
  const { container, close } = await signedInApp(url => url.includes('/tenants/')
    ? Promise.resolve({ ok: true, json: async () => tenants }) : null);
  try {
    await act(async () => [...container.querySelectorAll('button')].find(button => button.textContent === 'Allotments').click());
    const pager = container.querySelector('[aria-label="allotments pagination"]');
    act(() => [...pager.querySelectorAll('button')].find(button => button.textContent === 'Next').click());
    act(() => fillInput(container.querySelector('#tenants-search'), ' SPECIAL@example.com '));
    expect(pager.textContent).toContain('Showing 1-1 of 1 allotments');
    act(() => choose(container.querySelector('#tenants-type'), 'Canteen'));
    act(() => choose(container.querySelector('#tenants-active'), 'inactive'));
    expect(container.querySelectorAll('tbody tr')).toHaveLength(1);
    act(() => [...container.querySelector('[aria-label="Allotment filters"]').querySelectorAll('button')].find(button => button.textContent === 'Reset').click());
    expect(pager.textContent).toContain('Showing 1-10 of 22 allotments');
  } finally { close(); }
});

test("bill search and tenant type combine with receipt filters", async () => {
  const bills = [{ ...sampleBill, tenant_type: 'Shop', dispatch_ref_no: 'DIS-ALPHA' },
    { ...sampleBill, id: 2, invoice_no: 'OTHER', tenant_type: 'Canteen', issue_date: null }];
  const { container, close } = await signedInApp(url => url.includes('/bills/')
    ? Promise.resolve({ ok: true, json: async () => bills }) : null);
  try {
    await act(async () => [...container.querySelectorAll('button')].find(button => button.textContent === 'Bills').click());
    act(() => fillInput(container.querySelector('#bills-search'), 'dis-alpha'));
    act(() => choose(container.querySelector('#bills-type'), 'Shop'));
    act(() => choose(container.querySelector('#bills-receipt'), 'confirmed'));
    expect(container.querySelectorAll('tbody tr')).toHaveLength(1);
    expect(container.querySelector('tbody').textContent).toContain('TEST-1');
    act(() => choose(container.querySelector('#bills-receipt'), 'pending'));
    expect(container.querySelectorAll('tbody tr')).toHaveLength(0);
  } finally { close(); }
});

test("tenants paginate with the Bills row choices", async () => {
  const tenants = Array.from({ length: 32 }, (_, index) => ({ ...sampleTenant, id: index + 1, name: `Allottee ${index + 1}` }));
  const { container, close } = await signedInApp(url => url.includes('/tenants/')
    ? Promise.resolve({ ok: true, json: async () => tenants }) : null);
  try {
    await act(async () => [...container.querySelectorAll('button')].find(button => button.textContent === 'Allotments').click());
    expect(container.querySelectorAll('tbody tr')).toHaveLength(10);
    const pager = container.querySelector('[aria-label="allotments pagination"]');
    expect(pager.textContent).toContain('Showing 1-10 of 32 allotments');
    const rows = pager.querySelector('select');
    expect([...rows.options].map(option => option.value)).toEqual(['10', '15', '20', '25', '30']);
    act(() => { rows.value = '15'; rows.dispatchEvent(new Event('change', { bubbles: true })); });
    act(() => [...pager.querySelectorAll('button')].find(button => button.textContent === 'Next').click());
    expect(container.querySelectorAll('tbody tr')).toHaveLength(15);
    expect(pager.textContent).toContain('Showing 16-30 of 32 allotments');
  } finally { close(); }
});

test("dashboard lists paginate all overdue allottees and upcoming bills", async () => {
  const bills = Array.from({ length: 24 }, (_, index) => ({ ...sampleBill, id: index + 1,
    tenant: index + 1, tenant_name: `Overdue ${index + 1}`, days_overdue: index + 1,
    due_date: '2026-01-01' })).concat(Array.from({ length: 12 }, (_, index) => ({
      ...sampleBill, id: index + 25, tenant: index + 25, tenant_name: `Upcoming ${index + 1}`,
    })));
  const { container, close } = await signedInApp(url => url.includes('/dashboard/')
    ? Promise.resolve({ ok: true, json: async () => ({ attention_bills: bills }) }) : null);
  try {
    const overdue = container.querySelector('[aria-label="Most overdue allottees"]');
    const upcoming = container.querySelector('[aria-label="Upcoming due dates"]');
    expect(overdue.querySelectorAll('.dashboard-entry')).toHaveLength(10);
    expect(upcoming.querySelectorAll('.dashboard-entry')).toHaveLength(10);
    const pager = container.querySelector('[aria-label="overdue allottees pagination"]');
    act(() => [...pager.querySelectorAll('button')].find(button => button.textContent === 'Next').click());
    act(() => [...pager.querySelectorAll('button')].find(button => button.textContent === 'Next').click());
    expect(overdue.querySelectorAll('.dashboard-entry')).toHaveLength(4);
    expect(upcoming.querySelectorAll('.dashboard-entry')).toHaveLength(10);
  } finally { close(); }
});

test('allottees sort last billed periods across pages and reset sorting', async () => {
  const allottees = Array.from({ length: 11 }, (_, index) => ({ ...sampleTenant,
    id: index + 1, name: `Allottee ${String(index + 1).padStart(2, '0')}`, last_billed_month: 'December 2025' }));
  allottees.push({ ...sampleTenant, id: 99, name: 'Z newest', last_billed_month: 'January 2026' },
    { ...sampleTenant, id: 100, name: 'Never billed allottee', last_billed_month: 'Never billed' });
  const { container, close } = await signedInApp(url => url.includes('/tenants/')
    ? Promise.resolve({ ok: true, json: async () => url.includes('page=2')
      ? { results: allottees.slice(11), next: null }
      : { results: allottees.slice(0, 11), next: '/api/tenants/?page=2' } }) : null);
  const firstName = () => container.querySelector('tbody tr td').textContent;
  try {
    await act(async () => [...container.querySelectorAll('button')].find(node => node.textContent === 'Allotments').click());
    const sort = container.querySelector('#tenants-sort');
    expect(sort).not.toBeNull();
    act(() => choose(sort, 'billed_desc'));
    expect(firstName()).toBe('Z newest');
    const pager = container.querySelector('[aria-label="allotments pagination"]');
    act(() => [...pager.querySelectorAll('button')].find(node => node.textContent === 'Next').click());
    expect(container.querySelector('tbody').textContent).toContain('Never billed allottee');
    act(() => choose(sort, 'billed_asc'));
    expect(firstName()).toBe('Never billed allottee');
    expect(pager.textContent).toContain('Showing 1-10');
    expect(container.querySelectorAll('tbody tr')[1].querySelector('td').textContent).toBe('Allottee 01');
    act(() => [...container.querySelector('[aria-label="Allotment filters"]').querySelectorAll('button')].find(node => node.textContent === 'Reset').click());
    expect(sort.value).toBe('name');
    expect(firstName()).toBe('Allottee 01');
  } finally { close(); }
});

test('allottee Raise Bill opens its bills and preselects it in the existing bill form', async () => {
  const { container, close } = await signedInApp(url => url.includes('/tenants/')
    ? Promise.resolve({ ok: true, json: async () => [sampleTenant,
      { ...sampleTenant, id: 2, name: 'Other Allottee' },
      { ...sampleTenant, id: 3, name: 'Inactive Allottee', active: false }] }) : null);
  try {
    await act(async () => [...container.querySelectorAll('button')].find(node => node.textContent === 'Allotments').click());
    expect(container.querySelector('[aria-label="Raise bill for Other Allottee"]')).not.toBeNull();
    expect(container.querySelector('[aria-label="Raise bill for Inactive Allottee"]').disabled).toBe(true);
    await act(async () => container.querySelector('[aria-label="Raise bill for Other Allottee"]').click());
    expect(container.querySelector('h1').textContent).toBe('Bills');
    expect(container.querySelector('#bills-tenant').value).toBe('2');
    expect(container.querySelector('dialog')).toBeNull();
    await act(async () => [...container.querySelectorAll('button')].find(node => node.textContent === '+ Raise Bill').click());
    expect(container.querySelector('#billform-tenant').value).toBe('2');
    expect(global.fetch.mock.calls.some(([url, options]) => url.includes('/bills/') && options?.method === 'POST')).toBe(false);
  } finally { close(); }
});


test.each([false, true])('allotment Delete previews the server action and refreshes records (history: %s)', async hasHistory => {
  const record = { ...sampleTenant, name: 'Demo', allotment_description: 'Office' };
  let changed = false;
  const effect = hasHistory ? 'Deactivate: Demo' : 'Delete: Demo';
  const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
  const reason = vi.spyOn(window, 'prompt').mockReturnValue('Remove unused or retired record');
  const reply = body => Promise.resolve({ ok: true, json: async () => body });
  const { container, close } = await signedInApp((url, options) => {
    if (url.endsWith('/tenants/1/deletion-preview/')) return reply({ affected: [effect], confirmation: 'reviewed' });
    if (url.endsWith('/tenants/1/') && options.method === 'DELETE') {
      changed = true;
      return hasHistory ? reply({ soft_delete: true }) : Promise.resolve({ ok: true, status: 204 });
    }
    if (url.endsWith('/tenants/')) return reply(changed ? (hasHistory ? [{ ...record, active: false }] : []) : [record]);
    return null;
  });
  try {
    await act(async () => [...container.querySelectorAll('nav button')].find(node => node.textContent === 'Allotments').click());
    const action = () => container.querySelector('[aria-label="Delete allotment for Demo — Office"]');
    await act(async () => action().click());
    expect(confirm).toHaveBeenCalledWith(expect.stringContaining(effect));
    expect(changed).toBe(false);
    expect(reason).not.toHaveBeenCalled();
    await act(async () => action().click());
    const [, options] = global.fetch.mock.calls.find(([url, request]) =>
      url.endsWith('/tenants/1/') && request.method === 'DELETE');
    expect(JSON.parse(options.body)).toEqual({ change_reason: 'Remove unused or retired record', confirmation: 'reviewed' });
    expect(container.textContent).toContain(hasHistory ? 'Allotment deactivated' : 'Allotment deleted');
    if (hasHistory) expect(container.querySelector('tbody').textContent).toContain('INACTIVE');
    else expect(action()).toBeNull();
  } finally { close(); confirm.mockRestore(); reason.mockRestore(); }
});

test("bottom Allotments pagination stays in sync and returns focus to the results", async () => {
  const tenants = Array.from({ length: 22 }, (_, index) => ({
    ...sampleTenant, id: index + 1, name: `Allottee ${String(index + 1).padStart(2, "0")}`,
  }));
  const { container, close } = await signedInApp(url => url === '/api/tenants/'
    ? Promise.resolve({ ok: true, json: async () => tenants }) : null);
  const button = (parent, text) => [...parent.querySelectorAll('button')].find(node => node.textContent === text);
  try {
    await act(async () => button(container, 'Allotments').click());
    const top = container.querySelector('[aria-label="allotments pagination"]');
    const bottom = container.querySelector('[aria-label="Allotments pagination below table"]');
    const table = container.querySelector('[aria-label="Scrollable records"]');
    expect(bottom.previousElementSibling).toBe(table);
    expect(button(bottom, 'Prev').disabled).toBe(true);
    act(() => button(bottom, 'Next').click());
    for (const pager of [top, bottom]) {
      expect(pager.textContent).toContain('Showing 11-20 of 22 allotments');
    }
    expect(table.querySelector('tbody tr').textContent).toContain('Allottee 11');
    expect(document.activeElement).toBe(table);
    act(() => button(top, 'Next').click());
    expect(button(bottom, 'Next').disabled).toBe(true);
    act(() => choose(bottom.querySelector('select'), '15'));
    expect(top.querySelector('select').value).toBe('15');
    expect(table.querySelectorAll('tbody tr')).toHaveLength(15);
    act(() => choose(bottom.querySelector('select'), '25'));
    expect(container.querySelector('[aria-label="Allotments pagination below table"]')).toBeNull();
    expect(top.textContent).toContain('Showing 1-22 of 22 allotments');
  } finally { close(); }
});
