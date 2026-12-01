export function StatusBadge({ value }) {
  const styles = {
    // Lead statuses
    New: 'bg-slate-100 text-slate-700 border-slate-200',
    Contacted: 'bg-sky-50 text-sky-700 border-sky-200',
    Interested: 'bg-indigo-50 text-indigo-700 border-indigo-200',
    Negotiation: 'bg-amber-50 text-amber-700 border-amber-200',
    Converted: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    Lost: 'bg-rose-50 text-rose-700 border-rose-200',

    // Priorities
    'High Priority': 'bg-emerald-50 text-emerald-700 border-emerald-200',
    'Medium Priority': 'bg-amber-50 text-amber-700 border-amber-200',
    'Low Priority': 'bg-slate-100 text-slate-600 border-slate-200',

    // Follow-up statuses
    Pending: 'bg-amber-50 text-amber-700 border-amber-200',
    Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    Overdue: 'bg-rose-50 text-rose-700 border-rose-200',

    // Roles
    Admin: 'bg-purple-50 text-purple-700 border-purple-200',
    Manager: 'bg-blue-50 text-blue-700 border-blue-200',
    'Sales Employee': 'bg-teal-50 text-teal-700 border-teal-200',
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
        styles[value] || 'bg-slate-100 text-slate-700 border-slate-200'
      }`}
    >
      {value || '—'}
    </span>
  );
}

export function formatCurrency(amount) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(Number(amount || 0));
}

export function formatDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  });
}

export function formatDateTime(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}
