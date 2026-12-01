import { useEffect, useState } from 'react';
import API from '../../api';
import { formatDate, formatTermEnd } from '../../shared/format';
import { ModalOverlay } from '../../shared/ModalOverlay';
import { FormActions } from '../estate/EstateForms';

function coversBill(term, bill) {
  const month = String(bill.month).padStart(2, '0');
  const lastDay = new Date(Date.UTC(bill.year, bill.month, 0)).getUTCDate();
  const end = term.effective_end || term.end_date;
  return term.start_date <= `${bill.year}-${month}-${lastDay}`
    && (!end || end >= `${bill.year}-${month}-01`);
}

export function BulkBillLinkForm({ bills, onClose, onLinked }) {
  const [terms, setTerms] = useState(null);
  const [termId, setTermId] = useState('');
  const [reason, setReason] = useState('');
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    API.getAll(`/allotments/?tenant=${bills[0].tenant}`).then(rows => {
      if (!active) return;
      const options = rows.filter(term => bills.every(bill => coversBill(term, bill)));
      setTerms(options);
      if (options.length === 1) setTermId(String(options[0].id));
    }).catch(cause => {
      if (active) {
        setTerms([]);
        setError(cause.message);
      }
    });
    return () => { active = false; };
  }, [bills]);

  const submit = async event => {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError('');
    try {
      if (preview) {
        const result = await API.post('/bills/link-selected-confirm/', { confirmation: preview.confirmation });
        onLinked(result.linked_count);
      } else {
        setPreview(await API.post('/bills/link-selected-preview/', {
          bill_ids: bills.map(bill => bill.id), allotment: Number(termId), reason: reason.trim(),
        }));
      }
    } catch (cause) {
      setError(cause.message);
      if (preview) setPreview(null);
    } finally {
      setBusy(false);
    }
  };

  return <ModalOverlay onClose={onClose} saving={busy} error={error}>
    <form className="estate-form" onSubmit={submit}>
      <h2 id="modal-title">Link selected bills</h2>
      {preview ? <>
        <p><strong>{preview.award}</strong></p>
        <ul>{preview.bills.map(row => <li key={row.id}>{row.period} · {row.invoice}</li>)}</ul>
        <p>Bill amounts, payment receipts, and billing rules are retained.</p>
        <button type="button" className="btn-ghost" onClick={() => setPreview(null)}>Edit selection details</button>
      </> : <>
        <p>{bills.length} selected · {bills[0].tenant_display_name || bills[0].tenant_name}</p>
        {terms === null && <p role="status">Loading allotment terms…</p>}
        {terms?.length === 0 && !error && <p>Select bills that share an allotment term.</p>}
        <label>Allotment term
          <select className="inp" required value={termId} onChange={event => setTermId(event.target.value)}>
            <option value="">Choose an allotment term</option>
            {(terms || []).map(term => <option key={term.id} value={term.id}>
              {term.award_reference} · {formatDate(term.start_date)} – {formatTermEnd(term)}
            </option>)}
          </select>
        </label>
        <label>Reason for linking
          <textarea className="inp" required maxLength={2000} value={reason} onChange={event => setReason(event.target.value)} />
        </label>
      </>}
      <FormActions onClose={onClose} label={preview ? 'Confirm links' : 'Preview links'}
        disabled={!preview && (!termId || !reason.trim())} />
    </form>
  </ModalOverlay>;
}
