import { useEffect, useState } from 'react';
import API from '../../api';
import Pagination, { usePagination } from '../../Pagination';
import { collectionAlertLabel, formatDate } from '../../shared/format';

export const attentionLabel = {
  ending: 'Allotment ending', expired_unvacated: 'Expired — handover pending',
  handover_unknown: 'Expired — possession not confirmed', requirement: 'Document or compliance action',
  revision_due: 'Review accepted rate / annual revision',
  charge_due: 'One-off charge overdue',
  vacation_overdue: 'Vacation deadline passed', bill_due: 'Bill balance overdue',
  collection_warning: collectionAlertLabel.warning, collection_electricity_escalation: collectionAlertLabel.electricity_escalation,
  renewal_review: 'Review extension and fee', legacy_review: 'Review historical bill assignment',
  temporary_extension_review: 'Temporary extension pending meeting approval',
  deposit_due: 'Security deposit overdue', refund_review: 'Security refund review overdue',
  security_review: 'Record reviewed security requirement',
  availability_unknown: 'Confirm premises availability',
};

export function EstateAttention({ onOpen, onOpenBills, refreshKey, premisesEnabled, expiryDays = 90 }) {
  const [state, setState] = useState({ loading: true, error: '', rows: [] });
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setState(old => ({ ...old, loading: true, error: '' }));
    API.getAll('/estate/attention/').then(rows => {
      if (active) setState({ loading: false, error: '', rows });
    }).catch(error => {
      if (active) setState(old => ({ ...old, loading: false, error: error.message }));
    });
    return () => { active = false; };
  }, [refreshKey, retry]);
  const pagination = usePagination(premisesEnabled ? state.rows : state.rows.filter(row => row.kind !== 'availability_unknown'));
  return <section className="card estate-attention" aria-label="Estate attention">
    <div className="section-heading"><strong>Allotment and estate attention</strong>
      <span>{state.rows[0]?.as_of ? `As of ${formatDate(state.rows[0].as_of)} · ` : ''}Expiry window: {expiryDays} days</span></div>
    {state.loading ? <p role="status" className="estate-inset">Loading estate actions…</p>
      : state.error ? <div role="alert" className="estate-inset"><p>{state.error}</p><button className="btn-ghost" onClick={() => setRetry(n => n + 1)}>Retry estate actions</button></div>
      : <><div className="estate-attention-list" tabIndex={0} role="region" aria-label="Estate actions">
        {pagination.pageRows.length ? pagination.pageRows.map((row, index) => <button
          className="dashboard-entry estate-attention-entry" key={`${row.kind}-${row.allotment || row.bill || row.shop}-${row.requirement || index}`}
          aria-label={row.bill ? `Open bill ${row.bill} for ${row.tenant_name}` : row.kind === 'availability_unknown'
            ? `Open premises ${row.register_label}` : `Open allotment ${row.allotment} for ${row.register_label || row.tenant_name}`}
          onClick={() => row.bill ? onOpenBills({tenant:row.tenant,billId:row.bill,allotment:row.allotment})
            : row.kind === 'availability_unknown' ? onOpen({ premises: true, premisesId: row.shop })
              : onOpen({ allotment: row.allotment, ...(row.charge ? {charge:row.charge} : {}) })}>
          <span><strong>{row.register_label || row.tenant_name}</strong><small>{attentionLabel[row.kind] || row.kind}{row.requirement_kind ? ` · ${row.requirement_label || row.requirement_kind}` : ''}</small></span>
          <span>{formatDate(row.due_date || row.end_date)}{row.days_overdue > 0 && <small>{row.days_overdue} days overdue</small>}{row.renewal_approved && <small>Renewal approved</small>}</span>
        </button>) : <p className="estate-inset">No estate actions are currently listed.</p>}
      </div><div className="estate-pagination"><Pagination pagination={pagination} label="estate actions" /></div></>}
  </section>;
}
