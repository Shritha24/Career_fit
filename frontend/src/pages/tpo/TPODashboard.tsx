import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  Building2,
  Users,
  FileCheck,
  FileText,
  BarChart3,
  Download,
  ShieldCheck,
  TrendingUp,
  Brain,
  Layers,
  ArrowRight,
  Loader2,
  CheckCircle2,
  School
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar
} from 'recharts';

import { extractBatchList, BatchItem } from '../../utils/batchUtils';

export const TPODashboard: React.FC = () => {
  const { user } = useAuth();
  const [overview, setOverview] = useState<any | null>(null);
  const [batches, setBatches] = useState<BatchItem[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [downloadingZip, setDownloadingZip] = useState(false);

  useEffect(() => {
    if (user?.college_id) {
      fetchBatches();
    }
  }, [user]);

  useEffect(() => {
    if (user?.college_id) {
      fetchCollegeOverview(user.college_id, selectedBatchId);
    }
  }, [user, selectedBatchId]);

  const fetchBatches = async () => {
    if (!user?.college_id) return;
    try {
      const res = await api.get(`/colleges/${user.college_id}/batches`);
      if (res.data.success) {
        const batchList = extractBatchList(res.data.data);
        setBatches(batchList);
        if (batchList.length > 0 && selectedBatchId === null) {
          const published = batchList.filter((b: BatchItem) => b.is_published);
          const defaultBatch = published.length > 0 ? published[0] : batchList[0];
          setSelectedBatchId(defaultBatch.id);
        }
      }
    } catch (err) {
      console.error('Failed to fetch batches:', err);
      setBatches([]);
    }
  };

  const fetchCollegeOverview = async (collegeId: number, batchId: number | null) => {
    setLoading(true);
    try {
      const params: any = {};
      if (batchId) params.batch_id = batchId;
      const res = await api.get(`/analytics/college/${collegeId}/overview`, { params });
      if (res.data.success) {
        setOverview(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch college overview:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadAllZip = async () => {
    if (!user?.college_id) return;
    setDownloadingZip(true);
    try {
      const params: any = {};
      if (selectedBatchId) params.batch_id = selectedBatchId;
      const selectedBatch = batches.find(b => b.id === selectedBatchId);
      const filename = selectedBatch 
        ? `COL${user.college_name || 'GEN'}_BATCH-${selectedBatch.batch_code}_REPORTS.zip`
        : `${user.college_name?.replace(/\s+/g, '_') || 'College'}_All_Reports.zip`;

      await downloadAuthenticatedFile(
        `/colleges/${user.college_id}/reports/download-zip${selectedBatchId ? `?batch_id=${selectedBatchId}` : ''}`,
        filename,
        'POST'
      );
    } catch (err) {
      alert('No published reports available for download yet.');
    } finally {
      setDownloadingZip(false);
    }
  };

  // Format radar data
  const radarData = overview?.psychometric_distribution
    ? Object.entries(overview.psychometric_distribution).map(([trait, score]) => ({
        trait,
        score: Number(score),
      }))
    : [];

  return (
    <div className="space-y-8">
      {/* Welcome Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              TPO Portal
            </span>
            <span className="text-xs font-semibold text-slate-500">Institutional Placement Analytics</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-black text-slate-900 mt-1 tracking-tight">
            {user?.college_name || 'College Placement Dashboard'}
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Placement Cell Analytics, Skill Gap Intelligence & Batch Student Reports
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Batch Selector */}
          <div className="flex items-center space-x-2 bg-white px-3 py-1.5 rounded-xl border border-slate-300 shadow-sm">
            <Layers className="w-4 h-4 text-amber-700 shrink-0" />
            <select
              value={selectedBatchId || ''}
              onChange={(e) => setSelectedBatchId(e.target.value ? Number(e.target.value) : null)}
              className="text-xs font-bold text-slate-800 bg-transparent outline-none cursor-pointer"
            >
              <option value="">All Batches & Cohorts</option>
              {batches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_code} — {b.name}
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={handleDownloadAllZip}
            disabled={downloadingZip}
            className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all disabled:opacity-50"
          >
            {downloadingZip ? (
              <>
                <Loader2 className="w-4 h-4 mr-1.5 animate-spin" />
                Packaging Reports...
              </>
            ) : (
              <>
                <Download className="w-4 h-4 mr-1.5" />
                Download Batch Reports (ZIP)
              </>
            )}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : overview ? (
        <>
          {/* Key Metric Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                {selectedBatchId ? "Assessed Students" : "Cohort Enrolments"}
              </span>
              <div className="text-3xl font-black text-slate-900 mt-2">
                {overview.students_assessed}{" "}
                <span className="text-sm text-slate-400 font-semibold">
                  / {overview.total_enrolments || overview.total_students}
                </span>
              </div>
              <div className="text-xs text-amber-800 font-bold mt-1">
                {selectedBatchId
                  ? `${Math.round((overview.students_assessed / Math.max(overview.total_students, 1)) * 100)}% Participation Rate`
                  : `${overview.unique_students || overview.total_students} Unique Students (${Math.round((overview.students_assessed / Math.max(overview.total_enrolments || overview.total_students, 1)) * 100)}% Assessed)`}
              </div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Avg Technical Score</span>
              <div className="text-3xl font-black text-blue-700 mt-2">{overview.average_technical_score}%</div>
              <div className="text-xs text-slate-500 font-medium mt-1">DSA, SQL & Core Computing</div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Avg Verbal & Aptitude</span>
              <div className="text-3xl font-black text-emerald-700 mt-2">{overview.average_verbal_score}%</div>
              <div className="text-xs text-slate-500 font-medium mt-1">Aptitude: {overview.average_aptitude_score}%</div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">College Readiness Index</span>
              <div className="text-3xl font-black text-amber-800 mt-2">{overview.average_overall_score}%</div>
              <div className="text-xs text-slate-500 font-medium mt-1">Placement Benchmark Standing</div>
            </div>
          </div>

          {/* Visual Analytics Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Psychometric Radar */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-sm font-black text-slate-900">Cohort Psychometric Radar</h3>
                  <p className="text-[11px] text-slate-500">Average distribution across 13 workplace traits</p>
                </div>
                <Brain className="w-5 h-5 text-amber-700" />
              </div>

              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart cx="50%" cy="50%" outerRadius="75%" data={radarData}>
                    <PolarGrid stroke="#e2e8f0" />
                    <PolarAngleAxis dataKey="trait" tick={{ fill: '#475569', fontSize: 9, fontWeight: 600 }} />
                    <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#cbd5e1" tick={false} />
                    <Radar name="Cohort Average" dataKey="score" stroke="#ca8a04" fill="#eab308" fillOpacity={0.3} />
                    <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px', fontWeight: 600 }} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Department Performance Horizontal Bar */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="text-sm font-black text-slate-900">Department Competency Standing</h3>
                  <p className="text-[11px] text-slate-500">Average benchmark scores by engineering branch</p>
                </div>
                <BarChart3 className="w-5 h-5 text-blue-700" />
              </div>

              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={overview.department_performance} layout="vertical" margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                    <XAxis type="number" domain={[0, 100]} tick={{ fill: '#475569', fontSize: 10 }} />
                    <YAxis type="category" dataKey="department" tick={{ fill: '#475569', fontSize: 10, fontWeight: 600 }} width={70} />
                    <Tooltip contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', borderRadius: '8px', fontSize: '11px', fontWeight: 600 }} />
                    <Bar dataKey="average_score" fill="#3b82f6" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Common Skill Gaps & Target Roles */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Top Common Skill Gaps */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100">
                <h3 className="text-sm font-black text-slate-900">Critical Cohort Skill Gaps</h3>
                <Link to="/tpo/skill-gaps" className="text-xs font-bold text-amber-800 hover:text-amber-950 flex items-center">
                  Full Heatmap <ArrowRight className="w-3.5 h-3.5 ml-1" />
                </Link>
              </div>

              <div className="space-y-3">
                {overview.common_skill_gaps?.map((gap: any, i: number) => (
                  <div key={i} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between">
                    <div>
                      <div className="text-xs font-bold text-slate-900">{gap.topic}</div>
                      <div className="text-[11px] text-slate-500 mt-0.5">
                        Avg Accuracy: <span className="text-rose-700 font-bold">{gap.average_accuracy}%</span> • {gap.students_affected_count} candidates affected
                      </div>
                    </div>
                    <span className="px-2.5 py-0.5 rounded text-[10px] font-black bg-rose-100 text-rose-800 border border-rose-200">
                      {gap.severity}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Career Domain Alignment Distribution */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <h3 className="text-sm font-black text-slate-900 mb-4 pb-3 border-b border-slate-100">Career Domain Fit Distribution</h3>
              <div className="space-y-3.5">
                {overview.top_career_domains?.map((dom: any, i: number) => (
                  <div key={i} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200">
                    <div className="flex justify-between text-xs font-bold mb-1.5">
                      <span className="text-slate-800">{dom.domain}</span>
                      <span className="text-amber-800 font-mono font-bold">{dom.percentage}% ({dom.student_count} candidates)</span>
                    </div>
                    <div className="h-2 w-full bg-slate-200 rounded-full overflow-hidden">
                      <div className="h-full bg-amber-500 rounded-full" style={{ width: `${dom.percentage}%` }}></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
};
