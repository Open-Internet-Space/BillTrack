import { useEffect, useState } from 'react';
import API from '../../api';
import Pagination, { usePagination } from '../../Pagination';
import { formatDate } from '../../shared/format';

const statuses = {
  pending: 'Pending', submitted: 'Submitted', overdue: 'Overdue', issue: 'Non-compliant',
  verified: 'Verified', verified_late: 'Verified late', not_applicable: 'Not applicable',
};
const kinds = { gst: 'GSTIN evidence', food: 'FSSAI licence or registration', performance: 'Performance review', other: 'Other condition' };

export function CompliancePage({ revision, onAdd, onEdit, onFlag, onOpenAllotment }) {
  const [state, setState] = useState({ rows: [], loading: true, error: '' });
  const [retry, setRetry] = useState(0);
  const [query, setQuery] = useState('');
  const [kind, setKind] = useState('');
  const [status, setStatus] = useState('');
  useEffect(() => {
    let active = true;
    setState(previous => ({ ...previous, loading: true, error: '' }));
    API.getAll('/allotment-requirements/').then(rows => {
      if (active) setState({ rows, loading: false, error: '' });
    }).catch(error => {
      if (active) setState({ rows: [], loading: false, error: error.message });
    });
    return () => { active = false; };
  }, [revision, retry]);
  const rows = state.rows.filter(row => (!kind || row.kind === kind) && (!status || row.status === status)
    && [row.register_label, row.tenant_name, row.kind_label, row.submission_reference, row.unresolved_issue].some(value => (value || '').toLowerCase().includes(query.trim().toLowerCase())));
  const pagination = usePagination(rows);
  return <section aria-labelledby="compliance-title">
    <div className="section-heading"><h1 id="compliance-title">Compliance</h1>
      <button className="btn-primary" onClick={onAdd}>Add requirement</button></div>
    <div className="card estate-form-grid estate-inset">
      <label htmlFor="compliance-search">Search allottee, requirement or shortfall<input id="compliance-search" className="inp"
        type="search" value={query} onChange={event => setQuery(event.target.value)} /></label>
      <label htmlFor="compliance-kind">Requirement<select id="compliance-kind" className="inp" value={kind} onChange={event => setKind(event.target.value)}>
        <option value="">All requirements</option>{Object.entries(kinds).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <label htmlFor="compliance-status">Status<select id="compliance-status" className="inp" value={status} onChange={event => setStatus(event.target.value)}>
        <option value="">All statuses</option>{Object.entries(statuses).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
    </div>
    {state.loading ? <p role="status">Loading compliance records…</p> : state.error ? <div role="alert">
      <p>{state.error}</p><button className="btn-ghost" onClick={() => setRetry(value => value + 1)}>Retry</button>
    </div> : rows.length ? <>
      <div className="card" style={{ overflowX: 'auto', marginTop: 16 }} tabIndex={0} role="region" aria-label="Compliance records">
        <table style={{ width: '100%' }}>
          <thead><tr><th scope="col">Allottee</th><th scope="col">Requirement</th><th scope="col">Due</th><th scope="col">Status</th><th scope="col">Action</th></tr></thead>
          <tbody>{pagination.pageRows.map(row => <tr key={row.id}>
            <td><button className="btn-ghost" onClick={() => onOpenAllotment({ allotment: row.allotment })}>{row.register_label || row.tenant_name}</button></td>
            <td>{row.kind_label || kinds[row.kind]}</td>
            <td>{!row.applicable ? '—' : row.action_due_date ? formatDate(row.action_due_date) : row.kind === 'food' ? 'Before food sales' : '—'}</td>
            <td>{statuses[row.status] || row.status}{row.unresolved_issue && <div>{row.unresolved_issue}</div>}</td>
            <td><div className="row-actions">
              <button className="btn-ghost" onClick={() => onEdit(row)}>Update evidence</button>
              {(row.applicable || row.unresolved_issue) && <button className="btn-ghost" onClick={() => onFlag(row)}>
                {row.unresolved_issue ? 'Edit shortfall' : 'Flag non-compliance'}
              </button>}
            </div></td>
          </tr>)}</tbody>
        </table>
      </div>
      <div className="estate-pagination"><Pagination pagination={pagination} label="compliance requirements" /></div>
    </> : <p>{query || kind || status ? 'No requirements match these filters.' : 'No compliance requirements have been recorded.'}</p>}
  </section>;
}
