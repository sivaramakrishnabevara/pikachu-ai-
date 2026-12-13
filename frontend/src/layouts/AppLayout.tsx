import React, { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  LayoutDashboard, Sparkles, BookOpen, Users, Film, Clapperboard,
  FileVideo, ShieldCheck, CalendarDays, Youtube,
  BarChart3, DollarSign, Bot, ScrollText, Settings, Zap, Menu, X, KeyRound
} from 'lucide-react';
import { PikachuMascot } from '../components/PikachuMascot';
import { getStoredApiToken, setStoredApiToken } from '../services/api';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/studio', label: 'AI Content Studio', icon: Sparkles },
  { to: '/stories', label: 'Story Generator', icon: BookOpen },
  { to: '/characters', label: 'Character Studio', icon: Users },
  { to: '/animation', label: 'Animation Studio', icon: Film },
  { to: '/editor', label: 'Video Editor', icon: Clapperboard },
  { to: '/library', label: 'Video Library', icon: FileVideo },
  { to: '/approval', label: 'Approval Center', icon: ShieldCheck },
  { to: '/calendar', label: 'Content Calendar', icon: CalendarDays },
  { to: '/youtube', label: 'YouTube', icon: Youtube },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/monetization', label: 'Monetization', icon: DollarSign },
  { to: '/automation', label: 'Automation Tasks', icon: Bot },
  { to: '/logs', label: 'Activity Logs', icon: ScrollText },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const AppLayout: React.FC = () => {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [showTokenBox, setShowTokenBox] = useState(false);
  const [tokenInput, setTokenInput] = useState(getStoredApiToken());

  const saveToken = () => {
    setStoredApiToken(tokenInput);
    setShowTokenBox(false);
    window.location.reload();
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#070B18] text-slate-100">
      {/* Mobile overlay */}
      {mobileOpen && (
        <div
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-30 bg-black/60 md:hidden"
        />
      )}

      {/* Sidebar (fixed on desktop, slide-over drawer on mobile) */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 shrink-0 border-r border-slate-800/80 bg-[#0A1022]/95 flex flex-col transform transition-transform duration-200 md:static md:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-4 py-4 border-b border-slate-800/80">
          <div className="flex items-center gap-3">
            <PikachuMascot size={40} />
            <div>
              <div className="flex items-center gap-1.5 font-bold tracking-wide text-yellow-400 text-base">
                <span>PIKACHU AI</span>
                <Zap className="w-3.5 h-3.5 text-cyan-400" />
              </div>
              <p className="text-[11px] text-slate-400">YouTube Shorts • 9:16</p>
            </div>
          </div>
          <button
            onClick={() => setMobileOpen(false)}
            className="md:hidden text-slate-400 hover:text-white p-1"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-0.5">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-yellow-400/15 text-yellow-300 border border-yellow-400/30 shadow-[0_0_12px_rgba(250,204,21,0.12)]'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/60 border border-transparent'
                }`
              }
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-800/80 text-[11px] text-slate-500 space-y-1.5">
          <div className="flex items-center justify-between">
            <span>1080×1920 • 30 FPS • 45s</span>
            <button
              onClick={() => setShowTokenBox((v) => !v)}
              className="text-cyan-400 hover:text-cyan-300 flex items-center gap-1 cursor-pointer"
              title="Configure Cloud API Auth Token"
            >
              <KeyRound className="w-3.5 h-3.5" /> Auth
            </button>
          </div>
          {showTokenBox && (
            <div className="pt-1 space-y-1.5">
              <input
                type="password"
                value={tokenInput}
                onChange={(e) => setTokenInput(e.target.value)}
                placeholder="Cloud X-Pikachu-Token"
                className="w-full rounded bg-slate-900 border border-slate-700 px-2 py-1 text-[11px] text-white"
              />
              <button
                onClick={saveToken}
                className="w-full rounded bg-yellow-400 text-slate-950 font-semibold py-1 text-[11px] cursor-pointer"
              >
                Save Token
              </button>
            </div>
          )}
          <div className="text-cyan-400/80">YouTube Only • Asia/Kolkata</div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Mobile Top Bar */}
        <header className="flex md:hidden items-center justify-between px-4 py-3 border-b border-slate-800/80 bg-[#0A1022]">
          <button
            onClick={() => setMobileOpen(true)}
            className="text-slate-200 hover:text-yellow-400 p-1"
            aria-label="Open navigation"
          >
            <Menu className="w-6 h-6" />
          </button>
          <span className="font-bold text-yellow-400 text-sm tracking-wide">PIKACHU AI</span>
          <button
            onClick={() => setShowTokenBox((v) => !v)}
            className="text-cyan-400 p-1"
            aria-label="API Auth"
          >
            <KeyRound className="w-5 h-5" />
          </button>
        </header>

        <main className="flex-1 overflow-y-auto p-4 md:p-6 bg-[radial-gradient(ellipse_at_top_right,_rgba(34,211,238,0.06),_transparent_45%),radial-gradient(ellipse_at_bottom_left,_rgba(250,204,21,0.05),_transparent_45%)]">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
