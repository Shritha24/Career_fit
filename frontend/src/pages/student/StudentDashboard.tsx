import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  GraduationCap,
  FileCheck2,
  Brain,
  Compass,
  FileSearch,
  FileText,
  Download,
  AlertTriangle,
  CheckCircle2,
  TrendingUp,
  Clock,
  ArrowRight,
  Loader2,
  Sparkles
} from 'lucide-react';
import {
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  Tooltip
} from 'recharts';

export const StudentDashboard: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);

  useEffect(() => {
    if (user?.student_id) {
      fetchStudentDashboard(user.student_id, selectedBatchId);
    }
  }, [user, selectedBatchId]);

  const fetchStudentDashboard = async (studentId: number, batchId: number | null) => {
    try {
      setLoading(true);
      setError(null);
      const url = batchId ? `/students/${studentId}/dashboard?batch_id=${batchId}` : `/students/${studentId}/dashboard`;
      const res = await api.get(url);
      if (res.data.success) {
        setData(res.data.data);
        if (!batchId && res.data.data.selected_batch?.id) {
          setSelectedBatchId(res.data.data.selected_batch.id);
        }
      } else {
        setError(res.data.message || 'Failed to load your career dashboard.');
      }
    } catch (err: any) {
      console.error('Failed to fetch student dashboard:', err);
      setError(err?.response?.data?.detail || 'Unable to connect to the server to load your dashboard.');
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadPDF = async () => {
    if (!data?.report?.id) return;
    try {
      const res = await api.get(`/reports/${data.report.id}/download`, {
        responseType: 'blob',
      });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${user?.full_name?.replace(/\s+/g, '_') || 'Student'}_Official_Career_Report.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert('Your report is currently undergoing review and will be published shortly.');
    }
  };

  const radarData = data?.psychometric?.trait_scores
    ? Object.entries(data.psychometric.trait_scores).map(([trait, score]) => ({
        trait,
        score: Number(score),
      }))
    : [];

  // Helper safe score extractors
  const getPct = (val: any) => (typeof val === 'object' && val !== null ? Number(val.percentage ?? 0) : Number(val ?? 0));
  const getObt = (val: any) => (typeof val === 'object' && val !== null ? Number(val.obtained ?? val.score ?? 0) : Number(val ?? 0));
  const getMax = (val: any) => (typeof val === 'object' && val !== null ? Number(val.max ?? val.max_score ?? 0) : Number(val ?? 0));

  const techPct = getPct(data?.scores?.technical);
  const techObt = getObt(data?.scores?.technical);
  const techMax = getMax(data?.scores?.technical);

  const verbPct = getPct(data?.scores?.verbal);
  const verbObt = getObt(data?.scores?.verbal);
  const verbMax = getMax(data?.scores?.verbal);

  const aptPct = getPct(data?.scores?.aptitude);
  const aptObt = getObt(data?.scores?.aptitude);
  const aptMax = getMax(data?.scores?.aptitude);

  const overallScore = data?.scores?.overall_score ?? (techObt + verbObt + aptObt);
  const overallMax = data?.scores?.overall_max ?? (techMax + verbMax + aptMax);
  const overallPct = data?.scores?.overall_percentage ?? (overallMax > 0 ? (overallScore / overallMax) * 100 : 0);

  return (
    <div className="space-y-8">
      {/* Top Profile Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Student Portal
            </span>
            <span className="text-xs font-semibold text-slate-500">{data?.student?.college_name}</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-black text-slate-900 mt-1 tracking-tight">
            Welcome, {user?.full_name || 'Student'}
          </h1>
          <p className="text-xs text-slate-600 mt-0.5 font-medium">
            USN: <span className="font-mono font-bold text-amber-800">{data?.student?.usn}</span> • {data?.student?.department} (Semester {data?.student?.semester})
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Assessment Batch Switcher */}
          {data?.batch_history && data.batch_history.length > 1 && (
            <div className="flex items-center space-x-2 bg-white px-3 py-1.5 rounded-xl border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500">Assessment Report:</span>
              <select
                value={selectedBatchId || ''}
                onChange={(e) => setSelectedBatchId(Number(e.target.value))}
                className="text-xs font-bold text-slate-800 bg-transparent outline-none cursor-pointer"
              >
                {data.batch_history.map((b: any) => (
                  <option key={b.id} value={b.id}>
                    {b.batch_code} ({b.name}) {b.is_published ? '• Published' : ''}
                  </option>
                ))}
              </select>
            </div>
          )}

          {data?.report?.is_published && (
            <button
              onClick={handleDownloadPDF}
              className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all"
            >
              <Download className="w-4 h-4 mr-1.5" />
              Download Official 6-Page PDF Report
            </button>
          )}
        </div>
      </div>

      {loading ? (
        <div className="flex flex-col items-center justify-center py-24 space-y-3">
          <Loader2 className="w-9 h-9 text-amber-500 animate-spin" />
          <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Loading Career Dashboard...</p>
        </div>
      ) : error ? (
        <div className="p-8 rounded-2xl bg-white border border-rose-200 text-center space-y-4 shadow-sm my-6">
          <div className="w-12 h-12 rounded-full bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-base font-black text-slate-900">Unable to Load Career Dashboard</h3>
            <p className="text-xs text-slate-600 mt-1 max-w-md mx-auto">{error}</p>
          </div>
          <button
            onClick={() => user?.student_id && fetchStudentDashboard(user.student_id, selectedBatchId)}
            className="px-5 py-2.5 bg-slate-900 hover:bg-slate-800 text-white font-black text-xs uppercase tracking-wider rounded-xl transition-all shadow-sm"
          >
            Retry Loading
          </button>
        </div>
      ) : data ? (
        <>
          {/* Diagnostic Score Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Technical Core</span>
              <div className="text-3xl font-black text-blue-700 mt-2">{techPct.toFixed(1)}%</div>
              <div className="text-xs text-slate-500 font-medium mt-1">
                {techObt.toFixed(0)}/{techMax.toFixed(0)} marks ({techPct.toFixed(1)}%)
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Verbal Communication</span>
              <div className="text-3xl font-black text-emerald-700 mt-2">{verbPct.toFixed(1)}%</div>
              <div className="text-xs text-slate-500 font-medium mt-1">
                {verbObt.toFixed(0)}/{verbMax.toFixed(0)} marks ({verbPct.toFixed(1)}%)
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Aptitude & Logic</span>
              <div className="text-3xl font-black text-amber-800 mt-2">{aptPct.toFixed(1)}%</div>
              <div className="text-xs text-slate-500 font-medium mt-1">
                {aptObt.toFixed(0)}/{aptMax.toFixed(0)} marks ({aptPct.toFixed(1)}%)
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Overall Assessment</span>
              <div className="text-3xl font-black text-slate-900 mt-2">
                {overallPct.toFixed(1)}%
              </div>
              <div className="text-xs text-amber-800 font-bold mt-1">
                {overallScore.toFixed(0)}/{overallMax.toFixed(0)} ({overallPct.toFixed(1)}%)
              </div>
            </div>
          </div>

          {/* Topic Metadata Notice if not provided */}
          {!data.scores?.has_topic_metadata && (
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between text-xs text-slate-600">
              <div className="flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
                <span>
                  {data.scores?.topic_metadata_notice ||
                    'Topic-level analysis is unavailable because topic metadata was not provided in the uploaded assessment.'}
                </span>
              </div>
              <span className="font-bold text-slate-500 uppercase tracking-wider text-[10px]">Section-Level Intelligence Active</span>
            </div>
          )}

          {/* Psychometric Radar & Career Fit */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Psychometric Radar */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-sm font-black text-slate-900">Your Psychometric Profile</h3>
                  <p className="text-[11px] text-slate-500">13-Trait workplace temperament radar</p>
                </div>
                <Brain className="w-5 h-5 text-amber-700" />
              </div>

              {radarData.length > 0 ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                      <PolarGrid stroke="#e2e8f0" />
                      <PolarAngleAxis dataKey="trait" tick={{ fill: '#475569', fontSize: 9, fontWeight: 600 }} />
                      <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#cbd5e1" tick={false} />
                      <Radar name="My Score" dataKey="score" stroke="#2563eb" fill="#3b82f6" fillOpacity={0.3} />
                      <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px', fontWeight: 600 }} />
                    </RadarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-64 flex items-center justify-center text-xs text-slate-400 bg-slate-50 rounded-xl">
                  Psychometric profile pending batch evaluation.
                </div>
              )}

              <div className="mt-4 pt-3 border-t border-slate-100 flex justify-between text-xs">
                <span className="text-slate-500 font-medium">
                  Dominant: <strong className="text-emerald-700">{data.psychometric?.dominant_traits?.slice(0, 2).join(', ') || 'Evaluating'}</strong>
                </span>
                <span className="text-slate-500 font-medium">
                  Focus: <strong className="text-amber-800">{data.psychometric?.development_traits?.slice(0, 2).join(', ') || 'Evaluating'}</strong>
                </span>
              </div>
            </div>

            {/* Target Career Domains */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100">
                  <h3 className="text-sm font-black text-slate-900">AI Career Intelligence Alignment</h3>
                  <Link to="/student/career-analysis" className="text-xs font-bold text-amber-800 hover:text-amber-950 flex items-center">
                    Explore Roles <ArrowRight className="w-3.5 h-3.5 ml-1" />
                  </Link>
                </div>

                <div className="space-y-3">
                  {data.career_intelligence?.primary_career_domains && data.career_intelligence.primary_career_domains.length > 0 ? (
                    data.career_intelligence.primary_career_domains.map((dom: any, idx: number) => (
                      <div key={idx} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                        <div className="flex justify-between text-xs font-bold mb-1">
                          <span className="text-slate-900">{typeof dom === 'object' ? dom.domain_name : dom}</span>
                          <span className="text-amber-800 font-bold font-mono">
                            {typeof dom === 'object' && dom.alignment_score ? `${dom.alignment_score}% Match` : 'Recommended'}
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-600 leading-relaxed">
                          {typeof dom === 'object' && dom.rationale ? dom.rationale : 'Synthesized across core assessment indicators.'}
                        </p>
                      </div>
                    ))
                  ) : (
                    <div className="p-6 text-center text-xs text-slate-400 bg-slate-50 rounded-xl">
                      Career trajectory synthesis is scheduled for generation.
                    </div>
                  )}
                </div>
              </div>

              {/* Resume ATS Quick CTA */}
              <div className="mt-6 p-4 rounded-xl bg-amber-50 border border-amber-200 flex items-center justify-between">
                <div>
                  <h4 className="text-xs font-bold text-amber-950">ATS Resume Analyzer</h4>
                  <p className="text-[11px] text-slate-600 mt-0.5">Test your resume against real target job roles</p>
                </div>
                <Link
                  to="/student/resume-analysis"
                  className="px-3.5 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-[11px] rounded-lg shadow-sm transition-all"
                >
                  Analyze Resume
                </Link>
              </div>
            </div>
          </div>
        </>
      ) : (
        <div className="p-12 text-center bg-white rounded-2xl border border-slate-200 text-slate-500">
          <p className="text-sm font-bold text-slate-800">No Assessment Data Available</p>
          <p className="text-xs text-slate-500 mt-1">Your college has not yet published an assessment batch for your account.</p>
        </div>
      )}
    </div>
  );
};
