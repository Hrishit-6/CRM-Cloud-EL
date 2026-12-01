import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Search, Eye, Trash2, X, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { StatusBadge, formatCurrency, formatDate } from '../components/StatusBadge';

const LEAD_STATUSES = ['New', 'Contacted', 'Interested', 'Negotiation', 'Converted', 'Lost'];
const LEAD_SOURCES = ['Website', 'Referral', 'Cold Call', 'Email Campaign', 'Social Media', 'Trade Show', 'Partner'];
const CAMPAIGN_RESPONSES = ['Positive', 'Neutral', 'No Response', 'Negative'];

const EMPTY_LEAD = {
  lead_name: '',
  customer_id: '',
  lead_source: 'Website',
  engagement_score: 65,
  previous_interactions: 1,
  previous_campaign_response: 'Neutral',
  assigned_employee_id: '',
  status: 'New',
  expected_deal_value: 15000,
};

export default function LeadsPage() {
  const { user } = useAuth();
  const { addToast } = useToast();
  const canEdit = user?.role === 'Admin' || user?.role === 'Sales Employee';

  const [leads, setLeads] = useState([]);
  const [customers, setCustomers] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [sortBy, setSortBy] = useState('priority');

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_LEAD);
  const [saving, setSaving] = useState(false);

  const loadData = async () => {
    try {
      setLoading(true);
      const [leadsRes, custRes, usersRes] = await Promise.all([
        api.getLeads({ q: search, status: statusFilter, priority: priorityFilter, sort_by: sortBy }),
        api.getCustomers(),
        api.getUsers(),
      ]);
      setLeads(leadsRes.leads);
      setCustomers(custRes.customers);
      setEmployees(usersRes.users);
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [search, statusFilter, priorityFilter, sortBy]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...form,
        customer_id: Number(form.customer_id),
        engagement_score: Number(form.engagement_score),
        previous_interactions: Number(form.previous_interactions),
        expected_deal_value: Number(form.expected_deal_value),
        assigned_employee_id: form.assigned_employee_id ? Number(form.assigned_employee_id) : null,
      };
      const res = await api.createLead(payload);
      addToast(
        `Lead created! ML Priority: ${res.lead.latest_prediction?.priority || 'Generated'} (${res.lead.latest_prediction?.conversion_probability ?? 0}%)`
      );
      setModalOpen(false);
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setSaving(false);
    }
  };

  const handleStageChange = async (leadId, newStatus) => {
    try {
      await api.updateLead(leadId, { status: newStatus });
      addToast(`Lead stage updated to ${newStatus}.`);
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleDelete = async (lead) => {
    if (!window.confirm(`Delete lead "${lead.lead_name}"?`)) return;
    try {
      await api.deleteLead(lead.id);
      addToast('Lead deleted.');
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Lead Pipeline Management</h1>
          <p className="text-sm text-slate-500">
            Track stages (New → Contacted → Interested → Negotiation → Converted/Lost) with automatic ML scoring.
          </p>
        </div>
        {canEdit && (
          <button
            type="button"
            onClick={() => {
              setForm({
                ...EMPTY_LEAD,
                customer_id: customers[0]?.id || '',
                assigned_employee_id: user?.id || '',
              });
              setModalOpen(true);
            }}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium"
          >
            <Plus className="w-4 h-4" />
            Add Lead
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search leads or customers..."
            className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="">All Stages</option>
          {LEAD_STATUSES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="">All ML Priorities</option>
          <option value="High Priority">High Priority</option>
          <option value="Medium Priority">Medium Priority</option>
          <option value="Low Priority">Low Priority</option>
        </select>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="priority">Sort by ML Priority</option>
          <option value="probability">Sort by Probability</option>
          <option value="deal_value">Sort by Deal Value</option>
          <option value="created_at">Sort by Newest</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Lead / Customer</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Deal Value</th>
                <th className="px-4 py-3">Stage</th>
                <th className="px-4 py-3">ML Score &amp; Priority</th>
                <th className="px-4 py-3">Assigned Rep</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    Loading leads...
                  </td>
                </tr>
              ) : leads.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    No leads found.
                  </td>
                </tr>
              ) : (
                leads.map((lead) => (
                  <tr key={lead.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link to={`/leads/${lead.id}`} className="font-semibold text-slate-900 hover:text-indigo-600">
                        {lead.lead_name}
                      </Link>
                      <p className="text-xs text-slate-500">
                        {lead.customer_name} {lead.customer_company ? `(${lead.customer_company})` : ''}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{lead.lead_source}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {formatCurrency(lead.expected_deal_value)}
                    </td>
                    <td className="px-4 py-3">
                      {canEdit ? (
                        <select
                          value={lead.status}
                          onChange={(e) => handleStageChange(lead.id, e.target.value)}
                          className="px-2 py-1 text-xs font-medium border border-slate-200 rounded-lg bg-white"
                        >
                          {LEAD_STATUSES.map((s) => (
                            <option key={s} value={s}>{s}</option>
                          ))}
                        </select>
                      ) : (
                        <StatusBadge value={lead.status} />
                      )}
                    </td>
                    <td className="px-4 py-3">
                      {lead.latest_prediction ? (
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900">
                            {lead.latest_prediction.conversion_probability}%
                          </span>
                          <StatusBadge value={lead.latest_prediction.priority} />
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">Not scored</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-slate-700">{lead.assigned_employee_name || 'Unassigned'}</td>
                    <td className="px-4 py-3 text-slate-500">{formatDate(lead.created_at)}</td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <Link
                          to={`/leads/${lead.id}`}
                          className="p-1.5 rounded-lg text-slate-600 hover:bg-slate-100"
                          title="Lead Details"
                        >
                          <Eye className="w-4 h-4" />
                        </Link>
                        {canEdit && (
                          <button
                            type="button"
                            onClick={() => handleDelete(lead)}
                            className="p-1.5 rounded-lg text-slate-600 hover:bg-rose-50 hover:text-rose-600"
                            title="Delete Lead"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Lead Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-indigo-600" />
                <h2 className="text-lg font-bold text-slate-900">Create New Lead</h2>
              </div>
              <button type="button" onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Lead Title *</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={form.lead_name}
                  onChange={(e) => setForm({ ...form, lead_name: e.target.value })}
                  placeholder="e.g., Enterprise CRM Rollout"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Customer *</label>
                  <select
                    required
                    value={form.customer_id}
                    onChange={(e) => setForm({ ...form, customer_id: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">Select customer...</option>
                    {customers.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.full_name} ({c.company || c.customer_type})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Lead Source</label>
                  <select
                    value={form.lead_source}
                    onChange={(e) => setForm({ ...form, lead_source: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    {LEAD_SOURCES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Engagement Score (0–100)</label>
                  <input
                    type="number"
                    min={0}
                    max={100}
                    step="0.5"
                    required
                    value={form.engagement_score}
                    onChange={(e) => setForm({ ...form, engagement_score: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Previous Interactions</label>
                  <input
                    type="number"
                    min={0}
                    required
                    value={form.previous_interactions}
                    onChange={(e) => setForm({ ...form, previous_interactions: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Campaign Response</label>
                  <select
                    value={form.previous_campaign_response}
                    onChange={(e) => setForm({ ...form, previous_campaign_response: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    {CAMPAIGN_RESPONSES.map((r) => (
                      <option key={r} value={r}>{r}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Expected Deal Value ($)</label>
                  <input
                    type="number"
                    min={0}
                    step="100"
                    required
                    value={form.expected_deal_value}
                    onChange={(e) => setForm({ ...form, expected_deal_value: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Initial Stage</label>
                  <select
                    value={form.status}
                    onChange={(e) => setForm({ ...form, status: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    {LEAD_STATUSES.map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Assigned Employee</label>
                  <select
                    value={form.assigned_employee_id}
                    onChange={(e) => setForm({ ...form, assigned_employee_id: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">Unassigned</option>
                    {employees.map((emp) => (
                      <option key={emp.id} value={emp.id}>
                        {emp.full_name} ({emp.role})
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <p className="text-xs text-slate-500 bg-indigo-50 border border-indigo-100 rounded-lg p-2.5">
                Creating this lead will automatically run the Scikit-learn ML conversion model and store a priority prediction.
              </p>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 text-sm font-medium text-slate-700 border border-slate-300 rounded-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg disabled:opacity-60"
                >
                  {saving ? 'Creating & Scoring...' : 'Create Lead'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
