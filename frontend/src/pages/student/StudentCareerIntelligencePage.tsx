import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  Compass,
  Sparkles,
  TrendingUp,
  Target,
  Layers,
  Award,
  BookOpen,
  Calendar,
  Loader2,
  CheckCircle2
} from 'lucide-react';

export const StudentCareerIntelligencePage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (user?.student_id) {
      fetchData(user.student_id);
    }
  }, [user]);

  const fetchData = async (studentId: number) => {
    try {
      const res = await api.get(`/students/${studentId}/dashboard`);
      if (res.data.success) {
        setData(res.data.data);
      }
    } catch (err) {
      console.error('Failed to load career intelligence:', err);
    } finally {
      setLoading(false);
    }
  };

  const careerIntel = data?.career_intelligence;
  const trajectory = careerIntel?.five_year_trajectory;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              AI Reasoning
            </span>
            <span className="text-xs font-semibold text-slate-500">Career Trajectory Engine</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">AI Career Intelligence & Trajectory</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Synthesizing assessment performance, psychometrics & target job role suitability
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-bold px-3.5 py-2 rounded-xl bg-amber-50 text-amber-900 border border-amber-200 shadow-sm">
          <Sparkles className="w-4 h-4 mr-1 text-amber-700" />
          Gemini AI Powered Synthesis
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : careerIntel ? (
        <div className="space-y-6">
          {/* Primary Career Domains Grid */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-sm font-black text-slate-900">Primary Career Domain Alignment</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {careerIntel.primary_career_domains?.map((dom: any, idx: number) => (
                <div key={idx} className="p-5 rounded-xl bg-slate-50 border border-slate-200 flex flex-col justify-between">
                  <div>
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-[10px] uppercase font-bold text-slate-500">Domain #{idx + 1}</span>
                      <span className="text-sm font-black font-mono text-amber-800">{dom.alignment_score}% Match</span>
                    </div>
                    <h4 className="text-base font-bold text-slate-900 mb-2">{dom.domain_name}</h4>
                    <p className="text-xs text-slate-600 leading-relaxed">{dom.rationale}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recommended Target Job Roles */}
          <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
            <h3 className="text-sm font-black text-slate-900">Recommended Target Job Roles & Bridging Requirements</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {careerIntel.recommended_target_roles?.map((role: any, idx: number) => {
                const title = role.role_title || role.title || `Target Role #${idx + 1}`;
                const fit = role.fit_level || role.outlook || 'High Fit';
                const competencies = role.key_matching_competencies || role.required_skills || [];
                const bridge = role.bridging_requirements || role.bridge_skills || [];
                const rationale = role.rationale || role.career_path_fit || '';

                return (
                  <div key={idx} className="p-5 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                    <div className="flex items-center justify-between">
                      <h4 className="text-base font-bold text-slate-900">{title}</h4>
                      <span className="px-2.5 py-0.5 rounded text-[10px] font-black bg-blue-100 text-blue-800 border border-blue-200 uppercase">
                        {fit}
                      </span>
                    </div>

                    {rationale && (
                      <p className="text-xs text-slate-600 leading-relaxed">{rationale}</p>
                    )}

                    <div className="space-y-2 text-xs">
                      {competencies.length > 0 && (
                        <div>
                          <span className="text-slate-500 font-bold block text-[10px] uppercase">Matching Competencies</span>
                          <div className="flex flex-wrap gap-1.5 mt-1">
                            {competencies.map((c: string, ci: number) => (
                              <span key={ci} className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 border border-emerald-300 text-[11px] font-bold">
                                {c}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {bridge.length > 0 && (
                        <div className="pt-1">
                          <span className="text-slate-500 font-bold block text-[10px] uppercase">Bridging Requirements</span>
                          <div className="flex flex-wrap gap-1.5 mt-1">
                            {bridge.map((b: string, bi: number) => (
                              <span key={bi} className="px-2 py-0.5 rounded bg-amber-100 text-amber-900 border border-amber-300 text-[11px] font-bold">
                                {b}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* 5-Year Professional Trajectory */}
          {trajectory && (
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
              <h3 className="text-sm font-black text-slate-900">Five-Year Professional Growth Trajectory</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-5 rounded-xl bg-slate-50 border border-slate-200">
                  <span className="text-xs font-black text-amber-800 block mb-1">Years 1–2: Foundation</span>
                  <p className="text-xs text-slate-600 leading-relaxed font-medium">{trajectory.year_1_2 || trajectory.years_1_2 || "Master core foundations, tooling, and collaborative software delivery."}</p>
                </div>
                <div className="p-5 rounded-xl bg-slate-50 border border-slate-200">
                  <span className="text-xs font-black text-blue-700 block mb-1">Years 3–4: Acceleration</span>
                  <p className="text-xs text-slate-600 leading-relaxed font-medium">{trajectory.year_3_4 || trajectory.years_3_4 || "Lead complex feature architectures, optimization, and cross-team integrations."}</p>
                </div>
                <div className="p-5 rounded-xl bg-slate-50 border border-slate-200">
                  <span className="text-xs font-black text-emerald-700 block mb-1">Years 5+: Leadership</span>
                  <p className="text-xs text-slate-600 leading-relaxed font-medium">{trajectory.year_5_plus || trajectory.years_5_plus || "Drive technical strategy, high-scale architecture, and engineering mentorship."}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
};
