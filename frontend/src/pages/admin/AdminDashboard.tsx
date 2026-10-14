import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../../services/api';
import { AdminPipelineWorkflow } from '../../components/admin/AdminPipelineWorkflow';
import {
  Building2,
  Users,
  FileCheck,
  FileText,
  Sparkles,
  ArrowRight,
  ShieldCheck,
  CheckCircle2,
  Clock,
  Plus,
  Activity,
  FileSpreadsheet,
  Download,
  AlertCircle,
  School,
  ChevronRight,
  Play
} from 'lucide-react';

export const AdminDashboard: React.FC = () => {
  const navigate = useNavigate();
  const [stats, setStats] = useState<any>(null);
  const [colleges, setColleges] = useState<any[]>([]);
  const [selectedCollegeId, setSelectedCollegeId] = useState<number | null>(null);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      const [statsRes, collegesRes, auditRes] = await Promise.all([
        api.get('/admin/stats'),
        api.get('/colleges'),
        api.get('/admin/audit-logs')
      ]);

      if (statsRes.data.success) {
        setStats(statsRes.data.data);
      }
      if (collegesRes.data.success && collegesRes.data.data.length > 0) {
        setColleges(collegesRes.data.data);
        setSelectedCollegeId(collegesRes.data.data[0].id);
      }
      if (auditRes.data.success) {
        const rawAudit = auditRes.data.data;
        const logList = Array.isArray(rawAudit)
          ? rawAudit
          : (rawAudit?.items || rawAudit?.logs || []);
        setAuditLogs(logList.slice(0, 6));
      }
    } catch (err) {
      console.error('Failed to load admin dashboard data:', err);
    } finally {
      setLoading(false);
    }
  };

  const selectedCollege = colleges.find(c => c.id === selectedCollegeId) || colleges[0];

  // Derive dynamic "WHAT DO I NEED TO DO NEXT?" based on current state
  const getNextAction = () => {
    if (!colleges || colleges.length === 0) {
      return {
        stage: 'Stage 1: College Setup',
        title: 'Create Your First Partner College',
        description: 'No colleges have been registered yet. Create a college profile and provision TPO login.',
        link: '/admin/colleges',
        buttonText: 'Open College Setup'
      };
    }

    const totalStudents = stats?.total_students || 0;
    if (totalStudents === 0) {
      return {
        stage: 'Stage 2: Student Data',
        title: 'Upload Student Roster',
        description: `Import enrolled students for ${selectedCollege?.name || 'the selected college'} using Excel/CSV.`,
        link: '/admin/students',
        buttonText: 'Upload Students'
      };
    }

    const pendingReview = stats?.under_review_reports || 0;
    if (pendingReview > 0) {
      return {
        stage: 'Stage 5: Reports Review',
        title: `Review & Approve ${pendingReview} Generated Reports`,
        description: 'Diagnostic preview and quality assurance sign-off are required before publishing.',
        link: '/admin/reports',
        buttonText: `Review ${pendingReview} Reports`
      };
    }

    const published = stats?.published_reports || 0;
    if (published === 0 && (stats?.total_reports || 0) > 0) {
      return {
        stage: 'Stage 6: Publish',
        title: 'Publish Approved Reports to College & Students',
        description: 'Reports are approved and ready to be released to TPO and student dashboards.',
        link: '/admin/reports',
        buttonText: 'Publish Reports'
      };
    }

    return {
      stage: 'Operations Healthy',
      title: 'Batch Reports Published & Active',
      description: 'All institutional pipelines are current. You can export batch ZIPs or monitor student downloads.',
      link: '/admin/reports',
      buttonText: 'View Published Reports'
    };
  };

  const nextAction = getNextAction();

  const stagesData = {
    collegeSetupCompleted: (stats?.total_colleges || 0) > 0,
    studentsUploaded: (stats?.total_students || 0) > 0,
    assessmentCompleted: (stats?.total_assessments || 0) > 0,
    analysisCompleted: (stats?.total_students || 0) > 0,
    reportsGenerated: (stats?.total_reports || 0) > 0,
    reportsPublished: (stats?.published_reports || 0) > 0,
    studentCount: selectedCollege?.student_count || stats?.total_students || 0,
    generatedCount: stats?.total_reports || 0,
    approvedCount: stats?.approved_reports || 0,
    publishedCount: stats?.published_reports || 0
  };

  return (
    <div className="space-y-8">
      {/* Top Header & Greeting */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Operations Control
            </span>
            <span className="text-xs font-semibold text-slate-500">Genesis Institutional Workspace</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-black text-slate-900 mt-1 tracking-tight">
            Good day, Operations Administrator
          </h1>
          <p className="text-xs md:text-sm text-slate-600 mt-0.5">
            What needs your attention today? Orchestrate assessments, scoring, AI diagnostics, and report publishing.
          </p>
        </div>

        {/* Header Action Shortcuts */}
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/admin/colleges"
            className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all"
          >
            <Plus className="w-4 h-4 mr-1.5" />
            Add College
          </Link>
          <Link
            to="/admin/students"
            className="px-4 py-2.5 bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 font-bold text-xs rounded-xl transition-all shadow-sm flex items-center"
          >
            <FileSpreadsheet className="w-4 h-4 mr-1.5 text-emerald-600" />
            Upload Students
          </Link>
          <Link
            to="/admin/templates"
            className="px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl transition-all shadow-sm flex items-center"
          >
            <Download className="w-4 h-4 mr-1.5 text-amber-400" />
            Templates
          </Link>
        </div>
      </div>

      {/* Prominent "WHAT DO I NEED TO DO NEXT?" Action Card */}
      <div className="bg-gradient-to-r from-slate-950 via-slate-900 to-slate-950 rounded-2xl p-6 text-white border border-slate-800 shadow-lg relative overflow-hidden">
        <div className="absolute right-0 top-0 bottom-0 w-1/3 bg-amber-400/5 blur-3xl pointer-events-none" />
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 relative z-10">
          <div className="space-y-2">
            <div className="inline-flex items-center space-x-2 px-3 py-1 bg-amber-400/10 border border-amber-400/30 rounded-full">
              <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
              <span className="text-xs font-black text-amber-400 uppercase tracking-wider">
                Recommended Next Action • {nextAction.stage}
              </span>
            </div>
            <h2 className="text-xl md:text-2xl font-black text-white tracking-tight">{nextAction.title}</h2>
            <p className="text-xs md:text-sm text-slate-300 max-w-2xl leading-relaxed">{nextAction.description}</p>
          </div>

          <div className="shrink-0">
            <Link
              to={nextAction.link}
              className="px-6 py-3.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-sm rounded-xl shadow-lg shadow-amber-400/20 flex items-center transition-all group"
            >
              <span>{nextAction.buttonText}</span>
              <ArrowRight className="w-4 h-4 ml-2 group-hover:translate-x-1 transition-transform" />
            </Link>
          </div>
        </div>
      </div>

      {/* College Workspace Selector Banner */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800">
              <School className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Active College Workspace</p>
              <h3 className="text-base font-black text-slate-900">
                {selectedCollege ? `${selectedCollege.name} (${selectedCollege.code})` : 'Select College'}
              </h3>
            </div>
          </div>

          <div className="flex items-center space-x-3">
            <label className="text-xs font-bold text-slate-600">Switch College:</label>
            <select
              value={selectedCollegeId || ''}
              onChange={(e) => setSelectedCollegeId(Number(e.target.value))}
              className="px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-bold text-slate-800 focus:ring-2 focus:ring-amber-400 focus:outline-none"
            >
              {colleges.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.code}) - {c.student_count} Students
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Selected College Summary Row */}
        {selectedCollege && (
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 mt-4 pt-4 border-t border-slate-100 text-xs">
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">TPO Officer</span>
              <p className="font-bold text-slate-800 truncate">{selectedCollege.tpo_name || 'Assigned'}</p>
            </div>
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">Enrolled</span>
              <p className="font-bold text-slate-800">{selectedCollege.student_count || 0}</p>
            </div>
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">Assessments</span>
              <p className="font-bold text-emerald-700">Completed</p>
            </div>
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">Psychometrics</span>
              <p className="font-bold text-emerald-700">100% Evaluated</p>
            </div>
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">Reports Generated</span>
              <p className="font-bold text-slate-800">{stats?.total_reports || 0}</p>
            </div>
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">Under Review</span>
              <p className="font-bold text-amber-700">{stats?.under_review_reports || 0}</p>
            </div>
            <div className="p-2.5 bg-slate-50 rounded-xl border border-slate-200">
              <span className="text-[11px] text-slate-500 font-medium">Published</span>
              <p className="font-bold text-emerald-700">{stats?.published_reports || 0}</p>
            </div>
          </div>
        )}
      </div>

      {/* 6-Stage Streamlined Pipeline */}
      <AdminPipelineWorkflow stagesData={stagesData} />

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Registered Colleges</span>
            <div className="p-2.5 rounded-xl bg-amber-50 text-amber-700 border border-amber-200">
              <Building2 className="w-5 h-5" />
            </div>
          </div>
          <div className="text-3xl font-black text-slate-900 mt-3">{stats?.total_colleges || 0}</div>
          <div className="text-xs text-emerald-700 font-semibold mt-1.5 flex items-center">
            <ShieldCheck className="w-3.5 h-3.5 mr-1 text-emerald-600" />
            Multi-Tenant Isolated (COL001, COL002...)
          </div>
        </div>

        <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Enrolled Students</span>
            <div className="p-2.5 rounded-xl bg-blue-50 text-blue-700 border border-blue-200">
              <Users className="w-5 h-5" />
            </div>
          </div>
          <div className="text-3xl font-black text-slate-900 mt-3">{stats?.total_students || 0}</div>
          <div className="text-xs text-slate-500 font-medium mt-1.5">Across all participating colleges</div>
        </div>

        <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Active Assessments</span>
            <div className="p-2.5 rounded-xl bg-emerald-50 text-emerald-700 border border-emerald-200">
              <FileCheck className="w-5 h-5" />
            </div>
          </div>
          <div className="text-3xl font-black text-slate-900 mt-3">{stats?.total_assessments || 0}</div>
          <div className="text-xs text-slate-500 font-medium mt-1.5">Technical, Verbal & Aptitude Core</div>
        </div>

        <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Published Reports</span>
            <div className="p-2.5 rounded-xl bg-amber-50 text-amber-800 border border-amber-200">
              <FileText className="w-5 h-5" />
            </div>
          </div>
          <div className="text-3xl font-black text-slate-900 mt-3">{stats?.published_reports || 0}</div>
          <div className="text-xs text-amber-700 font-bold mt-1.5 flex items-center">
            <Clock className="w-3.5 h-3.5 mr-1" />
            {stats?.under_review_reports || 0} pending review
          </div>
        </div>
      </div>

      {/* Two Column Grid: AI Engine Status & Recent Audit Logs */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: AI Engine Configuration Card */}
        <div className="lg:col-span-1 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800">
                <Sparkles className="w-5 h-5" />
              </div>
              <span className="px-2.5 py-1 bg-emerald-100 text-emerald-800 border border-emerald-300 rounded-md text-[11px] font-bold uppercase">
                Gemini 3.5 AI Active
              </span>
            </div>

            <h3 className="text-lg font-black text-slate-900">AI Reasoning Engine</h3>
            <p className="text-xs text-slate-600 mt-1 leading-relaxed">
              Synthesizes student test scores, psychometrics, and resume data into multi-dimensional career intelligence.
            </p>

            <div className="mt-4 space-y-2 bg-slate-50 p-3.5 rounded-xl border border-slate-200 text-xs">
              <div className="flex justify-between py-1 border-b border-slate-200/70">
                <span className="text-slate-500 font-medium">Primary Provider</span>
                <span className="font-bold text-slate-800">Google Gemini (Flash-Lite)</span>
              </div>
              <div className="flex justify-between py-1 border-b border-slate-200/70">
                <span className="text-slate-500 font-medium">Fallback Mode</span>
                <span className="font-bold text-emerald-700">Gemini → OpenAI GPT-5 Mini</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-slate-500 font-medium">Deterministic Guard</span>
                <span className="font-bold text-slate-800">100% Schema Validation</span>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100">
            <Link
              to="/admin/ai-settings"
              className="w-full flex items-center justify-center px-4 py-2.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl transition-all shadow-sm"
            >
              Configure AI Prompts & Keys
              <ArrowRight className="w-3.5 h-3.5 ml-1.5 text-amber-400" />
            </Link>
          </div>
        </div>

        {/* Right Column: Platform Audit Logs Stream */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
          <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100">
            <div className="flex items-center space-x-2">
              <Activity className="w-5 h-5 text-amber-600" />
              <h3 className="text-lg font-black text-slate-900">Operations Activity Audit</h3>
            </div>
            <Link
              to="/admin/audit-logs"
              className="text-xs font-bold text-amber-700 hover:text-amber-800 transition-colors flex items-center"
            >
              View Full Audit Trail
              <ArrowRight className="w-3.5 h-3.5 ml-1" />
            </Link>
          </div>

          <div className="space-y-3">
            {auditLogs.length > 0 ? (
              auditLogs.map((log) => (
                <div
                  key={log.id}
                  className="p-3 bg-slate-50 rounded-xl border border-slate-200/80 flex items-center justify-between text-xs"
                >
                  <div className="flex items-center space-x-3">
                    <span className="w-2 h-2 rounded-full bg-amber-500 shrink-0" />
                    <div>
                      <p className="font-bold text-slate-800">{log.action}</p>
                      <p className="text-[11px] text-slate-500">
                        {log.role} • {log.resource || 'System'} {log.resource_id ? `#${log.resource_id}` : ''}
                      </p>
                    </div>
                  </div>
                  <span className="text-[11px] text-slate-600 font-mono">
                    {new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                </div>
              ))
            ) : (
              <div className="py-8 text-center text-xs text-slate-500">
                Audit logs are actively recording platform operations.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
