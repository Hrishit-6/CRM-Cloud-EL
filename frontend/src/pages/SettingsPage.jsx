import { useEffect, useState } from 'react';
import { Save, ShieldCheck, Sliders, Cloud } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { addToast } = useToast();
  const canEditSystem = user?.role === 'Admin' || user?.role === 'Manager';

  const [profile, setProfile] = useState({
    full_name: user?.full_name || '',
    current_password: '',
    new_password: '',
  });
  const [sysSettings, setSysSettings] = useState({
    ml_high_priority_threshold: 75,
    ml_medium_priority_threshold: 40,
    followup_stale_days: 3,
    auto_predict_on_lead_change: true,
  });
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingSystem, setSavingSystem] = useState(false);

  useEffect(() => {
    api.getSettings().then((res) => setSysSettings(res.settings)).catch(() => {});
  }, []);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      const payload = { full_name: profile.full_name };
      if (profile.new_password) {
        payload.current_password = profile.current_password;
        payload.new_password = profile.new_password;
      }
      const res = await api.updateMe(payload);
      refreshUser(res.user);
      setProfile({ ...profile, current_password: '', new_password: '' });
      addToast('Profile updated successfully.');
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSaveSystem = async (e) => {
    e.preventDefault();
    setSavingSystem(true);
    try {
      const res = await api.updateSettings({
        ml_high_priority_threshold: Number(sysSettings.ml_high_priority_threshold),
        ml_medium_priority_threshold: Number(sysSettings.ml_medium_priority_threshold),
        followup_stale_days: Number(sysSettings.followup_stale_days),
        auto_predict_on_lead_change: Boolean(sysSettings.auto_predict_on_lead_change),
      });
      setSysSettings(res.settings);
      addToast('System ML & automation settings saved.');
    } catch (err) {
      addToast(err.message, 'error');
    } finally {
      setSavingSystem(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Settings &amp; Configuration</h1>
        <p className="text-sm text-slate-500">
          Manage your account profile, ML priority thresholds, and follow-up automation parameters.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Account Settings */}
        <form onSubmit={handleSaveProfile} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-indigo-600" />
            <h2 className="text-base font-semibold text-slate-900">Account Profile &amp; Security</h2>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Full Name</label>
            <input
              type="text"
              required
              minLength={2}
              value={profile.full_name}
              onChange={(e) => setProfile({ ...profile, full_name: e.target.value })}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Email (Read-Only)</label>
            <input
              type="email"
              disabled
              value={user?.email || ''}
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg bg-slate-50 text-slate-500"
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Current Password</label>
              <input
                type="password"
                value={profile.current_password}
                onChange={(e) => setProfile({ ...profile, current_password: e.target.value })}
                placeholder="Required to change"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">New Password</label>
              <input
                type="password"
                minLength={6}
                value={profile.new_password}
                onChange={(e) => setProfile({ ...profile, new_password: e.target.value })}
                placeholder="Min 6 characters"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={savingProfile}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium disabled:opacity-60"
          >
            <Save className="w-4 h-4" />
            {savingProfile ? 'Saving...' : 'Save Profile'}
          </button>
        </form>

        {/* System Thresholds */}
        <form onSubmit={handleSaveSystem} className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
          <div className="flex items-center gap-2">
            <Sliders className="w-5 h-5 text-indigo-600" />
            <h2 className="text-base font-semibold text-slate-900">ML Priority &amp; Automation Thresholds</h2>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">High Priority Min (%)</label>
              <input
                type="number"
                min={50}
                max={99}
                disabled={!canEditSystem}
                value={sysSettings.ml_high_priority_threshold}
                onChange={(e) =>
                  setSysSettings({ ...sysSettings, ml_high_priority_threshold: e.target.value })
                }
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg disabled:bg-slate-50"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Medium Priority Min (%)</label>
              <input
                type="number"
                min={10}
                max={90}
                disabled={!canEditSystem}
                value={sysSettings.ml_medium_priority_threshold}
                onChange={(e) =>
                  setSysSettings({ ...sysSettings, ml_medium_priority_threshold: e.target.value })
                }
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg disabled:bg-slate-50"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">
              Stale Lead Automation Trigger (Days Without Contact)
            </label>
            <input
              type="number"
              min={1}
              max={30}
              disabled={!canEditSystem}
              value={sysSettings.followup_stale_days}
              onChange={(e) =>
                setSysSettings({ ...sysSettings, followup_stale_days: e.target.value })
              }
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg disabled:bg-slate-50"
            />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              disabled={!canEditSystem}
              checked={Boolean(sysSettings.auto_predict_on_lead_change)}
              onChange={(e) =>
                setSysSettings({ ...sysSettings, auto_predict_on_lead_change: e.target.checked })
              }
            />
            Auto-run ML prediction whenever a lead is created or updated
          </label>
          {canEditSystem ? (
            <button
              type="submit"
              disabled={savingSystem}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium disabled:opacity-60"
            >
              <Save className="w-4 h-4" />
              {savingSystem ? 'Saving...' : 'Update System Settings'}
            </button>
          ) : (
            <p className="text-xs text-slate-500">Only Admin or Manager roles can modify system thresholds.</p>
          )}
        </form>
      </div>

      {/* Cloud Architecture Summary */}
      <div className="bg-white rounded-xl border border-slate-200 p-6">
        <div className="flex items-center gap-2 mb-3">
          <Cloud className="w-5 h-5 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-900">Hybrid Deployment Architecture</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs text-slate-600">
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <p className="font-semibold text-slate-900 mb-1">Mode A: Local Development (Active)</p>
            <p>React + Vite → Flask RESTful API → SQLAlchemy (SQLite / local PostgreSQL) → Local Joblib ML Pipeline + APScheduler.</p>
          </div>
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
            <p className="font-semibold text-slate-900 mb-1">Mode B: AWS Serverless Production</p>
            <p>S3 + CloudFront (Frontend) → API Gateway + AWS Lambda (Customers, Leads, ML Container Inference, EventBridge Automation) → Amazon RDS / Supabase PostgreSQL.</p>
          </div>
        </div>
      </div>
    </div>
  );
}
