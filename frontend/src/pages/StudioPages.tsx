import React, { useEffect, useState } from 'react';
import { Sparkles, CheckCircle, XCircle, Trash2, Play, ShieldCheck, Calendar, Film, Users, BookOpen } from 'lucide-react';
import { API_BASE, studioApi } from '../services/api';
import { VideoItem } from '../types/studio';
import { PrivateYouTubeUploadPanel } from '../components/PrivateYouTubeUploadPanel';

export const ContentStudioPage: React.FC = () => {
  const [category, setCategory] = useState('animal_stories');
  const [titleTe, setTitleTe] = useState('చిన్న కుందేలు మరియు మంచి స్నేహితుడు');
  const [titleEn, setTitleEn] = useState('The Little Bunny and the Good Friend');
  const [generating, setGenerating] = useState(false);
  const [result, setResult] = useState<VideoItem | null>(null);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const vid = await studioApi.generateVideo({ category, title_telugu: titleTe, title_english: titleEn }, false);
      setResult(vid);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2">
        <Sparkles className="w-6 h-6 text-yellow-400" /> AI Content Studio (45s Telugu Shorts/Reels)
      </h1>
      <div className="glass-card-glow rounded-2xl p-6 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-slate-400 block mb-1">Weekly Category</label>
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white">
              <option value="animal_stories">Monday: Animal Stories</option>
              <option value="moral_stories">Tuesday: Moral Stories</option>
              <option value="educational_stories">Wednesday: Educational Stories</option>
              <option value="funny_cartoons">Thursday: Funny Cartoons</option>
              <option value="science_and_nature">Friday: Science & Nature</option>
              <option value="good_habits">Saturday: Good Habits</option>
              <option value="magical_adventures">Sunday: Magical Adventures</option>
            </select>
          </div>
          <div>
            <label className="text-xs text-slate-400 block mb-1">English Title</label>
            <input value={titleEn} onChange={(e) => setTitleEn(e.target.value)} className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white" />
          </div>
        </div>
        <div>
          <label className="text-xs text-slate-400 block mb-1">Telugu Story Title (తెలుగు శీర్షిక)</label>
          <input value={titleTe} onChange={(e) => setTitleTe(e.target.value)} className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-sm text-white" />
        </div>
        <button disabled={generating} onClick={handleGenerate} className="px-5 py-2.5 rounded-xl bg-yellow-400 hover:bg-yellow-300 text-slate-950 font-bold text-sm transition cursor-pointer">
          {generating ? 'Queuing Pipeline...' : 'Generate Complete 45s Cartoon Video'}
        </button>
        {result && (
          <div className="p-4 rounded-xl bg-slate-900/80 border border-cyan-500/30 text-xs text-cyan-200">
            Job queued: <span className="font-mono">{result.video_id}</span> — Status: {result.status}. Check Dashboard or Video Library for progress & preview!
          </div>
        )}
      </div>
    </div>
  );
};

export const StoryGeneratorPage: React.FC = () => {
  const [stories, setStories] = useState<Array<Record<string, unknown>>>([]);
  useEffect(() => { studioApi.getStories().then(setStories).catch(() => {}); }, []);
  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><BookOpen className="w-6 h-6 text-cyan-400" /> Telugu Story Generator</h1>
      {stories.length === 0 ? <div className="glass-card rounded-2xl p-6 text-sm text-slate-400">No stories generated yet.</div> : stories.map((s) => (
        <div key={String(s.story_id)} className="glass-card rounded-2xl p-5 space-y-2">
          <div className="text-lg font-bold text-yellow-300">{String(s.title_telugu)}</div>
          <div className="text-xs text-slate-400">{String(s.title_english)} • Model: {String(s.model_used || 'local')}</div>
          <p className="text-sm text-slate-200 leading-relaxed">{String(s.story)}</p>
          <div className="text-xs text-emerald-300">నీతి: {String(s.moral)}</div>
        </div>
      ))}
    </div>
  );
};

export const CharacterStudioPage: React.FC = () => {
  const [chars, setChars] = useState<Array<Record<string, unknown>>>([]);
  useEffect(() => { studioApi.getCharacters().then(setChars).catch(() => {}); }, []);
  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Users className="w-6 h-6 text-yellow-400" /> Original 2D Character Studio</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {chars.map((c) => (
          <div key={String(c.character_id)} className="glass-card rounded-2xl p-5 space-y-2">
            <div className="text-base font-bold text-white">{String(c.name)} ({String(c.name_telugu || '')})</div>
            <div className="text-xs text-cyan-300">Species: {String(c.species)} • Seed: {String(c.generation_seed)}</div>
            <div className="text-xs text-slate-300">Personality: {String(c.personality)}</div>
            <div className="text-[11px] text-emerald-400">{String(c.license_info)}</div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const AnimationStudioPage: React.FC = () => (
  <div className="max-w-5xl mx-auto space-y-4">
    <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Film className="w-6 h-6 text-cyan-400" /> 2D Cartoon Animation Studio</h1>
    <div className="glass-card rounded-2xl p-6 text-sm text-slate-300 space-y-2">
      <p><strong>Mode A (Default):</strong> CPU-friendly procedural 2D cartoon animation engine (1080×1920 @ 30 FPS) with layered backgrounds, moving clouds, water streams, eye blinking, lip-sync, and character hopping/walking/waving.</p>
      <p><strong>Mode B (Optional GPU):</strong> ComfyUI workflow integration when CUDA GPU is detected and enabled in Settings.</p>
    </div>
  </div>
);

export const VideoEditorPage: React.FC = () => (
  <div className="max-w-5xl mx-auto space-y-4">
    <h1 className="text-2xl font-bold text-white">FFmpeg Video Editor & Audio Mixer</h1>
    <div className="glass-card rounded-2xl p-6 text-sm text-slate-300 space-y-2">
      <p>Fixed Output Spec: <strong>1080×1920 (9:16) • 45 Seconds • 30 FPS • H.264 (yuv420p) • AAC 48kHz • +faststart MP4</strong>.</p>
      <p>Includes automatic audio ducking (sidechaincompress) for original CC0 background music during Telugu narration, plus burned-in Telugu Unicode ASS subtitles.</p>
    </div>
  </div>
);

export const VideoLibraryPage: React.FC = () => {
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const [previewId, setPreviewId] = useState<string | null>(null);
  const [selectedUploadId, setSelectedUploadId] = useState<string | undefined>(undefined);
  const load = () => studioApi.getVideos().then(setVideos).catch(() => {});
  useEffect(() => { load(); }, []);

  return (
    <div className="max-w-6xl mx-auto space-y-5">
      <h1 className="text-2xl font-bold text-white">Video Library</h1>
      <PrivateYouTubeUploadPanel initialVideoId={selectedUploadId} />
      {previewId && (
        <div className="glass-card-glow rounded-2xl p-4 flex flex-col items-center gap-3">
          <video key={previewId} controls className="max-h-[460px] rounded-xl border border-slate-700" src={`${API_BASE}/videos/${previewId}/preview`} />
          <button onClick={() => setPreviewId(null)} className="text-xs text-slate-400 hover:text-white cursor-pointer">Close Preview</button>
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {videos.map((v) => (
          <div key={v.video_id} className="glass-card rounded-2xl p-4 space-y-3">
            <div className="flex justify-between items-start gap-2">
              <div>
                <div className="font-bold text-yellow-300 text-sm">{v.title_telugu || v.video_id}</div>
                <div className="text-xs text-slate-400">{v.title_english}</div>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300">{v.status}</span>
            </div>
            <div className="text-xs text-slate-400">
              {v.width || 1080}×{v.height || 1920} • {v.duration_seconds || 45}s • Safety: {v.safety_status || 'pending'}
            </div>
            <div className="flex items-center gap-2 pt-1">
              <button onClick={() => setPreviewId(v.video_id)} className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-cyan-500/20 text-cyan-300 text-xs cursor-pointer">
                <Play className="w-3.5 h-3.5" /> Preview
              </button>
              <button onClick={() => { if (confirm('Delete local video files?')) studioApi.deleteVideo(v.video_id).then(load); }} className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-rose-500/20 text-rose-300 text-xs cursor-pointer">
                <Trash2 className="w-3.5 h-3.5" /> Delete
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export const ApprovalCenterPage: React.FC = () => {
  const [videos, setVideos] = useState<VideoItem[]>([]);
  const load = () => studioApi.getVideos().then(setVideos).catch(() => {});
  useEffect(() => { load(); }, []);

  const approve = async (id: string) => {
    const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
    await studioApi.approveVideo(id, {
      destinations: ['youtube'],
      scheduled_publish_ist: `${tomorrow}T07:00:00+05:30`,
      notes: 'Approved via Desktop Approval Center (YouTube Shorts)',
    });
    load();
  };

  const reject = async (id: string) => {
    await studioApi.rejectVideo(id, 'Rejected by owner during review');
    load();
  };

  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><ShieldCheck className="w-6 h-6 text-emerald-400" /> Video Approval Center</h1>
      {videos.map((v) => (
        <div key={v.video_id} className="glass-card rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="font-bold text-yellow-300">{v.title_telugu}</div>
            <div className="text-xs text-slate-400">Status: {v.status} • Safety: {v.safety_status} • Tech Valid: {String(v.technical_valid)}</div>
          </div>
          <div className="flex gap-2">
            <button onClick={() => approve(v.video_id)} className="flex items-center gap-1 px-3.5 py-2 rounded-lg bg-emerald-500/20 border border-emerald-400/40 text-emerald-300 text-xs font-semibold cursor-pointer">
              <CheckCircle className="w-4 h-4" /> Approve for 7 AM IST
            </button>
            <button onClick={() => reject(v.video_id)} className="flex items-center gap-1 px-3.5 py-2 rounded-lg bg-rose-500/20 border border-rose-400/40 text-rose-300 text-xs font-semibold cursor-pointer">
              <XCircle className="w-4 h-4" /> Reject
            </button>
          </div>
        </div>
      ))}
    </div>
  );
};

export const ContentCalendarPage: React.FC = () => {
  const days = ['Monday: Animal Stories', 'Tuesday: Moral Stories', 'Wednesday: Educational Stories', 'Thursday: Funny Cartoons', 'Friday: Science & Nature', 'Saturday: Good Habits', 'Sunday: Magical Adventures'];
  return (
    <div className="max-w-5xl mx-auto space-y-4">
      <h1 className="text-2xl font-bold text-white flex items-center gap-2"><Calendar className="w-6 h-6 text-yellow-400" /> Content Calendar (Daily 7:00 AM IST)</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {days.map((d) => (
          <div key={d} className="glass-card rounded-xl p-4 flex justify-between items-center text-sm">
            <span className="text-slate-200 font-medium">{d}</span>
            <span className="text-xs text-cyan-300">07:00 AM IST</span>
          </div>
        ))}
      </div>
    </div>
  );
};
