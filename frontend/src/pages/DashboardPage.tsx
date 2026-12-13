import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  Play, Pause, OctagonAlert, Clock, Cpu, HardDrive, MemoryStick,
  Youtube, CheckCircle2, ShieldAlert, CalendarClock, Sparkles, Users, Eye, UploadCloud
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';
import { studioApi } from '../services/api';
import { DashboardData } from '../types/studio';

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardData | null>(null);
  const [analyticsRows, setAnalyticsRows] = useState<Array<Record<string, unknown>>>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      const [res, ana] = await Promise.all([
        studioApi.getDashboard(),
        studioApi.getDailyAnalytics().catch(() => null),
      ]);
      if (!res || typeof res !== 'object' || !res.counts) {
        throw new Error('Backend Disconnected: Invalid dashboard response.');
      }
      setData(res);
      if (ana?.youtube?.daily && Array.isArray(ana.youtube.daily)) {
        setAnalyticsRows(ana.youtube.daily.slice(-7));
      }
      setError(null);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Backend Disconnected');
    }
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  const handleAction = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    try {
      await fn();
      await load();
    } finally {
      setBusy(false);
    }
  };

  const formatCountdown = (sec: number) => {
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    return `${h}h ${m}m`;
  };

  const latestUpload = data?.latest_upload_progress;

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">
            {data?.welcome ?? 'PIKACHU AI — YouTube Shorts Studio'}
          </h1>
          <p className="text-sm text-cyan-300/90 mt-0.5 flex items-center gap-2">
            <Clock className="w-4 h-4" />
            <span>{data?.ist_datetime ?? 'Loading IST clock...'}</span>
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            disabled={busy}
            onClick={() => handleAction(studioApi.startAutomation)}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-400/40 text-emerald-300 text-xs font-semibold transition cursor-pointer"
          >
            <Play className="w-3.5 h-3.5" /> Start Automation
          </button>
          <button
            disabled={busy}
            onClick={() => handleAction(studioApi.pauseAutomation)}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 border border-amber-400/40 text-amber-300 text-xs font-semibold transition cursor-pointer"
          >
            <Pause className="w-3.5 h-3.5" /> Pause
          </button>
          <button
            disabled={busy}
            onClick={() => handleAction(studioApi.stopAutomation)}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 border border-rose-500/50 text-rose-300 text-xs font-semibold transition cursor-pointer"
          >
            <OctagonAlert className="w-3.5 h-3.5" /> Emergency Stop
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-amber-500/15 border border-amber-400/40 text-amber-200 text-xs flex flex-wrap items-center justify-between gap-3">
          <div>
            <strong className="text-amber-300">Backend Disconnected:</strong> {error}
          </div>
          <Link
            to="/settings"
            className="px-3 py-1.5 rounded-lg bg-yellow-400 text-slate-950 font-bold text-xs shrink-0"
          >
            Configure Backend Connection
          </Link>
        </div>
      )}

      {/* Top KPI Cards (YouTube-only) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="glass-card-glow rounded-2xl p-4">
          <div className="text-xs text-slate-400 flex items-center justify-between">
            <span>Next 7:00 AM IST Slot</span>
            <CalendarClock className="w-4 h-4 text-yellow-400" />
          </div>
          <div className="text-2xl font-bold text-yellow-400 mt-1">
            {data?.next_publishing ? formatCountdown(data.next_publishing.seconds_remaining ?? 0) : '--'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Assistant: {data?.assistant_status ?? (error ? 'Disconnected' : 'Standby')} • Scheduled: {data?.counts?.scheduled_shorts ?? 0}
          </div>
        </motion.div>

        <div className="glass-card rounded-2xl p-4">
          <div className="text-xs text-slate-400 flex items-center justify-between">
            <span>Total Subscribers</span>
            <Users className="w-4 h-4 text-red-400" />
          </div>
          <div className="text-2xl font-bold text-white mt-1">
            {data?.youtube_account?.connected ? (data.counts.total_subscribers ?? 0).toLocaleString() : 'N/A'}
          </div>
          <div className="text-[11px] text-slate-400 mt-1 flex items-center gap-1">
            <Eye className="w-3 h-3 text-cyan-400" />
            Views: {data?.youtube_account?.connected ? (data.counts.total_channel_views ?? 0).toLocaleString() : 'N/A'}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-4">
          <div className="text-xs text-slate-400 flex items-center justify-between">
            <span>Published Shorts</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold text-emerald-300 mt-1">{data?.counts.published_shorts ?? 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">Generated videos: {data?.counts.total_videos ?? 0}</div>
        </div>

        <div className="glass-card rounded-2xl p-4">
          <div className="text-xs text-slate-400 flex items-center justify-between">
            <span>Pending Approvals</span>
            <ShieldAlert className="w-4 h-4 text-amber-400" />
          </div>
          <div className="text-2xl font-bold text-amber-300 mt-1">{data?.counts.pending_approvals ?? 0}</div>
          <div className="text-[11px] text-slate-400 mt-1">Owner approval required before publish</div>
        </div>
      </div>

      {/* YouTube Connection + Hardware + Generation/Upload Progress */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">YouTube Channel Connection</h2>
          <div className="flex items-center justify-between p-3.5 rounded-xl bg-slate-900/70 border border-slate-800">
            <div className="flex items-center gap-2.5">
              <Youtube className="w-6 h-6 text-red-400" />
              <div>
                <div className="text-xs font-semibold text-white">
                  {data?.youtube_account?.connected ? data.youtube_account.account_name : 'Not Connected'}
                </div>
                <div className="text-[11px] text-slate-400">
                  {data?.youtube_account?.connected ? `ID: ${data.youtube_account.account_id}` : 'Connect on YouTube page'}
                </div>
              </div>
            </div>
            <span className={`text-[11px] px-2.5 py-0.5 rounded-full ${data?.youtube_account?.connected ? 'bg-emerald-500/20 text-emerald-300' : 'bg-slate-700 text-slate-300'}`}>
              {data?.youtube_account?.status ?? 'disconnected'}
            </span>
          </div>

          <h3 className="text-xs font-semibold text-slate-300 pt-1 flex items-center gap-1.5">
            <UploadCloud className="w-4 h-4 text-cyan-400" /> Latest YouTube Upload Progress
          </h3>
          {latestUpload ? (
            <div className="p-3 rounded-xl bg-slate-900/70 border border-slate-800 text-xs space-y-1.5">
              <div className="flex justify-between text-cyan-300">
                <span className="truncate">{String(latestUpload.status_message || 'Uploaded')}</span>
                <span>{Number(latestUpload.progress_pct || 0)}%</span>
              </div>
              <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-gradient-to-r from-yellow-400 to-cyan-400" style={{ width: `${Number(latestUpload.progress_pct || 0)}%` }} />
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-500">No YouTube uploads yet.</div>
          )}
        </div>

        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Local Hardware Monitoring</h2>
            <span className="text-[11px] px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 uppercase">
              {data?.hardware.profile ?? 'auto'} mode
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
              <div className="text-slate-400 flex items-center gap-1"><Cpu className="w-3.5 h-3.5 text-yellow-400" /> CPU</div>
              <div className="text-base font-bold mt-1">{data?.hardware.cpu_usage_pct ?? 0}%</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
              <div className="text-slate-400 flex items-center gap-1"><MemoryStick className="w-3.5 h-3.5 text-cyan-400" /> RAM</div>
              <div className="text-base font-bold mt-1">{data?.hardware.ram_usage_pct ?? 0}% / {data?.hardware.ram_total_gb ?? 0} GB</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
              <div className="text-slate-400 flex items-center gap-1"><Sparkles className="w-3.5 h-3.5 text-purple-400" /> GPU</div>
              <div className="text-xs font-semibold mt-1 truncate">{data?.hardware.gpu_available ? data.hardware.gpu_name : 'CPU Procedural'}</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-900/70 border border-slate-800">
              <div className="text-slate-400 flex items-center gap-1"><HardDrive className="w-3.5 h-3.5 text-emerald-400" /> Free Disk</div>
              <div className="text-base font-bold mt-1">{data?.hardware.disk_free_gb ?? 0} GB</div>
            </div>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">Latest Video Generation</h2>
          {data?.latest_video_progress ? (
            <div className="space-y-2">
              <div className="text-sm font-semibold text-yellow-300 truncate">{data.latest_video_progress.title_telugu || data.latest_video_progress.video_id}</div>
              <div className="text-xs text-slate-400">{data.latest_video_progress.current_step}</div>
              <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-yellow-400 to-cyan-400 transition-all"
                  style={{ width: `${data.latest_video_progress.progress_pct}%` }}
                />
              </div>
              <div className="flex justify-between text-[11px] text-slate-400">
                <span>Status: {data.latest_video_progress.status}</span>
                <span>{data.latest_video_progress.progress_pct}%</span>
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-400 py-6 text-center">No videos generated yet. Open AI Content Studio to create your first 45s Telugu Short!</div>
          )}
        </div>
      </div>

      {/* Weekly Channel Growth Chart + Recent Activities */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">Weekly Channel Growth (YouTube Analytics)</h2>
          {analyticsRows.length > 0 ? (
            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={analyticsRows}>
                  <XAxis dataKey="day" stroke="#64748b" fontSize={10} />
                  <YAxis stroke="#64748b" fontSize={10} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                  <Area type="monotone" dataKey="views" stroke="#FACC15" fill="#FACC15" fillOpacity={0.2} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-52 flex items-center justify-center text-xs text-slate-500 text-center px-4">
              No daily YouTube Analytics rows yet. Real views &amp; subscriber growth appear automatically once YouTube Analytics reports data for your channel.
            </div>
          )}
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h2 className="text-sm font-semibold text-white mb-3">Recent Publishing &amp; Automation Activities</h2>
          <div className="space-y-2 max-h-52 overflow-y-auto">
            {(data?.recent_activities ?? []).length === 0 ? (
              <div className="text-xs text-slate-500">No activity recorded in this session yet.</div>
            ) : (
              data?.recent_activities.map((act, i) => (
                <div key={i} className="flex items-center justify-between text-xs py-1.5 border-b border-slate-800/60 gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-cyan-400 font-mono shrink-0">{act.action}</span>
                    <span className="text-slate-300 truncate">{act.detail}</span>
                  </div>
                  <span className="text-slate-500 text-[11px] shrink-0">{act.timestamp_ist}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
