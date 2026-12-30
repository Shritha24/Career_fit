import React, { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Building2,
  Users,
  FileCheck,
  Brain,
  FileText,
  BarChart3,
  ShieldAlert,
  LogOut,
  Menu,
  X,
  Sparkles,
  Compass,
  FileSearch,
  School,
  ChevronRight,
  FileSpreadsheet,
  UserCircle
} from 'lucide-react';

interface DashboardLayoutProps {
  children: React.ReactNode;
}

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({ children }) => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const getNavLinks = () => {
    if (!user) return [];

    if (user.role === 'admin') {
      return [
        { label: 'Overview', path: '/admin/dashboard', icon: LayoutDashboard },
        { label: 'Colleges', path: '/admin/colleges', icon: Building2 },
        { label: 'Students', path: '/admin/students', icon: Users },
        { label: 'Psychometrics', path: '/admin/psychometric', icon: Brain },
        { label: 'Reports & Review', path: '/admin/reports', icon: FileText },
        { label: 'AI Configuration', path: '/admin/ai-settings', icon: Sparkles },
        { label: 'Templates', path: '/admin/templates', icon: FileSpreadsheet },
        { label: 'Audit Logs', path: '/admin/audit-logs', icon: ShieldAlert },
      ];
    }

    if (user.role === 'tpo') {
      return [
        { label: 'College Overview', path: '/tpo/dashboard', icon: LayoutDashboard },
        { label: 'Students Directory', path: '/tpo/students', icon: Users },
        { label: 'Published Reports', path: '/tpo/reports', icon: FileText },
        { label: 'Skill Gap Analytics', path: '/tpo/skill-gaps', icon: BarChart3 },
      ];
    }

    // Student Links (Strictly 4 Read-Only Intelligence Views)
    return [
      { label: 'My Career Dashboard', path: '/student/dashboard', icon: LayoutDashboard },
      { label: 'Career Intelligence', path: '/student/career-analysis', icon: Compass },
      { label: 'Resume & ATS Match', path: '/student/resume-analysis', icon: FileSearch },
      { label: 'Official Career Report', path: '/student/reports', icon: FileText },
    ];
  };

  const navLinks = getNavLinks();

  const getRoleBadge = () => {
    if (user?.role === 'admin') {
      return (
        <span className="bg-amber-400 text-slate-950 font-black px-2 py-0.5 rounded text-[10px] tracking-wider uppercase shadow-sm">
          ADMIN
        </span>
      );
    }
    if (user?.role === 'tpo') {
      return (
        <span className="bg-amber-400 text-slate-950 font-black px-2 py-0.5 rounded text-[10px] tracking-wider uppercase shadow-sm">
          TPO PORTAL
        </span>
      );
    }
    return (
      <span className="bg-amber-400 text-slate-950 font-black px-2 py-0.5 rounded text-[10px] tracking-wider uppercase shadow-sm">
        STUDENT
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col md:flex-row text-slate-900">
      {/* Mobile Top Navigation */}
      <div className="md:hidden flex items-center justify-between p-4 bg-slate-950 border-b border-slate-800 text-white">
        <Link to="/" className="flex items-center space-x-2.5">
          <img src="/logo.png" alt="Platform Logo" className="w-8 h-8 object-contain" />
          <span className="font-black text-sm text-white tracking-wide">Genesis Career Intel</span>
        </Link>
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="p-2 text-slate-300 hover:text-white"
        >
          {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>

      {/* Sidebar Navigation (Navy 950 Dark Surface) */}
      <aside
        className={`${
          mobileMenuOpen ? 'block' : 'hidden'
        } md:block w-full md:w-64 bg-slate-950 border-r border-slate-800 flex flex-col shrink-0 min-h-screen z-20`}
      >
        {/* Brand Header */}
        <div className="p-5 border-b border-slate-800/90 hidden md:flex items-center space-x-3 bg-slate-950">
          <div className="w-10 h-10 rounded-xl bg-white p-1 shadow-sm flex items-center justify-center shrink-0">
            <img src="/logo.png" alt="Genesis Logo" className="w-full h-full object-contain" />
          </div>
          <div>
            <h1 className="font-bold text-sm text-white leading-tight">Career Intelligence</h1>
            <p className="text-[11px] text-amber-400 font-semibold tracking-wide">Genesis Platform</p>
          </div>
        </div>

        {/* User Card */}
        <Link to="/admin/profile" className="block p-3.5 mx-3 my-3 bg-slate-900/90 rounded-xl border border-slate-800 text-slate-200 hover:bg-slate-800 transition-colors">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[11px] text-slate-400 font-medium">Active Account</span>
            {getRoleBadge()}
          </div>
          <p className="font-bold text-sm text-white truncate">{user?.full_name || user?.username}</p>
          {user?.college_name && (
            <p className="text-xs text-slate-400 flex items-center mt-1 truncate">
              <School className="w-3 h-3 mr-1 text-amber-400 shrink-0" />
              <span className="truncate">{user.college_name}</span>
            </p>
          )}
          {user?.student_code && (
            <p className="text-[11px] text-amber-400 font-mono mt-0.5">ID: {user.student_code}</p>
          )}
        </Link>

        {/* Nav Links */}
        <nav className="flex-1 px-3 py-2 space-y-1 overflow-y-auto">
          {navLinks.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setMobileMenuOpen(false)}
                className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-semibold transition-all ${
                  isActive
                    ? 'bg-amber-400 text-slate-950 shadow-md shadow-amber-400/20'
                    : 'text-slate-300 hover:bg-slate-900 hover:text-white'
                }`}
              >
                <div className="flex items-center space-x-3">
                  <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-slate-950 font-bold' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </div>
                {isActive && <ChevronRight className="w-4 h-4 text-slate-950" />}
              </Link>
            );
          })}
        </nav>

        {/* Footer Logout */}
        <div className="p-4 border-t border-slate-800 bg-slate-950">
          <button
            onClick={logout}
            className="w-full flex items-center justify-center px-4 py-2.5 text-xs font-bold text-rose-300 bg-rose-950/40 hover:bg-rose-900/50 rounded-xl transition-colors border border-rose-800/40"
          >
            <LogOut className="w-3.5 h-3.5 mr-2" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area (Clean Light Surface with White Cards) */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto bg-slate-100 min-h-screen">
        <div className="p-6 md:p-8 max-w-7xl w-full mx-auto">{children}</div>
      </main>
    </div>
  );
};
