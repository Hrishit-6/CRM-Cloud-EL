import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, BrainCircuit, RefreshCw, MessageSquarePlus, AlertTriangle } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { StatusBadge, formatCurrency, formatDateTime } from '../components/StatusBadge';

const LEAD_STAGES = ['New', 'Contacted', 'Interested', 'Negotiation', 'Converted', 'Lost'];

export default function LeadDetailsPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const { addToast } = useToast();
  const canEdit = user?.role === 'Admin' || user?.role === 'Sales Employee';

  const [lead, setLead] = useState(null);
  const [employees, setEmployees] = useState([]);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [interaction, setInteraction] = useState({
    interaction_type: 'Call',
    outcome: 'Positive',
    summary: '',
  });

  const loadLead = async () => {
    try {
      setLoading(true);
      const [leadRes, usersRes] = await Promise.all([api.getLead(id), api.getUsers()]);
      setLead(leadRes.lead);
      setEmployees(usersRes.users);
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLead();
  }, [id]);

  const handleUpdateField = async (patch) => {
    try {
      const res = await api.updateLead(id, patch);
      setLead(res.lead);
      addToast('Lead updated.');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  const handleRegenerate = async () => {
    setRegenerating(true);
    try {
      const res = await api.regeneratePrediction(id);
      addToast(
        `New prediction: ${res.prediction.conversion_probability}% (${res.prediction.priority})`
      );
      await loadLead();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setRegenerating(false);
    }
  };

  const handleLogInteraction = async (e) => {
    e.preventDefault();
    try {
      const res = await api.addLeadInteraction(id, interaction);
      setLead(res.lead);
      setInteraction({ interaction_type: 'Call', outcome: 'Positive', summary: '' });
      addToast('Interaction logged and ML prediction refreshed.');
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  if (loading) return <div className="p-8 text-center text-sm text-slate-500">Loading lead details...</div>;
  if (!lead) return <div className="p-8 text-center text-sm text-rose-600">Lead not found.</div>;

  const pred = lead.latest_prediction;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Link to="/leads" className="p-2 rounded-lg border border-slate-200 bg-white hover:bg-slate-50">
            <ArrowLeft className="w-4 h-4 text-slate-700" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{lead.lead_name}</h1>
            <p className="text-sm text-slate-500">
              Customer:{' '}
              <Link to={`/customers/${lead.customer_id}`} className="text-indigo-600 hover:underline font-medium">
                {lead.customer_name}
              </Link>{' '}
              • Expected Value: {formatCurrency(lead.expected_deal_value)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge value={lead.status} />
          {pred && <StatusBadge value={pred.priority} />}
        </div>
      </div>

      {/* Pipeline Stage Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-4">
        <p className="text-xs font-semibold text-slate-500 uppercase mb-3">Lead Stage Progression</p>
        <div className="grid grid-cols-2 sm:grid-cols-6 gap-2">
          {LEAD_STAGES.map((stage) => {
            const active = lead.status === stage;
            return (
              <button
                key={stage}
                type="button"
                disabled={!canEdit}
                onClick={() => handleUpdateField({ status: stage })}
                className={`py-2 px-3 rounded-lg text-xs font-semibold border transition-colors ${
                  active
                    ? 'bg-indigo-600 text-white border-indigo-600'
                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-indigo-50'
                } disabled:cursor-default`}
              >
                {stage}
              </button>
            );
          })}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* ML Prediction Card */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <BrainCircuit className="w-5 h-5 text-indigo-600" />
              <h2 className="text-base font-semibold text-slate-900">ML Conversion Prediction</h2>
            </div>
            {canEdit && (
              <button
                type="button"
                onClick={handleRegenerate}
                disabled={regenerating}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-700 text-xs font-semibold"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${regenerating ? 'animate-spin' : ''}`} />
                Regenerate
              </button>
            )}
          </div>

          {pred ? (
            <>
              <div>
                <div className="flex items-end justify-between mb-1.5">
                  <span className="text-3xl font-bold text-slate-900">{pred.conversion_probability}%</span>
                  <StatusBadge value={pred.priority} />
                </div>
                <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      pred.priority === 'High Priority'
                        ? 'bg-emerald-500'
                        : pred.priority === 'Medium Priority'
                        ? 'bg-amber-500'
                        : 'bg-slate-400'
                    }`}
                    style={{ width: `${Math.min(100, pred.conversion_probability)}%` }}
                  />
                </div>
                <p className="text-xs text-slate-500 mt-2">
                  Model: <strong>{pred.model_name}</strong> (v{pred.model_version})
                </p>
                <p className="text-xs text-slate-500">Predicted: {formatDateTime(pred.predicted_at)}</p>
              </div>

              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 flex items-start gap-2 text-xs text-amber-800">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{pred.disclaimer}</span>
              </div>
            </>
          ) : (
            <p className="text-sm text-slate-500">No prediction stored yet.</p>
          )}

          {/* Lead attributes & assignment */}
          <div className="pt-3 border-t border-slate-100 space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-500">Lead Source</span>
              <span className="font-medium text-slate-900">{lead.lead_source}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Engagement Score</span>
              <span className="font-medium text-slate-900">{lead.engagement_score} / 100</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Previous Interactions</span>
              <span className="font-medium text-slate-900">{lead.previous_interactions}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Campaign Response</span>
              <span className="font-medium text-slate-900">{lead.previous_campaign_response}</span>
            </div>
            <div className="pt-2">
              <label className="block text-xs font-medium text-slate-500 mb-1">Assigned Sales Employee</label>
              <select
                disabled={!canEdit}
                value={lead.assigned_employee_id || ''}
                onChange={(e) =>
                  handleUpdateField({
                    assigned_employee_id: e.target.value ? Number(e.target.value) : null,
                  })
                }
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
        </div>

        {/* History & Interactions */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-4">
            <h2 className="text-base font-semibold text-slate-900">Lead History &amp; Interactions</h2>
            {canEdit && (
              <form onSubmit={handleLogInteraction} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <select
                    value={interaction.interaction_type}
                    onChange={(e) => setInteraction({ ...interaction, interaction_type: e.target.value })}
                    className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="Call">Call</option>
                    <option value="Email">Email</option>
                    <option value="Meeting">Meeting</option>
                    <option value="Demo">Demo</option>
                    <option value="Note">Note</option>
                  </select>
                  <select
                    value={interaction.outcome}
                    onChange={(e) => setInteraction({ ...interaction, outcome: e.target.value })}
                    className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="Positive">Positive</option>
                    <option value="Follow-up Needed">Follow-up Needed</option>
                    <option value="Completed">Completed</option>
                    <option value="No Answer">No Answer</option>
                  </select>
                </div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    required
                    minLength={3}
                    value={interaction.summary}
                    onChange={(e) => setInteraction({ ...interaction, summary: e.target.value })}
                    placeholder="Record call, email, or demo outcome (auto-updates last contacted & ML score)..."
                    className="flex-1 px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium"
                  >
                    <MessageSquarePlus className="w-4 h-4" />
                    Log
                  </button>
                </div>
              </form>
            )}

            <div className="divide-y divide-slate-100">
              {lead.interactions?.length === 0 ? (
                <p className="text-sm text-slate-500">No history events yet.</p>
              ) : (
                lead.interactions.map((item) => (
                  <div key={item.id} className="py-3">
                    <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                      <span className="font-semibold text-slate-800">
                        {item.interaction_type} • {item.outcome}
                      </span>
                      <span>{formatDateTime(item.interaction_date)}</span>
                    </div>
                    <p className="text-sm text-slate-700">{item.summary}</p>
                    <p className="text-xs text-slate-400 mt-0.5">By {item.employee_name}</p>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-base font-semibold text-slate-900 mb-3">
              Prediction History ({lead.predictions?.length || 0})
            </h2>
            <div className="divide-y divide-slate-100">
              {lead.predictions?.map((p) => (
                <div key={p.id} className="py-2.5 flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">{p.conversion_probability}%</span>
                    <StatusBadge value={p.priority} />
                    <span className="text-xs text-slate-500">({p.model_name})</span>
                  </div>
                  <span className="text-xs text-slate-500">{formatDateTime(p.predicted_at)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
