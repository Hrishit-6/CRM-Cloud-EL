import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Mail, Phone, Building2, MapPin, MessageSquarePlus } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { StatusBadge, formatCurrency, formatDate, formatDateTime } from '../components/StatusBadge';

export default function CustomerDetailsPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { addToast } = useToast();
  const canEdit = user?.role === 'Admin' || user?.role === 'Sales Employee';

  const [customer, setCustomer] = useState(null);
  const [loading, setLoading] = useState(true);
  const [interactionForm, setInteractionForm] = useState({
    interaction_type: 'Call',
    outcome: 'Completed',
    summary: '',
  });
  const [submitting, setSubmitting] = useState(false);

  const loadCustomer = async () => {
    try {
      setLoading(true);
      const res = await api.getCustomer(id);
      setCustomer(res.customer);
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCustomer();
  }, [id]);

  const handleLogInteraction = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api.addCustomerInteraction(id, interactionForm);
      addToast('Interaction logged.');
      setInteractionForm({ interaction_type: 'Call', outcome: 'Completed', summary: '' });
      await loadCustomer();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading customer profile...</div>;
  }

  if (!customer) {
    return <div className="p-8 text-center text-sm text-rose-600">Customer not found.</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/customers" className="p-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50">
          <ArrowLeft className="w-4 h-4 text-slate-700" />
        </Link>
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{customer.full_name}</h1>
          <p className="text-sm text-slate-500">
            Customer #{customer.id} • {customer.customer_type} • Registered {formatDate(customer.registration_date)}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Profile Card */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
          <h2 className="text-base font-semibold text-slate-900">Contact &amp; Account Info</h2>
          <div className="space-y-2.5 text-sm text-slate-700">
            <p className="flex items-center gap-2"><Mail className="w-4 h-4 text-slate-400" /> {customer.email}</p>
            <p className="flex items-center gap-2"><Phone className="w-4 h-4 text-slate-400" /> {customer.phone}</p>
            <p className="flex items-center gap-2"><Building2 className="w-4 h-4 text-slate-400" /> {customer.company || '—'}</p>
            <p className="flex items-center gap-2"><MapPin className="w-4 h-4 text-slate-400" /> {customer.address || '—'}</p>
          </div>
          <div className="pt-3 border-t border-slate-100 text-xs text-slate-500">
            Assigned Employee: <strong className="text-slate-800">{customer.assigned_employee_name || 'Unassigned'}</strong>
          </div>
          {customer.notes && (
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs text-slate-600">
              {customer.notes}
            </div>
          )}
        </div>

        {/* Leads & Interactions */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-base font-semibold text-slate-900 mb-3">Associated Leads ({customer.leads?.length || 0})</h2>
            {customer.leads?.length === 0 ? (
              <p className="text-sm text-slate-500">No leads associated with this customer yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {customer.leads.map((lead) => (
                  <div key={lead.id} className="py-3 flex items-center justify-between gap-3">
                    <div>
                      <Link to={`/leads/${lead.id}`} className="text-sm font-semibold text-indigo-600 hover:underline">
                        {lead.lead_name}
                      </Link>
                      <p className="text-xs text-slate-500">
                        Source: {lead.lead_source} • Value: {formatCurrency(lead.expected_deal_value)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge value={lead.status} />
                      {lead.latest_prediction && (
                        <StatusBadge value={lead.latest_prediction.priority} />
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
            <h2 className="text-base font-semibold text-slate-900">Interaction History</h2>
            {canEdit && (
              <form onSubmit={handleLogInteraction} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <select
                    value={interactionForm.interaction_type}
                    onChange={(e) => setInteractionForm({ ...interactionForm, interaction_type: e.target.value })}
                    className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="Call">Call</option>
                    <option value="Email">Email</option>
                    <option value="Meeting">Meeting</option>
                    <option value="Demo">Demo</option>
                    <option value="Note">Note</option>
                  </select>
                  <select
                    value={interactionForm.outcome}
                    onChange={(e) => setInteractionForm({ ...interactionForm, outcome: e.target.value })}
                    className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="Completed">Completed</option>
                    <option value="Positive">Positive</option>
                    <option value="Follow-up Needed">Follow-up Needed</option>
                    <option value="No Answer">No Answer</option>
                  </select>
                </div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    required
                    minLength={3}
                    value={interactionForm.summary}
                    onChange={(e) => setInteractionForm({ ...interactionForm, summary: e.target.value })}
                    placeholder="Log interaction summary..."
                    className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  />
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium"
                  >
                    <MessageSquarePlus className="w-4 h-4" />
                    Log
                  </button>
                </div>
              </form>
            )}

            <div className="divide-y divide-slate-100">
              {customer.interactions?.length === 0 ? (
                <p className="text-sm text-slate-500">No interactions recorded yet.</p>
              ) : (
                customer.interactions.map((item) => (
                  <div key={item.id} className="py-3">
                    <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                      <span className="font-semibold text-slate-800">
                        {item.interaction_type} • {item.outcome}
                      </span>
                      <span>{formatDateTime(item.interaction_date)}</span>
                    </div>
                    <p className="text-sm text-slate-700">{item.summary}</p>
                    <p className="text-xs text-slate-400 mt-0.5">Logged by {item.employee_name}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
