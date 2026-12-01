
export const formatCurrency = (n) =>
  "₹ " + Number(n || 0).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const formatDate = (d) => d ? new Date(d).toLocaleDateString("en-IN") : "—";

export function formatTermEnd(term) {
  const end = term.effective_end || term.end_date;
  if (end) return formatDate(end);
  return term.end_basis === 'work_completion' ? 'Until work completion' : 'No fixed end date';
}

export const allotteeLabel = allottee => allottee.display_name || [allottee.name, allottee.allotment_description].filter(Boolean).join(" — ");

export const collectionAlertLabel = {
  warning: "Payment warning due",
  electricity_escalation: "Electricity disconnection notice due",
};
