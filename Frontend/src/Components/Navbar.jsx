import React from 'react';
import { LogOut, User, Folder } from 'lucide-react';

export default function Navbar({ username, activeProject, onLogout }) {
  return (
    <header className="bg-slate-800 border-b border-slate-700 h-16 flex items-center justify-between px-6 sticky top-0 z-50">
      <div className="flex items-center gap-3">
        <span className="text-2xl">🧠</span>
        <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">
          AI Traceability & Impact Platform
        </h1>
      </div>
      <div className="flex items-center gap-6">
        <div className="flex items-center gap-2 text-sm text-slate-300 bg-slate-900/60 px-3 py-1.5 rounded-lg border border-slate-700">
          <Folder className="w-4 h-4 text-blue-400" />
          <span>Project: <strong className="text-white">{activeProject || 'None Selected'}</strong></span>
        </div>
        <div className="flex items-center gap-2 text-sm text-slate-300">
          <User className="w-4 h-4 text-emerald-400" />
          <span>{username}</span>
        </div>
        <button
          onClick={onLogout}
          className="flex items-center gap-2 text-sm bg-red-600/20 text-red-400 hover:bg-red-600/30 px-3 py-1.5 rounded-lg border border-red-500/30 transition-all"
        >
          <LogOut className="w-4 h-4" /> Logout
        </button>
      </div>
    </header>
  );
}