
import { useState } from 'react';
import API from '../api';
import { formatCurrency } from './format';

const allotmentFields = [
  ['name', 'Allottee name'], ['type', 'Type'], ['allotment_description', 'Description'],
  ['contact', 'Contact'], ['email', 'Email'], ['gstin', 'GSTIN'], ['address', 'Address'],
];
const utilityFields = [
  ['allotment', 'Allotment term'], ['electric', 'Electricity charge (₹)'],
  ['electric_reading', 'Meter readings / units'], ['water', 'Water charge (₹)'],
];

export function BulkEntryForm({ utilities, onClose, onCommit }) {
  const fields = utilities ? utilityFields : allotmentFields;
  const endpoint = utilities ? '/bills/monthly-utility' : '/tenants/bulk';
  const title = utilities ? 'Bulk monthly utilities' : 'Bulk allotments';
  const [period, setPeriod] = useState('');
  const [terms, setTerms] = useState(null);
  const [mode, setMode] = useState('web');
  const [rows, setRows] = useState([{ key: 1 }]);
  const [nextKey, setNextKey] = useState(2);
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [year, month] = period.split('-');
  const periodQuery = utilities ? 'year=' + year + '&month=' + month : '';
  const invalidate = () => { setPreview(null); setError(''); };

  const run = async task => {
    setBusy(true);
    setError('');
    try {
      await task();
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  };

  const edit = (key, field, value) => {
    invalidate();
    setRows(current => current.map(row => row.key === key ? { ...row, [field]: value } : row));
  };

  const download = format => run(async () => {
    const params = new URLSearchParams(periodQuery);
    params.set('format_type', format);
    const blob = await API.document(endpoint + '-template/?' + params);
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = (utilities ? 'monthly_utilities-' + period : 'allotments') + '.' + format;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  const sendBatch = save => {
    const confirmation = save ? preview.confirmation : undefined;
    const url = endpoint + (save ? '-confirm/' : '-preview/');
    const periodData = utilities ? { year, month } : {};
    if (mode === 'file') {
      const form = new FormData();
      form.append('file', file);
      Object.entries(periodData).forEach(([field, value]) => form.append(field, value));
      if (save) form.append('confirmation', confirmation);
      return API.upload(url, form, save);
    }
    const values = rows.map(({ key, ...row }) => row);
    return API.post(url, { ...periodData, rows: values, confirmation });
  };

  const previewBatch = () => run(async () => {
    setPreview(null);
    setPreview(await sendBatch(false));
  });

  const append = () => {
    invalidate();
    setRows(current => [...current, { key: nextKey }]);
    setNextKey(nextKey + 1);
  };

  return <form style={{ width: 'min(1080px, 76vw)' }} onSubmit={event => { event.preventDefault(); previewBatch(); }}>
    <h2 id="modal-title">{title}</h2>
    <p>{utilities
      ? 'Choose a billing month. Enter the electricity charge, meter-reading details and water charge for each term. BillTrack uses its recorded rent schedule. Enter 0 when no utility charge applies.'
      : 'Enter an allottee name and type for each profile. Use a description to distinguish separate allotments for the same name. Contract details can be recorded later.'}</p>
    <fieldset disabled={busy} style={{ border: 0, padding: 0, margin: 0, minWidth: 0 }}>
      {utilities && <label>Billing month
        <input className="inp" type="month" value={period} min="2000-01" max="2100-12" required onChange={event => {
          invalidate(); setPeriod(event.target.value); setTerms(null); setRows([{ key: 1 }]); setNextKey(2); setFile(null);
        }} />
      </label>}
      <div className="toolbar-actions" style={{ display: 'flex', gap: 8, flexWrap: 'wrap', margin: '12px 0' }}>
        <button type="button" className="btn-ghost" disabled={utilities && !period} onClick={() => download('xlsx')}>Download XLSX template</button>
        <button type="button" className="btn-ghost" disabled={utilities && !period} onClick={() => download('xml')}>Download XML template</button>
      </div>
      <label>Entry method
        <select className="inp" value={mode} onChange={event => { invalidate(); setMode(event.target.value); }}>
          <option value="web">Enter rows in BillTrack</option>
          <option value="file">Upload XLSX or XML</option>
        </select>
      </label>
      {mode === 'file' ? <div style={{ marginTop: 12 }}>
        <label>Completed template
          <input key={period} className="inp" type="file" accept=".xlsx,.xml" required={!file} onChange={event => {
            invalidate(); setFile(event.target.files[0] || null);
          }} />
        </label>
        {file && <p>Selected file · {file.name}</p>}
      </div> : <>
        {utilities && <div className="toolbar-actions" style={{ display: 'flex', gap: 8, margin: '12px 0' }}>
          <button type="button" className="btn-ghost" disabled={!period} onClick={() => run(async () => {
            const options = await API.get(endpoint + '-template/?' + periodQuery);
            setTerms(options);
          })}>Load allotment terms</button>
          {Boolean(terms?.terms.length) && rows.length === 1 && Object.keys(rows[0]).length === 1 &&
            <button type="button" className="btn-ghost" onClick={() => {
              invalidate();
              setRows(terms.terms.map((term, index) => ({ key: index + 1, allotment: String(term.allotment) })));
              setNextKey(terms.terms.length + 1);
            }}>Add all listed terms</button>}
        </div>}
        {terms?.truncated && <p>The template and term list show the first 500 eligible terms. Save the first batch before loading more terms.</p>}
        {terms && !terms.terms.length && <p>No unbilled terms cover this month.</p>}
        {(!utilities || Boolean(terms?.terms.length)) && <>
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Bulk entry rows">
            <table>
              <thead><tr><th scope="col">Row</th>{fields.map(([field, label]) => <th key={field} scope="col">{label}</th>)}<th scope="col">Action</th></tr></thead>
              <tbody>{rows.map((row, index) => <tr key={row.key}>
                <th scope="row">{index + 1}</th>
                {fields.map(([field, label]) => <td key={field}>
                  {field === 'allotment' ? <select className="inp" aria-label={label + ', row ' + (index + 1)}
                    value={row[field] || ''} onChange={event => edit(row.key, field, event.target.value)}>
                    <option value="">Choose a term</option>
                    {terms.terms.map(term => <option key={term.allotment} value={term.allotment}>{term.allottee_label}</option>)}
                  </select> : <input className="inp" aria-label={label + ', row ' + (index + 1)} value={row[field] || ''}
                    style={{ minWidth: field === 'electric_reading' ? '14rem' : '8rem' }}
                    inputMode={field === 'electric' || field === 'water' ? 'decimal' : undefined}
                    onChange={event => edit(row.key, field, event.target.value)} />}
                </td>)}
                <td><button type="button" className="btn-ghost" aria-label={'Remove row ' + (index + 1)}
                  disabled={rows.length === 1} onClick={() => { invalidate(); setRows(current => current.filter(item => item.key !== row.key)); }}>Remove</button></td>
              </tr>)}</tbody>
            </table>
          </div>
          <button type="button" className="btn-ghost" disabled={rows.length >= 500} onClick={append}>Add row</button>
        </>}
      </>}
      {error && <p role="alert">{error}</p>}
      {preview && <section aria-label="Batch preview" style={{ marginTop: 12 }}>
        <h3>{preview.valid ? 'Ready to save' : 'Correct the rows listed below and preview again'}</h3>
        {utilities && <p>Billing month · {period}</p>}
        <ul>{preview.rows.map(row => <li key={row.row}>
          Row {row.row}{row.label ? ' · ' + row.label : ''}
          {row.errors ? ' · ' + Object.entries(row.errors).map(([field, issue]) =>
            field.replaceAll('_', ' ') + ' — ' + [].concat(issue).join(', ')).join(' · ')
            : utilities && ' · Rent ' + formatCurrency(row.rent) + ' · Total ' + formatCurrency(row.total)}
          {row.warnings?.length > 0 && <ul>{row.warnings.map(warning => <li key={warning}>{warning}</li>)}</ul>}
        </li>)}</ul>
      </section>}
    </fieldset>
    <div className="toolbar-actions" style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 16 }}>
      <button type="button" className="btn-ghost" disabled={busy} onClick={onClose}>Cancel</button>
      <button type="submit" className="btn-ghost" disabled={busy || (utilities && !period) || (mode === 'web' && utilities && !terms?.terms.length) || (mode === 'file' && !file)}>Preview batch</button>
      <button type="button" className="btn-primary" disabled={busy || !preview?.valid} onClick={() => onCommit(() => sendBatch(true))}>Save batch</button>
    </div>
    {busy && <p role="status">Working…</p>}
  </form>;
}
