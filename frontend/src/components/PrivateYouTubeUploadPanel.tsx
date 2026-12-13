import React, { useEffect, useState } from 'react';
import {
  UploadCloud, ExternalLink, CheckCircle2, AlertTriangle, Play,
  ShieldCheck, Globe, CalendarClock, Lock
} from 'lucide-react';
import { API_BASE, studioApi } from '../services/api';
import { VideoItem } from '../types/studio';

type PublishMode = 'public_now' | 'scheduled' | 'private_test';

function defaultNext7AmIstLocal(): string {
  const now = new Date();
  const tomorrow = new Date(now.getTime() + 24 * 60 * 60 * 1000);
  const yyyy = tomorrow.getFullYear();
  const mm = String(tomorrow.getMonth() + 1).padStart(2, '0');
  const dd = String(tomorrow.getDate()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd}T07:00`;
}

export const PrivateYouTubeUploadPanel: React.FC<{ initialVideoId?: string }> = ({ initialVideoId }) => {
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [ytStatus, setYtStatus] = useState<Record<string, unknown>>({});
  const [selectedId, setSelectedId] = useState<string>(initialVideoId || '');
  const [mode, setMode] = useState<PublishMode>('public_now');
  const [scheduleDt, setScheduleDt] = useState<string>(defaultNext7AmIstLocal());
  const [showPreview, setShowPreview] = useState(false);
  const [confirmAction, setConfirmAction] = useState<'publish' | 'visibility' | null>(null);
  const [uploadState, setUploadState] = useState<Record<string, unknown> | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadData = async () => {
    const [vList, yt] = await Promise.all([
      studioApi.getVideos().catch(() => []),
      studioApi.getYoutubeStatus().catch(() => ({})),
    ]);
    const eligible = (vList as VideoItem[]).filter((v) =>
      ['APPROVED', 'SCHEDULED', 'PUBLISHED'].includes(v.status)
    );
    setVideos(eligible);
    setYtStatus(yt);
    if (!selectedId && eligible.length > 0) {
      setSelectedId(eligible[0].video_id);
    }
  };

  useEffect(() => { loadData(); }, []);
  useEffect(() => { if (initialVideoId) setSelectedId(initialVideoId); }, [initialVideoId]);

  useEffect(() => {
    if (!selectedId) return;
    studioApi.getYoutubeUploadStatus(selectedId).then(setUploadState).catch(() => {});
  }, [selectedId]);

  useEffect(() => {
    if (!uploadState?.uploading || !selectedId) return;
    const t = setInterval(async () => {
      const st = await studioApi.getYoutubeUploadStatus(selectedId).catch(() => null);
      if (st) {
        setUploadState(st);
        if (!st.uploading) loadData();
      }
    }, 1000);
    return () => clearInterval(t);
  }, [uploadState?.uploading, selectedId]);

  const selectedVideo = videos.find((v) => v.video_id === selectedId);
  const existingYtId =
    (uploadState?.youtube_video_id as string | undefined) ||
    selectedVideo?.youtube_video_id ||
    selectedVideo?.youtube_private_test_id;

  const currentPrivacy =
    (uploadState?.privacy_status as string | undefined) || selectedVideo?.youtube_privacy_status;

  const ytMeta = (selectedVideo?.metadata?.youtube as Record<string, unknown> | undefined) || {};
  const displayTitle = String(ytMeta.title || selectedVideo?.title_telugu || selectedVideo?.title_english || '');
  const displayDesc = String(ytMeta.description || selectedVideo?.title_english || '');

  const executePublish = async () => {
    setConfirmAction(null);
    setErrorMsg(null);
    try {
      const res = await studioApi.publishYoutube({
        video_id: selectedId,
        mode,
        scheduled_publish_ist: mode === 'scheduled' ? `${scheduleDt}:00+05:30` : undefined,
        confirm_publish: true,
      });
      setUploadState(res);
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'Publish failed';
      setErrorMsg(msg);
    }
  };

  const executeChangeVisibility = async () => {
    setConfirmAction(null);
    setErrorMsg(null);
    try {
      const targetMode = mode === 'scheduled' ? 'scheduled' : 'public_now';
      const res = await studioApi.changeYoutubeVisibility({
        video_id: selectedId,
        mode: targetMode,
        scheduled_publish_ist: targetMode === 'scheduled' ? `${scheduleDt}:00+05:30` : undefined,
        confirm_change: true,
      });
      setUploadState(res);
      loadData();
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || 'Visibility update failed';
      setErrorMsg(msg);
    }
  };

  const restrictions = ytStatus.restrictions as { note?: string } | undefined;

  return (
    <div className="glass-card-glow rounded-2xl p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-bold text-yellow-300 flex items-center gap-2">
            <UploadCloud className="w-5 h-5 text-cyan-400" />
            YouTube Shorts Publishing (Public • Scheduled • Private Test)
          </h2>
          <p className="text-xs text-slate-400">
            Official YouTube Data API v3 • selfDeclaredMadeForKids=true • Default 7:00 AM Asia/Kolkata
          </p>
        </div>
        {Boolean(ytStatus.connected) && (
          <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
            Destination: {String(ytStatus.account_name || 'Connected')}
          </span>
        )}
      </div>

      {restrictions?.note && (
        <div className="p-3 rounded-xl bg-slate-900/70 border border-slate-700 text-[11px] text-slate-300 flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
          <span>{restrictions.note}</span>
        </div>
      )}

      {videos.length === 0 ? (
        <div className="text-xs text-slate-400 py-3">
          No APPROVED videos available yet. Approve a validated video in Approval Center first.
        </div>
      ) : (
        <div className="space-y-4">
          {/* Mode Selector */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <button
              onClick={() => setMode('public_now')}
              className={`flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl text-xs font-semibold border cursor-pointer transition ${
                mode === 'public_now'
                  ? 'bg-emerald-500/20 border-emerald-400 text-emerald-200'
                  : 'bg-slate-900/70 border-slate-700 text-slate-400 hover:text-white'
              }`}
            >
              <Globe className="w-4 h-4" /> Publish Now (Public)
            </button>
            <button
              onClick={() => setMode('scheduled')}
              className={`flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl text-xs font-semibold border cursor-pointer transition ${
                mode === 'scheduled'
                  ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                  : 'bg-slate-900/70 border-slate-700 text-slate-400 hover:text-white'
              }`}
            >
              <CalendarClock className="w-4 h-4" /> Schedule Publishing
            </button>
            <button
              onClick={() => setMode('private_test')}
              className={`flex items-center justify-center gap-1.5 px-3 py-2.5 rounded-xl text-xs font-semibold border cursor-pointer transition ${
                mode === 'private_test'
                  ? 'bg-amber-500/20 border-amber-400 text-amber-200'
                  : 'bg-slate-900/70 border-slate-700 text-slate-400 hover:text-white'
              }`}
            >
              <Lock className="w-4 h-4" /> Private Test Upload
            </button>
          </div>

          {mode === 'scheduled' && (
            <div className="flex flex-wrap items-center gap-3 p-3 rounded-xl bg-slate-900/70 border border-slate-800 text-xs">
              <label className="text-slate-300 font-medium">Publish Date &amp; Time (Asia/Kolkata):</label>
              <input
                type="datetime-local"
                value={scheduleDt}
                onChange={(e) => setScheduleDt(e.target.value)}
                className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-white"
              />
              <span className="text-[11px] text-cyan-300">Default daily slot: 07:00 AM IST</span>
            </div>
          )}

          {/* Video Selector + Actions */}
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={selectedId}
              onChange={(e) => { setSelectedId(e.target.value); setErrorMsg(null); }}
              className="flex-1 min-w-[240px] rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-xs text-white"
            >
              {videos.map((v) => (
                <option key={v.video_id} value={v.video_id}>
                  {v.title_telugu || v.video_id} ({v.status} • {v.narration_provider || 'tts'})
                </option>
              ))}
            </select>

            <button
              onClick={() => setShowPreview((p) => !p)}
              className="flex items-center gap-1.5 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs cursor-pointer"
            >
              <Play className="w-3.5 h-3.5 text-cyan-400" /> {showPreview ? 'Hide Preview' : 'Preview Video'}
            </button>

            {!existingYtId ? (
              <button
                disabled={!ytStatus.connected || Boolean(uploadState?.uploading)}
                onClick={() => setConfirmAction('publish')}
                className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-yellow-400 hover:bg-yellow-300 disabled:opacity-40 text-slate-950 font-bold text-xs cursor-pointer"
              >
                <UploadCloud className="w-4 h-4" />
                {mode === 'public_now'
                  ? 'Publish Now (Public)'
                  : mode === 'scheduled'
                  ? 'Schedule on YouTube'
                  : 'Upload Private Test Short'}
              </button>
            ) : currentPrivacy !== 'public' && mode !== 'private_test' ? (
              <button
                disabled={!ytStatus.connected}
                onClick={() => setConfirmAction('visibility')}
                className="flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-400 hover:bg-emerald-300 text-slate-950 font-bold text-xs cursor-pointer"
              >
                <Globe className="w-4 h-4" />
                {mode === 'scheduled' ? 'Schedule Existing Upload' : 'Change Visibility to Public'}
              </button>
            ) : null}
          </div>

          {/* Selected Video Metadata Preview */}
          {selectedVideo && (
            <div className="p-3.5 rounded-xl bg-slate-900/70 border border-slate-800 space-y-1.5 text-xs">
              <div className="font-semibold text-white">{displayTitle}</div>
              <div className="text-slate-400 line-clamp-2">{displayDesc}</div>
              <div className="flex flex-wrap gap-3 text-[11px] text-slate-300 pt-1">
                <span className="flex items-center gap-1 text-emerald-300"><ShieldCheck className="w-3.5 h-3.5" /> Safety: {selectedVideo.safety_status}</span>
                <span>Spec: {selectedVideo.width}×{selectedVideo.height} • {selectedVideo.duration_seconds}s</span>
                <span>Voice: {selectedVideo.narration_provider}</span>
              </div>
            </div>
          )}

          {showPreview && selectedId && (
            <div className="flex justify-center p-3 rounded-xl bg-slate-950/80 border border-slate-800">
              <video key={selectedId} controls className="max-h-[360px] rounded-lg" src={`${API_BASE}/videos/${selectedId}/preview`} />
            </div>
          )}

          {/* Explicit Confirmation Dialog */}
          {confirmAction && (
            <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-400/40 space-y-3">
              <div className="text-xs text-amber-200 font-semibold">
                {confirmAction === 'visibility'
                  ? `Confirm changing YouTube video (${existingYtId}) visibility on "${String(ytStatus.account_name || 'SR Facts')}"?`
                  : `Confirm ${mode === 'public_now' ? 'PUBLIC' : mode === 'scheduled' ? 'SCHEDULED' : 'PRIVATE TEST'} upload to "${String(ytStatus.account_name || 'SR Facts')}"?`}
              </div>
              <div className="text-[11px] text-slate-300">
                • Mode: <strong>{mode}</strong><br />
                • Visibility: <strong>{mode === 'public_now' ? 'public' : 'private'}</strong>
                {mode === 'scheduled' ? ` (publishAt: ${scheduleDt} IST)` : ''}<br />
                • Audience: <strong>selfDeclaredMadeForKids = true</strong>
              </div>
              <div className="flex gap-2">
                <button
                  onClick={confirmAction === 'visibility' ? executeChangeVisibility : executePublish}
                  className="px-3.5 py-1.5 rounded-lg bg-yellow-400 text-slate-950 font-bold text-xs cursor-pointer"
                >
                  Confirm &amp; Execute
                </button>
                <button onClick={() => setConfirmAction(null)} className="px-3.5 py-1.5 rounded-lg bg-slate-800 text-slate-300 text-xs cursor-pointer">
                  Cancel
                </button>
              </div>
            </div>
          )}

          {errorMsg && (
            <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-xs text-rose-200">{errorMsg}</div>
          )}

          {uploadState && (Boolean(uploadState.uploading) || Boolean(existingYtId) || Boolean(uploadState.error)) && (
            <div className="p-4 rounded-xl bg-slate-900/80 border border-cyan-500/30 space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-cyan-300 font-semibold">{String(uploadState.status_message || 'YouTube Status')}</span>
                <span>{Number(uploadState.progress_pct || 0)}%</span>
              </div>
              <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-gradient-to-r from-yellow-400 to-cyan-400 transition-all" style={{ width: `${Number(uploadState.progress_pct || 0)}%` }} />
              </div>
              {existingYtId && (
                <div className="pt-2 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                  <div className="space-y-0.5 text-slate-300">
                    <div className="flex items-center gap-1 text-emerald-300">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      YouTube ID: <span className="font-mono">{existingYtId}</span>
                    </div>
                    <div>
                      Privacy: <strong>{String(currentPrivacy || 'private')}</strong> • Processing:{' '}
                      <strong>{String(uploadState.processing_status || selectedVideo?.youtube_processing_status || 'processing')}</strong> • MySQL:{' '}
                      <strong>{uploadState.mysql_saved ? 'Saved' : 'Not saved (configure MYSQL_PASSWORD)'}</strong>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <a
                      href={String(uploadState.youtube_url || selectedVideo?.youtube_url || `https://youtube.com/shorts/${existingYtId}`)}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/20 border border-emerald-400/40 text-emerald-200 font-semibold"
                    >
                      <ExternalLink className="w-3.5 h-3.5" /> Open on YouTube
                    </a>
                    <a
                      href={String(uploadState.studio_url || selectedVideo?.youtube_studio_url || `https://studio.youtube.com/video/${existingYtId}/edit`)}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-red-500/20 border border-red-400/40 text-red-200 font-semibold"
                    >
                      <ExternalLink className="w-3.5 h-3.5" /> Open in YouTube Studio
                    </a>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
