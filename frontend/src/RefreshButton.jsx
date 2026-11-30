export default function RefreshButton({ onRefresh, busy = false, label = '↻ Refresh' }) {
  return <button type="button" className="btn-ghost" onClick={onRefresh} disabled={busy || !onRefresh} style={{ padding: '8px 14px', fontSize: 12 }}>
    {busy ? 'Refreshing…' : label}
  </button>;
}
