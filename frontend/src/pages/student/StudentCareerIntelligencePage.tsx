import React, { useEffect, useState, useMemo } from 'react';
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
  CheckCircle2,
  Search,
  Filter,
  Briefcase,
  ChevronRight,
  ExternalLink,
  ChevronDown,
  Info,
  X,
  ArrowUpDown,
  GraduationCap,
  ShieldCheck
} from 'lucide-react';

export const StudentCareerIntelligencePage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);

  // Tab state: 'synthesis' or 'explorer'
  const [activeTab, setActiveTab] = useState<'synthesis' | 'explorer'>('synthesis');

  // 250+ Roles Explorer state
  const [allRoles, setAllRoles] = useState<any[]>([]);
  const [loadingRoles, setLoadingRoles] = useState(false);
  const [roleSearch, setRoleSearch] = useState('');
  const [selectedDomain, setSelectedDomain] = useState('All');
  const [alignmentFilter, setAlignmentFilter] = useState('All');
  const [sortBy, setSortBy] = useState<'alignment_desc' | 'title_asc' | 'domain_asc'>('alignment_desc');
  const [selectedRoleModal, setSelectedRoleModal] = useState<any | null>(null);

  useEffect(() => {
    if (user?.student_id) {
      fetchData(user.student_id);
      fetchRecommendations(user.student_id);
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

  const fetchRecommendations = async (studentId: number) => {
    setLoadingRoles(true);
    try {
      const res = await api.get(`/students/${studentId}/career-recommendations`);
      if (res.data.success) {
        setAllRoles(res.data.data.all_alignments || res.data.data.top_recommendations || []);
      }
    } catch (err) {
      console.warn('Personalized recommendations fetch failed, falling back to catalog:', err);
      try {
        const catRes = await api.get('/students/career-roles/catalog?limit=300');
        if (catRes.data.success) {
          const roles = (catRes.data.data.roles || []).map((r: any) => ({
            ...r,
            alignment_percentage: 65.0,
            alignment_level: 'Benchmark Evaluated',
            badge_color: 'slate',
            reason: 'Standard industry role profile from Genesis Career Taxonomy.'
          }));
          setAllRoles(roles);
        }
      } catch (catErr) {
        console.error('Catalog fetch failed:', catErr);
      }
    } finally {
      setLoadingRoles(false);
    }
  };

  const careerIntel = data?.career_intelligence;
  const trajectory = careerIntel?.five_year_trajectory;

  // Compute unique domains from allRoles
  const availableDomains = useMemo(() => {
    const set = new Set<string>();
    allRoles.forEach(r => {
      if (r.domain) set.add(r.domain);
    });
    return ['All', ...Array.from(set).sort()];
  }, [allRoles]);

  // Filter and sort roles
  const filteredRoles = useMemo(() => {
    return allRoles
      .filter(r => {
        const titleMatch = (r.title || '').toLowerCase().includes(roleSearch.toLowerCase());
        const domainMatch = (r.domain || '').toLowerCase().includes(roleSearch.toLowerCase());
        const skillMatch = (r.required_skills || []).some((s: string) =>
          s.toLowerCase().includes(roleSearch.toLowerCase())
        );
        const searchMatches = roleSearch === '' || titleMatch || domainMatch || skillMatch;

        const domainMatches = selectedDomain === 'All' || r.domain === selectedDomain;

        let alignMatches = true;
        if (alignmentFilter === 'Strong') {
          alignMatches = (r.alignment_percentage || 0) >= 75;
        } else if (alignmentFilter === 'Moderate') {
          alignMatches = (r.alignment_percentage || 0) >= 60 && (r.alignment_percentage || 0) < 75;
        } else if (alignmentFilter === 'Developing') {
          alignMatches = (r.alignment_percentage || 0) < 60;
        }

        return searchMatches && domainMatches && alignMatches;
      })
      .sort((a, b) => {
        if (sortBy === 'alignment_desc') {
          return (b.alignment_percentage || 0) - (a.alignment_percentage || 0);
        } else if (sortBy === 'title_asc') {
          return (a.title || '').localeCompare(b.title || '');
        } else {
          return (a.domain || '').localeCompare(b.domain || '');
        }
      });
  }, [allRoles, roleSearch, selectedDomain, alignmentFilter, sortBy]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Career Engine
            </span>
            <span className="text-xs font-semibold text-slate-500">Genesis Talent Intelligence</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">AI Career Intelligence & Trajectory</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Evidence-grounded role alignment, 5-year career progression & 260+ industry career taxonomy
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-bold px-3.5 py-2 rounded-xl bg-amber-50 text-amber-900 border border-amber-200 shadow-sm">
          <Sparkles className="w-4 h-4 mr-1 text-amber-700" />
          Gemini AI Multi-Dimensional Reasoning
        </div>
      </div>

      {/* Primary View Switcher */}
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-200 pb-3">
        <button
          onClick={() => setActiveTab('synthesis')}
          className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
            activeTab === 'synthesis'
              ? 'bg-navy-950 text-white shadow-sm'
              : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
          }`}
        >
          <Sparkles className="w-4 h-4 text-amber-400" />
          AI Synthesis & 5-Year Trajectory
        </button>

        <button
          onClick={() => setActiveTab('explorer')}
          className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
            activeTab === 'explorer'
              ? 'bg-navy-950 text-white shadow-sm'
              : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
          }`}
        >
          <Compass className="w-4 h-4 text-amber-400" />
          250+ Industry Roles Explorer
          <span className="px-1.5 py-0.2 bg-amber-400 text-navy-950 rounded-full text-[10px] font-black">
            {allRoles.length > 0 ? allRoles.length : '260+'}
          </span>
        </button>
      </div>

      {/* TAB 1: AI SYNTHESIS & 5-YEAR TRAJECTORY */}
      {activeTab === 'synthesis' && (
        <>
          {loading ? (
            <div className="flex justify-center py-20">
              <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
            </div>
          ) : careerIntel ? (
            <div className="space-y-6">
              {/* Primary Career Domains Grid */}
              <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-black text-slate-900">Primary Career Domain Alignment</h3>
                  <span className="text-[11px] text-slate-500 font-medium">Algorithmic domain suitability</span>
                </div>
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
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-black text-slate-900">Recommended Target Job Roles & Bridging Requirements</h3>
                  <button
                    onClick={() => setActiveTab('explorer')}
                    className="text-xs font-bold text-amber-600 hover:text-amber-700 flex items-center gap-1"
                  >
                    Explore all 260+ Roles <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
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
                      <p className="text-xs text-slate-600 leading-relaxed font-medium">
                        {trajectory.year_1_2 || trajectory.years_1_2 || 'Master core foundations, tooling, and collaborative software delivery.'}
                      </p>
                    </div>
                    <div className="p-5 rounded-xl bg-slate-50 border border-slate-200">
                      <span className="text-xs font-black text-blue-700 block mb-1">Years 3–4: Acceleration</span>
                      <p className="text-xs text-slate-600 leading-relaxed font-medium">
                        {trajectory.year_3_4 || trajectory.years_3_4 || 'Lead complex feature architectures, optimization, and cross-team integrations.'}
                      </p>
                    </div>
                    <div className="p-5 rounded-xl bg-slate-50 border border-slate-200">
                      <span className="text-xs font-black text-emerald-700 block mb-1">Years 5+: Leadership</span>
                      <p className="text-xs text-slate-600 leading-relaxed font-medium">
                        {trajectory.year_5_plus || trajectory.years_5_plus || 'Drive technical strategy, high-scale architecture, and engineering mentorship.'}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="p-12 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
              <Compass className="w-12 h-12 text-slate-300 mx-auto mb-3" />
              <h3 className="font-bold text-slate-800">No Career Synthesis Generated Yet</h3>
              <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                Once the college publishes your multi-dimensional evaluation report, detailed AI recommendations and trajectory will appear here.
              </p>
            </div>
          )}
        </>
      )}

      {/* TAB 2: 250+ INDUSTRY ROLES EXPLORER */}
      {activeTab === 'explorer' && (
        <div className="space-y-6">
          {/* Controls Bar */}
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              {/* Search */}
              <div className="relative flex-1 max-w-md">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search 260+ roles by title, domain, or skill (e.g. Python, Cloud, SRE)..."
                  value={roleSearch}
                  onChange={(e) => setRoleSearch(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                />
                {roleSearch && (
                  <button
                    onClick={() => setRoleSearch('')}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              {/* Filters & Sort */}
              <div className="flex flex-wrap items-center gap-2">
                {/* Alignment Filter */}
                <select
                  value={alignmentFilter}
                  onChange={(e) => setAlignmentFilter(e.target.value)}
                  className="py-2 px-3 text-xs font-semibold rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                >
                  <option value="All">All Alignment Tiers</option>
                  <option value="Strong">Strong Alignment (&ge; 75%)</option>
                  <option value="Moderate">Moderate Alignment (60–74%)</option>
                  <option value="Developing">Developing (&lt; 60%)</option>
                </select>

                {/* Sort dropdown */}
                <select
                  value={sortBy}
                  onChange={(e: any) => setSortBy(e.target.value)}
                  className="py-2 px-3 text-xs font-semibold rounded-xl border border-slate-200 bg-white focus:outline-none focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500"
                >
                  <option value="alignment_desc">Sort: Highest Fit First</option>
                  <option value="title_asc">Sort: Role Title (A-Z)</option>
                  <option value="domain_asc">Sort: Domain (A-Z)</option>
                </select>
              </div>
            </div>

            {/* Domain Filter Chips */}
            <div className="flex items-center gap-1.5 overflow-x-auto pb-1 pt-1 text-xs">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider shrink-0 mr-1">
                Domain:
              </span>
              {availableDomains.map((dom) => (
                <button
                  key={dom}
                  onClick={() => setSelectedDomain(dom)}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold whitespace-nowrap transition-colors ${
                    selectedDomain === dom
                      ? 'bg-amber-400 text-navy-950 font-bold shadow-xs'
                      : 'bg-slate-100 hover:bg-slate-200 text-slate-700'
                  }`}
                >
                  {dom}
                </button>
              ))}
            </div>

            {/* Counter */}
            <div className="text-[11px] text-slate-500 font-medium pt-1 border-t border-slate-100 flex items-center justify-between">
              <span>
                Showing <b>{filteredRoles.length}</b> of <b>{allRoles.length}</b> verified career roles in catalog
              </span>
              {selectedDomain !== 'All' && (
                <button
                  onClick={() => setSelectedDomain('All')}
                  className="text-amber-700 hover:underline font-bold"
                >
                  Reset domain filter
                </button>
              )}
            </div>
          </div>

          {/* Roles Grid */}
          {loadingRoles ? (
            <div className="p-16 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
              <Loader2 className="w-8 h-8 text-amber-500 animate-spin mx-auto mb-2" />
              Evaluating personalized alignment across 260+ career profiles...
            </div>
          ) : filteredRoles.length === 0 ? (
            <div className="p-12 text-center text-slate-500 bg-white rounded-2xl border border-slate-200">
              <Compass className="w-10 h-10 text-slate-300 mx-auto mb-2" />
              <h4 className="font-bold text-slate-800">No career roles match your current filters</h4>
              <p className="text-xs text-slate-400 mt-1">Try clearing your search query or selecting 'All Domains'.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {filteredRoles.map((role: any, idx: number) => {
                const alignScore = role.alignment_percentage || 50;
                const badgeColor =
                  alignScore >= 75
                    ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                    : alignScore >= 60
                    ? 'bg-amber-100 text-amber-900 border-amber-300'
                    : 'bg-slate-100 text-slate-700 border-slate-200';

                return (
                  <div
                    key={role.id || role.role_code || idx}
                    className="p-5 rounded-2xl bg-white border border-slate-200 shadow-xs hover:shadow-md transition-shadow flex flex-col justify-between space-y-4"
                  >
                    <div>
                      {/* Top Badges */}
                      <div className="flex items-start justify-between gap-2 mb-2">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-slate-100 text-slate-600">
                          {role.domain}
                        </span>
                        <span
                          className={`px-2 py-0.5 rounded text-[11px] font-mono font-black border ${badgeColor}`}
                        >
                          {alignScore}% Match
                        </span>
                      </div>

                      {/* Title & Code */}
                      <h4 className="text-base font-bold text-slate-900">{role.title}</h4>
                      <span className="text-[10px] font-mono text-slate-400 block mb-2">{role.role_code}</span>

                      {/* Alignment Progress Bar */}
                      <div className="w-full bg-slate-100 h-1.5 rounded-full overflow-hidden mb-3">
                        <div
                          className={`h-full rounded-full ${
                            alignScore >= 75 ? 'bg-emerald-500' : alignScore >= 60 ? 'bg-amber-500' : 'bg-slate-400'
                          }`}
                          style={{ width: `${alignScore}%` }}
                        />
                      </div>

                      {/* Alignment Reason */}
                      {role.reason && (
                        <p className="text-xs text-slate-600 leading-relaxed line-clamp-3 mb-3">
                          {role.reason}
                        </p>
                      )}

                      {/* Required Skills Chips */}
                      {role.required_skills && role.required_skills.length > 0 && (
                        <div className="space-y-1">
                          <span className="text-[10px] font-bold uppercase text-slate-400 block">Core Skills</span>
                          <div className="flex flex-wrap gap-1">
                            {role.required_skills.slice(0, 4).map((sk: string, si: number) => (
                              <span
                                key={si}
                                className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-700 text-[10px] font-semibold"
                              >
                                {sk}
                              </span>
                            ))}
                            {role.required_skills.length > 4 && (
                              <span className="text-[10px] text-slate-400 font-semibold self-center">
                                +{role.required_skills.length - 4} more
                              </span>
                            )}
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Action button */}
                    <button
                      onClick={() => setSelectedRoleModal(role)}
                      className="w-full py-2 px-3 rounded-xl bg-slate-50 hover:bg-amber-50 hover:text-amber-950 text-slate-700 border border-slate-200 text-xs font-bold transition-colors flex items-center justify-center gap-1.5"
                    >
                      <Briefcase className="w-3.5 h-3.5" />
                      View Full Role Profile
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ROLE DETAILS MODAL */}
      {selectedRoleModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full border border-slate-200 shadow-2xl overflow-hidden max-h-[90vh] flex flex-col animate-in fade-in zoom-in-95 duration-150">
            {/* Modal Header */}
            <div className="px-6 py-5 bg-navy-950 text-white flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-0.5 rounded text-[10px] font-black uppercase tracking-wider bg-amber-400 text-navy-950">
                    {selectedRoleModal.domain}
                  </span>
                  <span className="text-xs font-mono text-slate-300">{selectedRoleModal.role_code}</span>
                </div>
                <h3 className="text-lg font-black text-white mt-1">{selectedRoleModal.title}</h3>
              </div>
              <button
                onClick={() => setSelectedRoleModal(null)}
                className="p-1 text-slate-400 hover:text-white rounded-lg transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto space-y-5 text-xs text-slate-700">
              {/* Alignment Banner */}
              <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold text-amber-800 uppercase block">Your Diagnostic Fit</span>
                  <p className="text-xs text-amber-950 font-bold mt-0.5">
                    {selectedRoleModal.alignment_level || 'Evaluated'}
                  </p>
                  {selectedRoleModal.reason && (
                    <p className="text-[11px] text-amber-900 mt-1">{selectedRoleModal.reason}</p>
                  )}
                </div>
                <div className="text-2xl font-black font-mono text-amber-800 pl-4 shrink-0">
                  {selectedRoleModal.alignment_percentage || 50}%
                </div>
              </div>

              {/* Description */}
              {selectedRoleModal.description && (
                <div>
                  <h4 className="font-bold text-slate-900 uppercase text-[11px] tracking-wider mb-1">Role Mission</h4>
                  <p className="text-slate-600 leading-relaxed">{selectedRoleModal.description}</p>
                </div>
              )}

              {/* Required Skills */}
              {selectedRoleModal.required_skills && selectedRoleModal.required_skills.length > 0 && (
                <div>
                  <h4 className="font-bold text-slate-900 uppercase text-[11px] tracking-wider mb-2">
                    Core Prerequisites & Required Skills
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedRoleModal.required_skills.map((sk: string, i: number) => (
                      <span key={i} className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-800 font-semibold">
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Preferred Skills */}
              {selectedRoleModal.preferred_skills && selectedRoleModal.preferred_skills.length > 0 && (
                <div>
                  <h4 className="font-bold text-slate-900 uppercase text-[11px] tracking-wider mb-2">
                    Preferred High-Value Skills
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedRoleModal.preferred_skills.map((sk: string, i: number) => (
                      <span key={i} className="px-2.5 py-1 rounded-lg bg-blue-50 text-blue-800 font-semibold border border-blue-200">
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Psychometric Traits */}
              {selectedRoleModal.psychometric_traits && selectedRoleModal.psychometric_traits.length > 0 && (
                <div>
                  <h4 className="font-bold text-slate-900 uppercase text-[11px] tracking-wider mb-2">
                    Aligned Behavioural & Psychometric Attributes
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedRoleModal.psychometric_traits.map((tr: string, i: number) => (
                      <span key={i} className="px-2.5 py-1 rounded-lg bg-purple-50 text-purple-800 font-semibold border border-purple-200">
                        {tr}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Education & Related Roles */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-slate-100 text-[11px]">
                {selectedRoleModal.education_relevance && (
                  <div>
                    <span className="font-bold text-slate-500 uppercase block mb-1">Recommended Education</span>
                    <p className="text-slate-800 font-medium">{selectedRoleModal.education_relevance}</p>
                  </div>
                )}
                {selectedRoleModal.related_roles && selectedRoleModal.related_roles.length > 0 && (
                  <div>
                    <span className="font-bold text-slate-500 uppercase block mb-1">Alternative Lateral Roles</span>
                    <p className="text-slate-800 font-medium">{selectedRoleModal.related_roles.join(', ')}</p>
                  </div>
                )}
              </div>
            </div>

            {/* Modal Footer */}
            <div className="px-6 py-4 bg-slate-50 border-t border-slate-200 flex justify-end">
              <button
                onClick={() => setSelectedRoleModal(null)}
                className="px-4 py-2 bg-navy-950 text-white rounded-xl text-xs font-bold hover:bg-navy-900 transition-colors"
              >
                Close Profile
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
