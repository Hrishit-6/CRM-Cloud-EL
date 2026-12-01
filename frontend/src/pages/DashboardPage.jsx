import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  Target,
  CheckCircle2,
  XCircle,
  TrendingUp,
  DollarSign,
  BellRing,
  Flame,
  Play,
  Check,
  ArrowRight,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { StatusBadge, formatCurrency, formatDateTime } from '../components/StatusBadge';

export default function DashboardPage() {
  const { addToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [runningAuto, setRunningAuto] = useState(false);

  const loadDashboard = async () => {
    try {
      setLoading(true);
      const res = await api.getDashboardAnalytics();
      setData(res);
      setError('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleRunAutomation = async () => {
    setRunningAuto(true);
    try {
      const res = await api.runFollowupAutomation();
      const s = res.summary;
      addToast(
        `Automation checked ${s.checked_active_leads} active leads: ${s.created_count} new reminders, ${s.marked_overdue} overdue.`
      );
      await loadDashboard();
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setRunningAuto(false);
    }
  };

  const handleCompleteFollowup = async (id) => {
    try {
      await api.updateFollowup(id, { status: 'Completed' });
      addToast('Follow-up marked as completed.');
      await loadDashboard();
    } catch (err) {
      addToast(err.message, 'error');
    }
  };

  if (loading) {
    return <div className="p-8 text-center text-sm text-slate-500">Loading CRM dashboard...</div>;
  }

  if (error) {
    return (
      <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-sm">
        {error}
      </div>
    );
  }

  const kpis = data.kpis;
  const kpiCards = [
    { label: 'Total Customers', value: kpis.total_customers, icon: Users, color: 'text-indigo-600 bg-indigo-50' },
    { label: 'Total Leads', value: kpis.total_leads, icon: Target, color: 'text-sky-600 bg-sky-50' },
    { label: 'Converted Leads', value: kpis.converted_leads, icon: CheckCircle2, color: 'text-emerald-600 bg-emerald-50' },
    { label: 'Lost Leads', value: kpis.lost_leads, icon: XCircle, color: 'text-rose-600 bg-rose-50' },
    { label: 'Conversion Rate', value: `${kpis.lead_conversion_rate}%`, icon: TrendingUp, color: 'text-violet-600 bg-violet-50' },
    { label: 'Total Sales Revenue', value: formatCurrency(kpis.total_sales_revenue), icon: DollarSign, color: 'text-emerald-700 bg-emerald-50' },
    { label: 'Pending Follow-ups', value: kpis.pending_followups, icon: BellRing, color: 'text-amber-600 bg-amber-50' },
    { label: 'High-Priority Leads', value: kpis.high_priority_leads, icon: Flame, color: 'text-orange-600 bg-orange-50' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Executive CRM Dashboard</h1>
          <p className="text-sm text-slate-500">
            Real-time pipeline KPIs, ML lead scoring, and automated follow-up reminders.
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
            {runningAuto ? 'Running Check...' : 'Run 3-Day Automation'}
          </button>
          <Link
            to="/leads"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium"
          >
            Manage Leads
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <div
              key={card.label}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs flex items-center justify-between"
            >
              <div>
                <p className="text-xs font-medium text-slate-500 uppercase tracking-wide">
                  {card.label}
                </p>
                <p className="text-2xl font-bold text-slate-900 mt-1">{card.value}</p>
              </div>
              <div className={`w-11 h-11 rounded-xl flex items-center justify-center ${card.color}`}>
                <Icon className="w-5 h-5" />
              </div>
            </div>
          );
        })}
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900 mb-1">Monthly Sales Revenue</h2>
          <p className="text-xs text-slate-500 mb-4">Closed-won deal value aggregated from database</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.charts.monthly_sales_revenue}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip formatter={(val) => formatCurrency(val)} />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  stroke="#4f46e5"
                  fill="#c7d2fe"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900 mb-1">Lead Status Distribution</h2>
          <p className="text-xs text-slate-500 mb-4">Pipeline stages from New through Converted / Lost</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.lead_status_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom widgets */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Top ML-Predicted Active Leads</h2>
              <p className="text-xs text-slate-500">Decision-support probability estimates</p>
            </div>
            <Link to="/predictions" className="text-xs font-semibold text-indigo-600 hover:underline">
              View all
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {data.top_predicted_leads.length === 0 ? (
              <p className="text-sm text-slate-500 py-4">No active predicted leads yet.</p>
            ) : (
              data.top_predicted_leads.map((lead) => (
                <div key={lead.id} className="py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <Link
                      to={`/leads/${lead.id}`}
                      className="text-sm font-semibold text-slate-900 hover:text-indigo-600 truncate block"
                    >
                      {lead.lead_name}
                    </Link>
                    <p className="text-xs text-slate-500">
                      {lead.customer_name} • {formatCurrency(lead.expected_deal_value)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-sm font-bold text-slate-900">
                      {lead.latest_prediction?.conversion_probability}%
                    </span>
                    <StatusBadge value={lead.latest_prediction?.priority} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Upcoming &amp; Overdue Follow-ups</h2>
              <p className="text-xs text-slate-500">Manual and automated 3-day reminders</p>
            </div>
            <Link to="/followups" className="text-xs font-semibold text-indigo-600 hover:underline">
              Manage all
            </Link>
          </div>
          <div className="divide-y divide-slate-100">
            {data.upcoming_followups.length === 0 ? (
              <p className="text-sm text-slate-500 py-4">All follow-up reminders are completed!</p>
            ) : (
              data.upcoming_followups.map((fu) => (
                <div key={fu.id} className="py-3 flex items-center justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-slate-900 truncate">{fu.title}</p>
                    <p className="text-xs text-slate-500">
                      Due: {formatDateTime(fu.due_date)} • {fu.assigned_employee_name || 'Unassigned'}
                      {fu.is_automated && (
                        <span className="ml-1.5 text-[11px] font-medium text-indigo-600">
                          [Auto]
                        </span>
                      )}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <StatusBadge value={fu.status} />
                    <button
                      type="button"
                      onClick={() => handleCompleteFollowup(fu.id)}
                      title="Mark completed"
                      className="p-1.5 rounded-lg border border-slate-200 hover:bg-emerald-50 hover:border-emerald-200 text-emerald-700"
                    >
                      <Check className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
