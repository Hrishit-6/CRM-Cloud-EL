import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BrainCircuit, RefreshCw, AlertTriangle, Award } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { StatusBadge, formatCurrency, formatDateTime } from '../components/StatusBadge';

export default function PredictionsPage() {
  const { user } = useAuth();
  const { addToast } = useToast();
  const canEdit = user?.role === 'Admin' || user?.role === 'Sales Employee';

  const [predictions, setPredictions] = useState([]);
  const [report, setReport] = useState(null);
  const [priorityFilter, setPriorityFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState(null);

  const loadPredictions = async () => {
    try {
      setLoading(true);
      const res = await api.getPredictions({ priority: priorityFilter });
      setPredictions(res.predictions);
      setReport(res.model_report);
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPredictions();
  }, [priorityFilter]);

  const handleRegenerate = async (leadId) => {
    setBusyId(leadId);
    try {
      const res = await api.regeneratePrediction(leadId);
      addToast(
        `Updated score for ${res.prediction.lead_name}: ${res.prediction.conversion_probability}%`
      );
      await loadPredictions();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">ML Lead Conversion Predictions</h1>
          <p className="text-sm text-slate-500">
            Supervised machine learning probability scores, priority tiers, and model evaluation metrics.
          </p>
        </div>
        <select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
        >
          <option value="">All Priority Tiers</option>
          <option value="High Priority">High Priority (75–100%)</option>
          <option value="Medium Priority">Medium Priority (40–74%)</option>
          <option value="Low Priority">Low Priority (0–39%)</option>
        </select>
      </div>

      <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 flex items-start gap-3 text-xs text-amber-900">
        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
        <div>
          <strong>Decision-Support Disclaimer:</strong> Conversion probabilities and priority bands (configurable in Settings: 75–100% High, 40–74% Medium, 0–39% Low) are statistical estimates from historical patterns, <strong>not guaranteed business outcomes</strong>.
        </div>
      </div>

      {/* Predictions Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Lead Name</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Expected Value</th>
                <th className="px-4 py-3">Conversion Probability</th>
                <th className="px-4 py-3">Priority</th>
                <th className="px-4 py-3">Predicted Timestamp</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    Loading ML predictions...
                  </td>
                </tr>
              ) : predictions.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                    No predictions match this filter.
                  </td>
                </tr>
              ) : (
                predictions.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3">
                      <Link to={`/leads/${p.lead_id}`} className="font-semibold text-slate-900 hover:text-indigo-600">
                        {p.lead_name}
                      </Link>
                      <p className="text-xs text-slate-500">{p.customer_name}</p>
                    </td>
                    <td className="px-4 py-3"><StatusBadge value={p.lead_status} /></td>
                    <td className="px-4 py-3 font-medium text-slate-800">{formatCurrency(p.expected_deal_value)}</td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2.5">
                        <span className="font-bold text-slate-900 w-14">{p.conversion_probability}%</span>
                        <div className="w-24 h-2 bg-slate-100 rounded-full overflow-hidden hidden sm:block">
                          <div
                            className={`h-full rounded-full ${
                              p.priority === 'High Priority'
                                ? 'bg-emerald-500'
                                : p.priority === 'Medium Priority'
                                ? 'bg-amber-500'
                                : 'bg-slate-400'
                            }`}
                            style={{ width: `${Math.min(100, p.conversion_probability)}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3"><StatusBadge value={p.priority} /></td>
                    <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(p.predicted_at)}</td>
                    <td className="px-4 py-3 text-right">
                      {canEdit && (
                        <button
                          type="button"
                          onClick={() => handleRegenerate(p.lead_id)}
                          disabled={busyId === p.lead_id}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-indigo-50 hover:border-indigo-200 text-xs font-medium text-slate-700"
                        >
                          <RefreshCw className={`w-3.5 h-3.5 ${busyId === p.lead_id ? 'animate-spin' : ''}`} />
                          Regenerate
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Model Comparison & Evaluation Report */}
      {report && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div className="flex items-center gap-2">
              <BrainCircuit className="w-5 h-5 text-indigo-600" />
              <h2 className="text-lg font-bold text-slate-900">Model Comparison &amp; Evaluation Report</h2>
            </div>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold">
              <Award className="w-3.5 h-3.5" />
              Selected Production Model: {report.selected_model} (v{report.model_version})
            </span>
          </div>

          <p className="text-xs text-slate-600">
            Dataset: <strong>{report.dataset?.source}</strong> — {report.dataset?.train_rows} train rows /{' '}
            {report.dataset?.test_rows} test rows (strictly split before imputation, scaling &amp; encoding to prevent data leakage).{' '}
            {report.dataset?.proxy_note}
          </p>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {Object.entries(report.models || {}).map(([name, m]) => (
              <div
                key={name}
                className={`p-4 rounded-xl border ${
                  name === report.selected_model
                    ? 'border-indigo-300 bg-indigo-50/40'
                    : 'border-slate-200 bg-slate-50/40'
                }`}
              >
                <div className="flex items-center justify-between mb-3">
                  <h3 className="font-semibold text-slate-900">{name}</h3>
                  {name === report.selected_model && (
                    <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-indigo-600 text-white">
                      Selected
                    </span>
                  )}
                </div>
                <div className="grid grid-cols-5 gap-2 text-center mb-3">
                  {[
                    ['Accuracy', m.accuracy],
                    ['Precision', m.precision],
                    ['Recall', m.recall],
                    ['F1', m.f1_score],
                    ['ROC-AUC', m.roc_auc],
                  ].map(([label, val]) => (
                    <div key={label} className="bg-white rounded-lg p-2 border border-slate-200">
                      <p className="text-[10px] text-slate-500 uppercase">{label}</p>
                      <p className="text-sm font-bold text-slate-900">{(val * 100).toFixed(1)}%</p>
                    </div>
                  ))}
                </div>
                <div className="text-xs text-slate-600 bg-white rounded-lg p-2.5 border border-slate-200">
                  Confusion Matrix — TN: <strong>{m.confusion_matrix?.tn}</strong>, FP:{' '}
                  <strong>{m.confusion_matrix?.fp}</strong>, FN: <strong>{m.confusion_matrix?.fn}</strong>, TP:{' '}
                  <strong>{m.confusion_matrix?.tp}</strong>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
