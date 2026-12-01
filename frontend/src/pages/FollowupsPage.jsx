import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Play, Check, RotateCcw, Trash2, X, Bot } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { StatusBadge, formatDateTime } from '../components/StatusBadge';

export default function FollowupsPage() {
  const { user } = useAuth();
  const { addToast } = useToast();
  const canEdit = user?.role === 'Admin' || user?.role === 'Sales Employee';

  const [followups, setFollowups] = useState([]);
  const [leads, setLeads] = useState([]);
  const [employees, setEmployees] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [autoFilter, setAutoFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [runningAuto, setRunningAuto] = useState(false);

  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState({
    lead_id: '',
    assigned_employee_id: '',
    title: '',
    due_date: '',
    notes: '',
  });

  const loadData = async () => {
    try {
      setLoading(true);
      const [fuRes, leadsRes, usersRes] = await Promise.all([
        api.getFollowups({ status: statusFilter, is_automated: autoFilter }),
        api.getLeads(),
        api.getUsers(),
      ]);
      setFollowups(fuRes.followups);
      setLeads(leadsRes.leads);
      setEmployees(usersRes.users);
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [statusFilter, autoFilter]);

  const handleRunAutomation = async () => {
    setRunningAuto(true);
    try {
      const res = await api.runFollowupAutomation();
      const s = res.summary;
      addToast(
        `Checked ${s.checked_active_leads} active leads (${s.stale_days_threshold}d rule): created ${s.created_count}, skipped ${s.skipped_duplicates} duplicates, marked ${s.marked_overdue} overdue.`
      );
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setRunningAuto(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.createFollowup({
        ...form,
        lead_id: Number(form.lead_id),
        assigned_employee_id: form.assigned_employee_id ? Number(form.assigned_employee_id) : null,
        due_date: new Date(form.due_date).toISOString(),
      });
      addToast('Follow-up reminder created.');
      setModalOpen(false);
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleStatusToggle = async (fu, nextStatus) => {
    try {
      await api.updateFollowup(fu.id, { status: nextStatus });
      addToast(`Reminder marked ${nextStatus}.`);
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this follow-up reminder?')) return;
    try {
      await api.deleteFollowup(id);
      addToast('Reminder deleted.');
      await loadData();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const openModal = () => {
    const tomorrow = new Date(Date.now() + 24 * 3600 * 1000);
    const localIso = new Date(tomorrow.getTime() - tomorrow.getTimezoneOffset() * 60000)
      .toISOString()
      .slice(0, 16);
    setForm({
      lead_id: leads[0]?.id || '',
      assigned_employee_id: user?.id || '',
      title: '',
      due_date: localIso,
      notes: '',
    });
    setModalOpen(true);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Automated Follow-up Management</h1>
          <p className="text-sm text-slate-500">
            Rule: Active leads without contact for 3+ days automatically trigger deduplicated reminders (EventBridge / APScheduler).
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleRunAutomation}
            disabled={runningAuto}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium disabled:opacity-60"
          >
            <Play className="w-4 h-4" />
            {runningAuto ? 'Running...' : 'Run 3-Day Automation'}
          </button>
          {canEdit && (
            <button
              type="button"
              onClick={openModal}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium"
            >
              <Plus className="w-4 h-4" />
              New Reminder
            </button>
          )}
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap gap-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="">All Statuses</option>
          <option value="Pending">Pending</option>
          <option value="Overdue">Overdue</option>
          <option value="Completed">Completed</option>
        </select>
        <select
          value={autoFilter}
          onChange={(e) => setAutoFilter(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="">All Sources (Manual &amp; Auto)</option>
          <option value="true">Automated Reminders Only</option>
          <option value="false">Manual Reminders Only</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Reminder</th>
                <th className="px-4 py-3">Lead / Customer</th>
                <th className="px-4 py-3">Assigned To</th>
                <th className="px-4 py-3">Due Date</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">Loading reminders...</td>
                </tr>
              ) : followups.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">No follow-up reminders found.</td>
                </tr>
              ) : (
                followups.map((fu) => (
                  <tr key={fu.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-slate-900">{fu.title}</span>
                        {fu.is_automated && (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 text-[11px] font-medium">
                            <Bot className="w-3 h-3" /> Auto
                          </span>
                        )}
                      </div>
                      {fu.notes && <p className="text-xs text-slate-500 mt-0.5">{fu.notes}</p>}
                    </td>
                    <td className="px-4 py-3">
                      <Link to={`/leads/${fu.lead_id}`} className="font-medium text-indigo-600 hover:underline">
                        {fu.lead_name}
                      </Link>
                      <p className="text-xs text-slate-500">{fu.customer_name}</p>
                    </td>
                    <td className="px-4 py-3 text-slate-700">{fu.assigned_employee_name || 'Unassigned'}</td>
                    <td className="px-4 py-3 text-slate-600">{formatDateTime(fu.due_date)}</td>
                    <td className="px-4 py-3"><StatusBadge value={fu.status} /></td>
                    <td className="px-4 py-3 text-right">
                      {canEdit && (
                        <div className="inline-flex items-center gap-1.5">
                          {fu.status !== 'Completed' ? (
                            <button
                              type="button"
                              onClick={() => handleStatusToggle(fu, 'Completed')}
                              title="Mark Completed"
                              className="p-1.5 rounded-lg text-emerald-700 hover:bg-emerald-50"
                            >
                              <Check className="w-4 h-4" />
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={() => handleStatusToggle(fu, 'Pending')}
                              title="Reopen"
                              className="p-1.5 rounded-lg text-amber-700 hover:bg-amber-50"
                            >
                              <RotateCcw className="w-4 h-4" />
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => handleDelete(fu.id)}
                            title="Delete"
                            className="p-1.5 rounded-lg text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Create Reminder Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-bold text-slate-900">Create Follow-up Reminder</h2>
              <button type="button" onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreate} className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Lead *</label>
                <select
                  required
                  value={form.lead_id}
                  onChange={(e) => setForm({ ...form, lead_id: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                >
                  <option value="">Select lead...</option>
                  {leads.map((l) => (
                    <option key={l.id} value={l.id}>{l.lead_name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Title *</label>
                <input
                  type="text"
                  required
                  minLength={3}
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="Call buyer to confirm pricing"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Due Date *</label>
                  <input
                    type="datetime-local"
                    required
                    value={form.due_date}
                    onChange={(e) => setForm({ ...form, due_date: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Assign To</label>
                  <select
                    value={form.assigned_employee_id}
                    onChange={(e) => setForm({ ...form, assigned_employee_id: e.target.value })}
                    className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">Unassigned</option>
                    {employees.map((emp) => (
                      <option key={emp.id} value={emp.id}>{emp.full_name}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Notes</label>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
                />
              </div>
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
                  className="px-4 py-2 text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg"
                >
                  Create Reminder
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
