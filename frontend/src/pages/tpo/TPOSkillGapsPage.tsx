import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  Brain,
  AlertTriangle,
  Calendar,
  Layers,
  Sparkles,
  Loader2,
  TrendingUp,
  Clock,
  CheckCircle2,
  BookOpen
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

export const TPOSkillGapsPage: React.FC = () => {
  const { user } = useAuth();
  const [batches, setBatches] = useState<BatchItem[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [trainingIntel, setTrainingIntel] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user?.college_id) {
      fetchBatches();
    } else {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (selectedBatchId) {
      fetchBatchTrainingIntelligence(selectedBatchId);
    } else {
      setLoading(false);
    }
  }, [selectedBatchId]);

  const fetchBatches = async () => {
    if (!user?.college_id) return;
    try {
      const res = await api.get(`/colleges/${user.college_id}/batches`);
      if (res.data.success) {
        const list = extractBatchList(res.data.data);
        setBatches(list);
        if (list.length > 0 && selectedBatchId === null) {
          const published = list.filter((b: BatchItem) => b.is_published);
          const defaultBatch = published.length > 0 ? published[0] : list[0];
          setSelectedBatchId(defaultBatch.id);
        } else if (list.length === 0) {
          setLoading(false);
        }
      } else {
        setLoading(false);
      }
    } catch (err) {
      console.error('Failed to fetch batches:', err);
      setBatches([]);
      setLoading(false);
    }
  };

  const fetchBatchTrainingIntelligence = async (batchId: number) => {
    setLoading(true);
    try {
      const res = await api.get(`/analytics/batches/${batchId}/training-intelligence`);
      if (res.data.success) {
        setTrainingIntel(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch batch training intelligence:', err);
    } finally {
      setLoading(false);
    }
  };

  const getPriorityBadge = (priority: string) => {
    switch (priority?.toUpperCase()) {
      case 'CRITICAL':
        return 'bg-rose-100 text-rose-800 border-rose-200';
      case 'HIGH':
        return 'bg-amber-100 text-amber-800 border-amber-200';
      case 'MODERATE':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      default:
        return 'bg-emerald-100 text-emerald-800 border-emerald-200';
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Institutional Intelligence
            </span>
            <span className="text-xs font-semibold text-slate-500">{user?.college_name}</span>
          </div>
          <h1 className="text-2xl md:text-3xl font-black text-slate-900 mt-1 tracking-tight">
            Batch Training Intelligence & Capability Matrix
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            4-Tier institutional training priorities, section-level diagnostics & actionable intervention blueprints
          </p>
        </div>

        {/* Batch Selector */}
        {batches.length > 0 && (
          <div className="flex items-center space-x-2 bg-white px-3.5 py-2 rounded-xl border border-slate-200 shadow-sm">
            <span className="text-xs font-bold text-slate-500">Target Batch:</span>
            <select
              value={selectedBatchId || ''}
              onChange={(e) => setSelectedBatchId(Number(e.target.value))}
              className="text-xs font-bold text-slate-800 bg-transparent outline-none cursor-pointer"
            >
              {batches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_code} ({b.name})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {loading ? (
        <div className="flex justify-center py-24">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : trainingIntel ? (
        <>
          {/* Summary KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Cohort Assessed</span>
              <div className="text-2xl font-black text-slate-900 mt-2">{trainingIntel.assessed_students} / {trainingIntel.total_students}</div>
              <div className="text-xs text-slate-500 mt-1">Students Assessed</div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Technical Standing</span>
              <div className="text-2xl font-black text-blue-700 mt-2">{trainingIntel.averages?.technical}%</div>
              <div className="text-xs text-slate-500 mt-1">Average Core Score</div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Verbal Articulation</span>
              <div className="text-2xl font-black text-emerald-700 mt-2">{trainingIntel.averages?.verbal}%</div>
              <div className="text-xs text-slate-500 mt-1">Average Communication</div>
            </div>

            <div className="p-5 rounded-2xl bg-white border border-slate-200 shadow-sm">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Quantitative Aptitude</span>
              <div className="text-2xl font-black text-amber-800 mt-2">{trainingIntel.averages?.aptitude}%</div>
              <div className="text-xs text-slate-500 mt-1">Average Logic Score</div>
            </div>
          </div>

          {/* 4-Tier Training Priority Matrix */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <h3 className="text-sm font-black text-slate-900">4-Tier Institutional Training Priority Matrix</h3>
                <p className="text-[11px] text-slate-500">Grounded in actual 60-question section benchmarks</p>
              </div>
              <span className="text-xs font-bold text-amber-800 bg-amber-50 px-3 py-1 rounded-lg border border-amber-200">
                Actionable Interventions
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
              {trainingIntel.training_priority_matrix?.map((item: any, idx: number) => (
                <div key={idx} className="p-5 rounded-xl bg-slate-50 border border-slate-200 flex flex-col justify-between">
                  <div>
                    <div className="flex items-center justify-between mb-3">
                      <span className={`px-2.5 py-0.5 rounded text-[10px] font-black uppercase tracking-wider border ${getPriorityBadge(item.priority)}`}>
                        {item.priority} Priority
                      </span>
                      <span className="text-xs font-bold font-mono text-slate-700">{item.average_score}% Avg</span>
                    </div>

                    <h4 className="text-sm font-black text-slate-900 mb-2">{item.area}</h4>
                    <p className="text-xs text-slate-600 leading-relaxed mb-3">
                      {item.training_outcome}
                    </p>

                    <div className="text-[11px] space-y-1 text-slate-500 font-medium">
                      <div>• Affected: <strong className="text-slate-800">{item.affected_students} students ({item.affected_percentage}%)</strong></div>
                      <div>• Prescribed: <strong className="text-slate-800">{item.recommended_sessions} sessions</strong> ({item.suggested_duration})</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Department Competency & Psychometric Development */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Department Comparison */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100">
                  <div>
                    <h3 className="text-sm font-black text-slate-900">Department Readiness Standings</h3>
                    <p className="text-[11px] text-slate-500">Benchmark comparison across engineering branches</p>
                  </div>
                  <Layers className="w-5 h-5 text-blue-700" />
                </div>

                <div className="space-y-3">
                  {trainingIntel.department_comparison?.map((d: any, idx: number) => (
                    <div key={idx} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between">
                      <div>
                        <div className="flex items-center space-x-2">
                          <span className="px-2 py-0.5 bg-slate-200 text-slate-900 font-black text-[10px] rounded">
                            {d.short_code}
                          </span>
                          <span className="text-xs font-bold text-slate-900">{d.department}</span>
                        </div>
                        <span className="text-[11px] text-slate-500 mt-1 block">
                          {d.total_students} Candidates • Need: {d.primary_training_need}
                        </span>
                      </div>
                      <div className="text-right">
                        <span className="text-sm font-black text-slate-900 font-mono">{d.average_score}%</span>
                        <span className="text-[10px] block font-bold text-amber-800">{d.readiness_status}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Recommended Institutional Training Schedule */}
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4 pb-3 border-b border-slate-100">
                  <div>
                    <h3 className="text-sm font-black text-slate-900">Recommended Institutional Training Blueprint</h3>
                    <p className="text-[11px] text-slate-500">Phased rollout schedule for campus readiness</p>
                  </div>
                  <Calendar className="w-5 h-5 text-amber-700" />
                </div>

                <div className="space-y-3">
                  {trainingIntel.recommended_training_schedule?.map((phase: any, idx: number) => (
                    <div key={idx} className="p-3.5 rounded-xl bg-amber-50/50 border border-amber-200/80">
                      <div className="flex justify-between text-xs font-bold text-amber-900 mb-1">
                        <span>{phase.phase}</span>
                        <span className="text-[11px] font-medium text-slate-600">{phase.sessions}</span>
                      </div>
                      <h4 className="text-xs font-black text-slate-900 mb-1">{phase.module}</h4>
                      <p className="text-[11px] text-slate-600 leading-relaxed mb-2">{phase.expected_outcome}</p>
                      <span className="text-[10px] font-bold text-amber-800 bg-white px-2 py-0.5 rounded border border-amber-200">
                        Target: {phase.target_students}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </>
      ) : null}
    </div>
  );
};
