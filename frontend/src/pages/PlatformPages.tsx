import React, { useEffect, useState } from 'react';
import { Youtube, BarChart3, DollarSign, Bot, ScrollText, Settings } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from 'recharts';
import { studioApi } from '../services/api';
import { PrivateYouTubeUploadPanel } from '../components/PrivateYouTubeUploadPanel';

export const YouTubePage: React.FC = () => {
  const [status, setStatus] = useState<Record<string, unknown>>({});
  const [authInfo, setAuthInfo] = useState<Record<string, unknown> | null>(null);
  const [polling, setPolling] = useState(false);

  const loadStatus = () => studioApi.getYoutubeStatus().then(setStatus).catch(() => {});
  useEffect(() => { loadStatus(); }, []);

  useEffect(() => {
    if (!polling) return;
    const t = setInterval(async () => {
      const s = await studioApi.getYoutubeStatus().catch(() => null);
      if (s && s.connected) {
        setStatus(s);
        setPolling(false);
        setAuthInfo(null);
      }
    }, 2000);
    return () => clearInterval(t);
  }, [polling]);

  const connect = async () => {
    const res = await studioApi.getYoutubeAuth();
    setAuthInfo(res);
    if (res?.configured === 'true' && res?.auth_url) {
      window.open(String(res.auth_url), '_blank', 'noopener,noreferrer');
      setPolling(true);
    }
  };

  const disconnect = async () => {
    await studioApi.disconnectYoutube();
    loadStatus();
  };

  return (
    <div className="max-w-4xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Youtube className="w-6 h-6 text-red-400" /> YouTube Shorts Integration</h1>
      <div className="glass-card rounded-2xl p-6 space-y-4 text-sm">
        <div className="flex items-center justify-between">
          <div>
            Status: <span className={`font-semibold ${status.connected ? 'text-emerald-400' : 'text-cyan-300'}`}>{String(status.status || 'disconnected')}</span>
            {Boolean(status.connected) && <span className="ml-2 text-slate-300">({String(status.account_name || '')} • {String(status.account_id || '')})</span>}
          </div>
          {status.connected ? (
            <button onClick={disconnect} className="px-3.5 py-2 rounded-lg bg-rose-500/20 border border-rose-400/40 text-rose-200 text-xs font-semibold cursor-pointer">Disconnect</button>
          ) : (
            <button onClick={connect} className="px-4 py-2 rounded-lg bg-red-500/20 hover:bg-red-500/30 border border-red-400/40 text-red-200 text-xs font-semibold cursor-pointer">
              Connect YouTube Channel (OAuth 2.0)
            </button>
          )}
        </div>
        {polling && <div className="text-xs text-yellow-300">Waiting for Google OAuth consent in your browser...</div>}
        {authInfo && authInfo.configured === 'false' && (
          <div className="p-3 rounded-lg bg-amber-500/15 border border-amber-400/30 text-xs text-amber-200">{String(authInfo.missing)}</div>
        )}
        {Boolean(authInfo && authInfo.auth_url) && (
          <a href={String(authInfo?.auth_url)} target="_blank" rel="noreferrer" className="inline-block text-xs text-cyan-300 underline">
            Click here if the Google Sign-In window did not open automatically
          </a>
        )}
      </div>
      <PrivateYouTubeUploadPanel />
    </div>
  );
};

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<Record<string, unknown> | null>(null);
  useEffect(() => { studioApi.getDailyAnalytics().then((r) => setData(r.youtube)).catch(() => {}); }, []);
  const overview = (data?.overview as Record<string, number> | undefined) || {};
  const daily = (data?.daily as Array<Record<string, unknown>> | undefined) || [];

  return (
    <div className="max-w-5xl mx-auto space-y-5">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><BarChart3 className="w-6 h-6 text-yellow-400" /> YouTube Shorts Analytics</h1>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="glass-card rounded-2xl p-4">
          <div className="text-xs text-slate-400">Total Subscribers</div>
          <div className="text-2xl font-bold text-white mt-1">{data?.connected ? (overview.subscriber_count ?? 0).toLocaleString() : 'N/A'}</div>
        </div>
        <div className="glass-card rounded-2xl p-4">
          <div className="text-xs text-slate-400">Total Channel Views</div>
          <div className="text-2xl font-bold text-yellow-300 mt-1">{data?.connected ? (overview.view_count ?? 0).toLocaleString() : 'N/A'}</div>
        </div>
        <div className="glass-card rounded-2xl p-4">
          <div className="text-xs text-slate-400">Total Channel Videos</div>
          <div className="text-2xl font-bold text-cyan-300 mt-1">{data?.connected ? (overview.video_count ?? 0).toLocaleString() : 'N/A'}</div>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-5 space-y-3">
        <div className="flex justify-between items-center">
          <h2 className="text-sm font-semibold text-white">Daily Views &amp; Engagement (YouTube Analytics API)</h2>
          <span className="text-xs text-slate-400">{String(data?.metrics_status || 'Loading...')}</span>
        </div>
        {daily.length > 0 ? (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={daily}>
                <XAxis dataKey="day" stroke="#64748b" fontSize={10} />
                <YAxis stroke="#64748b" fontSize={10} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Bar dataKey="views" fill="#22D3EE" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="text-xs text-slate-400 py-8 text-center">
            No daily analytics rows returned yet for this period. Real metrics appear automatically once YouTube Analytics reports data.
          </div>
        )}
      </div>
    </div>
  );
};

export const MonetizationPage: React.FC = () => (
  <div className="max-w-4xl mx-auto space-y-4">
    <h1 className="text-2xl font-bold text-white flex items-center gap-2"><DollarSign className="w-6 h-6 text-emerald-400" /> YouTube Monetization Tracker</h1>
    <div className="glass-card rounded-2xl p-6 text-sm text-slate-300 space-y-2">
      <p>YouTube estimated revenue is displayed only when your connected channel is eligible and authorized via YouTube Analytics API.</p>
      <p className="text-xs text-slate-400">Status: N/A — Syncs real revenue records when your YouTube Partner Program &amp; Analytics API scopes are active.</p>
    </div>
  </div>
);

export const AutomationTasksPage: React.FC = () => {
  const [status, setStatus] = useState<{ jobs?: Array<{ id: string; name: string; cron?: string; next_run_ist?: string | null }> }>({});
  useEffect(() => { studioApi.getAutomationStatus().then(setStatus).catch(() => {}); }, []);
  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Bot className="w-6 h-6 text-cyan-400" /> Automation Tasks (Asia/Kolkata)</h1>
      <div className="space-y-2">
        {(status.jobs || []).map((j) => (
          <div key={j.id} className="glass-card rounded-xl p-4 flex justify-between items-center text-xs">
            <div>
              <div className="font-semibold text-white">{j.name}</div>
              <div className="text-slate-400 font-mono">{j.id}</div>
            </div>
            <div className="text-cyan-300">{j.next_run_ist || j.cron || 'Standby'}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const ActivityLogsPage: React.FC = () => {
  const [logs, setLogs] = useState<{ activities?: Array<{ timestamp_ist: string; action: string; detail: string }> }>({});
  useEffect(() => { studioApi.getLogs().then(setLogs).catch(() => {}); }, []);
  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><ScrollText className="w-6 h-6 text-yellow-400" /> Activity Logs</h1>
      <div className="glass-card rounded-2xl p-5 space-y-2 text-xs">
        {(logs.activities || []).length === 0 ? <div className="text-slate-400">No logs yet.</div> : logs.activities?.map((a, i) => (
          <div key={i} className="flex justify-between border-b border-slate-800 pb-1.5">
            <span><strong className="text-cyan-300">{a.action}</strong> — {a.detail}</span>
            <span className="text-slate-500">{a.timestamp_ist}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export const SettingsPage: React.FC = () => {
  const [hw, setHw] = useState<Record<string, unknown> | null>(null);
  useEffect(() => { studioApi.getHardware().then(setHw).catch(() => {}); }, []);
  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Settings className="w-6 h-6 text-cyan-400" /> Settings & Hardware Diagnostics</h1>
      <div className="glass-card rounded-2xl p-5">
        <pre className="text-xs text-slate-300 overflow-x-auto">{JSON.stringify(hw, null, 2)}</pre>
      </div>
    </div>
  );
};
