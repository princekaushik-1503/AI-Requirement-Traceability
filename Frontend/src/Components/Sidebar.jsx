import React from 'react';
import { NavLink } from 'react-router-dom';
import { FolderKanban, FileText, Upload, Code, GitMerge, History, Cpu } from 'lucide-react';

export default function Sidebar() {
  const links = [
    { name: '2. Project Management', path: '/projects', icon: FolderKanban },
    { name: '3. Requirements', path: '/requirements', icon: FileText },
    { name: '4. Code & Test Upload', path: '/upload', icon: Upload },
    { name: '5. Extracted Code Structure', path: '/structure', icon: Code },
    { name: '6. Traceability Matrix (RTM)', path: '/rtm', icon: GitMerge },
    { name: '7. Version History', path: '/history', icon: History },
    { name: '8. AI Impact Analysis', path: '/impact', icon: Cpu },
  ];

  return (
    <aside className="w-72 bg-slate-800/50 border-r border-slate-700/80 p-4 min-h-[calc(100vh-4rem)] flex flex-col gap-2">
      <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider px-3 py-2">Modules</div>
      {links.map((link) => {
        const Icon = link.icon;
        return (
          <NavLink
            key={link.path}
            to={link.path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                isActive
                  ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/20'
                  : 'text-slate-300 hover:bg-slate-700/50 hover:text-white'
              }`
            }
          >
            <Icon className="w-4 h-4" />
            {link.name}
          </NavLink>
        );
      })}
    </aside>
  );
}