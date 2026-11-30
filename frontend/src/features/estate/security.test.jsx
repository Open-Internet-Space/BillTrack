import { vi } from 'vitest';
import { act, choose, fillInput, signedInApp, createRoot } from '../../test-support/app';
import { EstateSecurity, SecurityDecisionForm, SecurityReceiptCorrectionForm } from './EstateSecurity';
import API from '../../api';

const reply=data=>Promise.resolve({ok:true,json:async()=>data});
const button=(container,label)=>[...container.querySelectorAll('button')].find(node=>node.textContent.trim()===label);
const account={id:91,shop_code:'A101',tenant:1,required_amount:'5500.00',held:'1000.00',received:'1000.00',refunded:'0.00',applied:'0.00',forfeited:'0.00',refund_review_due:'2027-03-31',movements:[],clearance_issues:['Handover pending']};
test('an unreviewed deposit shows estimated amount and a pending balance', async () => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  const unreviewed = { ...account, required_amount: null, outstanding_requirement: null,
    requirement_suggestion: { initial_monthly_rent: '4560.00', required_amount: '13700.00' },
    recorded_offer: { reference: 'Saved offer', issued_on: '2025-09-03', pre_order_due_date: '2025-09-10' } };
  const get = vi.spyOn(API, 'get').mockResolvedValue(unreviewed);
  const container = document.createElement('div');
  document.body.appendChild(container);
  const root = createRoot(container);
  try {
    await act(async () => root.render(<EstateSecurity originalAward={91} chain={[]} setModal={() => {}} user={{ is_superuser: true }} />));
    expect(container.textContent).toContain('Calculated deposit for review');
    expect(container.textContent).toContain('Pending review');
    const actions = container.querySelector('.estate-actions');
    expect([...actions.querySelectorAll('button')].slice(0, 2).map(node => node.textContent))
      .toEqual(['Edit deposit requirement', 'Record deposit receipt']);
    await act(async () => root.render(<SecurityDecisionForm account={unreviewed} action="requirement" chain={[]} onClose={() => {}} />));
    expect(container.querySelector('#security-initial-rent').value).toBe('4560.00');
    expect(container.querySelector('#security-required-amount').value).toBe('13700.00');
    expect(container.querySelector('#security-decision-reference').value).toBe('Saved offer');
    expect(container.querySelector('#security-offer-date').value).toBe('2025-09-03');
    expect(container.querySelector('#security-pre-order-due-date').value).toBe('2025-09-10');
    act(() => fillInput(container.querySelector('#security-initial-rent'), '4600'));
    expect(container.querySelector('#security-required-amount').value).toBe('');
    act(() => fillInput(container.querySelector('#security-decision-reference'), 'Updated offer'));
    expect(container.querySelector('#security-decision-reference').value).toBe('Updated offer');
  } finally { act(() => root.unmount()); container.remove(); get.mockRestore(); }
});

test('existing receipts use the edit action and the form submits the selected amount and reason', async () => {
  global.IS_REACT_ACT_ENVIRONMENT = true;
  const receipts = [{ id: 7, kind: 'received', amount: '1000.00', reference: 'Voucher 7', effective_date: '2026-01-01' }];
  const get = vi.spyOn(API, 'get').mockResolvedValue({ ...account, movements: receipts });
  const container = document.createElement('div');
  document.body.appendChild(container);
  const root = createRoot(container);
  const open = vi.fn();
  const save = vi.fn();
  try {
    await act(async () => root.render(<EstateSecurity originalAward={91} chain={[]} setModal={open} user={{ is_superuser: true }} />));
    expect(button(container, 'Record deposit receipt')).toBeUndefined();
    await act(async () => button(container, 'Edit deposited amount').click());
    expect(open).toHaveBeenCalledWith(expect.objectContaining({ type: 'securityReceiptCorrection', receipts }));
    await act(async () => root.render(<SecurityReceiptCorrectionForm account={account} receipts={receipts} onSave={save} />));
    const amount = container.querySelector('#correct-deposit-amount');
    expect(amount.value).toBe('1000.00');
    act(() => fillInput(amount, '900'));
    act(() => fillInput(container.querySelector('#correct-deposit-reason'), 'Corrected voucher amount'));
    await act(async () => container.querySelector('form').dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })));
    expect(save).toHaveBeenCalledWith(7, { amount: '900', expected_amount: '1000.00', change_reason: 'Corrected voucher amount' });
  } finally { act(() => root.unmount()); container.remove(); get.mockRestore(); }
});

test('staff record actual deposit receipts against the original award and cannot approve decisions',async()=>{
  const fixture=(url,options)=>url.includes('/estate-security/')?reply(account):url.includes('/allotments/')?reply([{id:11,shop:1,shop_code:'A101',tenant:1,original_award_id:91,award_reference:'Renewal'}]):url.includes('/shops/')?reply([{id:1,code:'A101',name:'Shop'}]):url.includes('/security-movements/')?reply({id:1}):null;
  const {container,close}=await signedInApp(fixture);
  try{
    await act(async()=>button(container,'Allotments').click());
    await act(async()=>button(container,'View term history').click());await act(async()=>button(container,'Details').click());
    expect(button(container,'Edit deposit requirement')).toBeUndefined();
    await act(async()=>button(container,'Record deposit receipt').click());
    for(const [id,value] of [['security-receipt-amount','400'],['security-receipt-reference','DD-42'],['security-receipt-reason','Actual security receipt evidence']]) await act(async()=>fillInput(container.querySelector(`#${id}`),value));
    await act(async()=>container.querySelector('form[aria-label="Security deposit receipt"]').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));
    const request=global.fetch.mock.calls.find(([url,options])=>url.endsWith('/security-movements/')&&options.method==='POST');
    expect(JSON.parse(request[1].body)).toMatchObject({original_award:91,amount:'400',reference:'DD-42'});
  }finally{close();}
});

test('security confirmation requires the reviewed values and changing them invalidates it',async()=>{
  global.IS_REACT_ACT_ENVIRONMENT=true;
  const post=vi.spyOn(API,'post').mockResolvedValue({before:account,after:{...account,required_amount:'5400.00'},confirmation:'signed-security'});
  const container=document.createElement('div');document.body.appendChild(container);const root=createRoot(container);const save=vi.fn();
  try{
    await act(async()=>root.render(<SecurityDecisionForm account={account} action="requirement" chain={[]} bills={[]} onSave={save} onClose={()=>{}} />));
    expect(container.querySelector('#security-timing').value).toBe('');
    act(()=>choose(container.querySelector('#security-timing'),'before'));
    act(()=>fillInput(container.querySelector('#security-offer-date'),'2025-09-01'));
    act(()=>fillInput(container.querySelector('#security-pre-order-due-date'),'2025-09-12'));
    for(const [id,value] of [['security-initial-rent','1800'],['security-decision-reference','Approval-1'],['security-decision-reason','Reviewed initial rent basis']]) await act(async()=>fillInput(container.querySelector(`#${id}`),value));
    expect(button(container,'Confirm reviewed security decision')).toBeUndefined();
    await act(async()=>container.querySelector('form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));
    expect(post).toHaveBeenCalledWith('/estate-security/91/decision-preview/', expect.objectContaining({
      timing:'before',offer_date:'2025-09-01',pre_order_due_date:'2025-09-12'
    }));
    await act(async()=>button(container,'Confirm reviewed security decision').click());
    expect(save).toHaveBeenCalledWith({confirmation:'signed-security'});
    await act(async()=>fillInput(container.querySelector('#security-initial-rent'),'1900'));
    expect(button(container,'Confirm reviewed security decision')).toBeUndefined();
  }finally{act(()=>root.unmount());container.remove();post.mockRestore();}
});

test('bill applications load current eligible bills even when the main bill list was not visited',async()=>{
  global.IS_REACT_ACT_ENVIRONMENT=true;
  const get=vi.spyOn(API,'getAll').mockResolvedValue([{id:8,allotment:11,shop_code:'A101',invoice_no:'CURRENT-8',balance_due:'400',penalty:'0'}]);
  const container=document.createElement('div');document.body.appendChild(container);const root=createRoot(container);
  try{
    await act(async()=>root.render(<SecurityDecisionForm account={account} action="apply_bill" chain={[{id:11}]} bills={[]} onSave={()=>{}} onClose={()=>{}} />));
    expect(get).toHaveBeenCalledWith('/bills/?tenant=1');
    expect(container.querySelector('select').textContent).toContain('CURRENT-8');
  }finally{act(()=>root.unmount());container.remove();get.mockRestore();}
});
