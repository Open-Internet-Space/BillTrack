import { act, signedInApp } from "../../test-support/app";

test("opening the dashboard uses its summary without downloading the bill or allottee registers", async () => {
  const { close } = await signedInApp();
  try {
    const requests = global.fetch.mock.calls.map(([url]) => url);
    expect(requests.some(url => url.endsWith('/dashboard/'))).toBe(true);
    expect(requests.some(url => /\/(bills|tenants)\/$/.test(url))).toBe(false);
  } finally { close(); }
});

test("dashboard identifies cash collections and keeps the last successful figures visible until a refresh succeeds", async () => {
  const reply = data => ({ ok: true, json: async () => data });
  let dashboardResponse = Promise.resolve(reply({ total_billed: 100, total_collected: 45 }));
  const { container, close } = await signedInApp(url => url.includes("/dashboard/") ? dashboardResponse : null);
  const dashboard = () => container.querySelector(".dashboard-page");
  const button = text => [...dashboard().querySelectorAll("button")].find(item => item.textContent.includes(text));
  const timestamp = () => dashboard().querySelector("time").dateTime;
  try {
    expect(dashboard().textContent).toContain("All records");
    expect(dashboard().textContent).toContain("Applied credits excluded");
    expect(dashboard().textContent).toContain("45% of total billed");
    const initialTimestamp = timestamp();

    let finishRefresh;
    dashboardResponse = new Promise(resolve => { finishRefresh = resolve; });
    await act(async () => button("Refresh").click());
    expect(dashboard().closest("[hidden]")).toBeNull();
    expect(dashboard().textContent).toContain("Refreshing…");
    expect(dashboard().textContent).toContain("₹ 45.00");
    expect(timestamp()).toBe(initialTimestamp);

    await act(async () => finishRefresh({ ok: false, json: async () => ({ detail: "Unavailable" }) }));
    expect(dashboard().closest("[hidden]")).toBeNull();
    expect(dashboard().querySelector('[role="alert"]').textContent).toContain("Showing the last successful update");
    expect(timestamp()).toBe(initialTimestamp);

    dashboardResponse = Promise.resolve(reply({ total_billed: 100, total_collected: 125 }));
    await act(async () => button("Retry refresh").click());
    expect(dashboard().querySelector('[role="alert"]')).toBeNull();
    expect(dashboard().textContent).toContain("125% of total billed");
    expect(dashboard().querySelector("progress").value).toBe(100);
  } finally { close(); }
});

test("dashboard panels can move and resize while collection progress stays in its card", async () => {
  const { container, close } = await signedInApp();
  try {
    const metric = [...container.querySelectorAll('.metrics-grid .card')]
      .find(card => card.querySelector('.metric-label').textContent === 'Collected');
    expect(metric.querySelector('progress[aria-label="Collection progress"]')).not.toBeNull();
    expect(container.textContent).not.toContain('Included above');
    expect(container.textContent).not.toContain('Security liability, separate from collections');
    const press = (label, key) => act(() => container.querySelector(`[aria-label="${label}"]`)
      .dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })));
    const panels = () => [...container.querySelectorAll('[data-dashboard-panel]')];
    press('Move Upcoming due dates', 'ArrowUp');
    expect(panels().map(panel => panel.dataset.dashboardPanel)).toEqual(['attention', 'upcoming', 'overdue']);
    press('Resize Upcoming due dates', 'ArrowRight');
    press('Resize Upcoming due dates', 'ArrowDown');
    expect(panels()[1].dataset.wide).toBe('true');
    expect(panels()[1].style.height).toBe('354px');
    expect(JSON.parse(localStorage.getItem('billtrack.dashboard.panels.v1')).order[1]).toBe('upcoming');
    expect([...container.querySelectorAll('.metrics-grid .card')][1]).toBe(metric);
  } finally { close(); }
});

test("dashboard keeps pagination without search or filter controls", async () => {
  const { container, close } = await signedInApp();
  try {
    expect(container.querySelector('#dashboard-search')).toBeNull();
    expect(container.querySelector('#dashboard-type')).toBeNull();
    expect(container.querySelector('input[type="search"]')).toBeNull();
    expect(container.querySelector('[aria-label="overdue allottees pagination"]')).not.toBeNull();
    expect(container.querySelector('[aria-label="upcoming bills pagination"]')).not.toBeNull();
  } finally { close(); }
});

test("dashboard upcoming bill opens the matching tenant and invoice context", async () => {
  const { container, close } = await signedInApp();
  const entry = [...container.querySelectorAll("button")].find(button => button.textContent.includes("TEST-1"));
  expect(entry).toBeDefined();
  await act(async () => entry.click());
  expect(container.querySelector("h1").textContent).toBe("Bills");
  expect(container.textContent).toContain("TEST-1");
  const tenantFilter = [...container.querySelectorAll("select")].find(select => [...select.labels].some(label => label.textContent === "Allottee"));
  expect(tenantFilter.value).toBe("1");
  close();
});

test("failed dashboard loading provides a retry that recovers", async () => {
  let fail = true;
  const { container, close } = await signedInApp(url => url.includes("/dashboard/") && fail
    ? Promise.resolve({ ok: false, json: async () => ({ detail: "Service unavailable" }) }) : null);
  expect(container.querySelector('[role="alert"]').textContent).toContain("Service unavailable");
  fail = false;
  await act(async () => [...container.querySelectorAll("button")].find(button => button.textContent === "Retry").click());
  expect(container.querySelector("h1").textContent).toBe("Dashboard");
  expect(container.querySelector('[role="alert"]')).toBeNull();
  close();
});
