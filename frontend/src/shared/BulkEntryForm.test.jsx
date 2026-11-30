
import { act, choose, fillInput, signedInApp } from '../test-support/app';

const reply = data => ({ ok: true, json: async () => data });

test('the Allotments toolbar previews and saves multiple profile rows', async () => {
  const { container, close } = await signedInApp(url => {
    if (url.endsWith('/tenants/bulk-preview/')) return reply({ valid: true, confirmation: 'reviewed', rows: [
      { row: 1, label: 'First' }, { row: 2, label: 'Second' },
    ] });
    if (url.endsWith('/tenants/bulk-confirm/')) return reply({ created_count: 2 });
  });
  const button = text => [...container.querySelectorAll('button')].find(node => node.textContent === text);
  const field = label => container.querySelector('[aria-label="' + label + '"]');
  const preview = () => container.querySelector('dialog form').dispatchEvent(
    new Event('submit', { bubbles: true, cancelable: true })
  );
  try {
    await act(async () => button('Allotments').click());
    await act(async () => button('Bulk allotments').click());
    expect(button('Save batch').disabled).toBe(true);
    act(() => fillInput(field('Allottee name, row 1'), 'First'));
    act(() => fillInput(field('Type, row 1'), 'Bank'));
    act(() => button('Add row').click());
    act(() => fillInput(field('Allottee name, row 2'), 'Second'));
    act(() => fillInput(field('Type, row 2'), 'Office'));
    await act(async () => preview());
    expect(button('Save batch').disabled).toBe(false);
    act(() => fillInput(field('Type, row 2'), 'Canteen'));
    expect(button('Save batch').disabled).toBe(true);
    await act(async () => preview());
    await act(async () => button('Save batch').click());
    const [, request] = global.fetch.mock.calls.find(([url]) => url.endsWith('/tenants/bulk-confirm/'));
    expect(JSON.parse(request.body)).toEqual({
      rows: [{ name: 'First', type: 'Bank' }, { name: 'Second', type: 'Canteen' }], confirmation: 'reviewed',
    });
    expect(container.querySelector('dialog')).toBeNull();
  } finally { close(); }
});

test('Bills loads the selected months terms and previews a utility row without taking a rent input', async () => {
  const { container, close } = await signedInApp(url => {
    if (url.includes('/bills/monthly-utility-template/?')) return reply({
      terms: [{ allotment: 12, allottee_label: 'Example store — Award 1' }], truncated: false,
    });
    if (url.endsWith('/bills/monthly-utility-preview/')) return reply({
      valid: true, confirmation: 'reviewed', rows: [{ row: 1, rent: '1200.00', total: '1232.00' }],
    });
  });
  const button = text => [...container.querySelectorAll('button')].find(node => node.textContent === text);
  const field = label => container.querySelector('[aria-label="' + label + '"]');
  try {
    await act(async () => button('Bills').click());
    await act(async () => button('Bulk monthly utilities').click());
    expect(button('Download XLSX template').disabled).toBe(true);
    act(() => fillInput(container.querySelector('dialog input[type="month"]'), '2026-10'));
    await act(async () => button('Load allotment terms').click());
    act(() => choose(field('Allotment term, row 1'), '12'));
    act(() => fillInput(field('Electricity charge (₹), row 1'), '32'));
    act(() => fillInput(field('Meter readings / units, row 1'), '100 to 110'));
    act(() => fillInput(field('Water charge (₹), row 1'), '0'));
    await act(async () => container.querySelector('dialog form').dispatchEvent(
      new Event('submit', { bubbles: true, cancelable: true })
    ));
    expect(button('Save batch').disabled).toBe(false);
    const [, request] = global.fetch.mock.calls.find(([url]) => url.endsWith('/bills/monthly-utility-preview/'));
    expect(JSON.parse(request.body)).toEqual({
      year: '2026', month: '10', rows: [{ allotment: '12', electric: '32', electric_reading: '100 to 110', water: '0' }],
    });
    expect(container.querySelector('[aria-label="Batch preview"]').textContent).toContain('Rent');
  } finally { close(); }
});
