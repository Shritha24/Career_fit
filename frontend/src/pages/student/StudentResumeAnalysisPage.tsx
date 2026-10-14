import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import {
  FileSearch,
  UploadCloud,
  FileText,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  TrendingUp,
  Award,
  Layers,
  Code2,
  BookOpen,
  Loader2
} from 'lucide-react';

export const StudentResumeAnalysisPage: React.FC = () => {
  const { user } = useAuth();
  const [file, setFile] = useState<File | null>(null);
  const [targetRole, setTargetRole] = useState('Software Developer');
  const [customRole, setCustomRole] = useState('');
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [resumeUploaded, setResumeUploaded] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<any | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const predefinedRoles = [
    'Software Developer',
    'Data Analyst',
    'Data Scientist',
    'Cybersecurity Analyst',
    'Cloud Engineer',
    'Full Stack Engineer',
    'DevOps Associate'
  ];

  useEffect(() => {
    if (user?.student_id) {
      fetchLatestAnalysis(user.student_id);
    }
  }, [user]);

  const fetchLatestAnalysis = async (studentId: number) => {
    try {
      const res = await api.get(`/students/${studentId}/dashboard`);
      if (res.data.success) {
        setResumeUploaded(res.data.data.has_uploaded_resume);
        if (res.data.data.resume_analysis) {
          setAnalysisResult(res.data.data.resume_analysis.analysis_data);
          setTargetRole(res.data.data.resume_analysis.target_role);
        }
      }
    } catch (err) {
      console.error('Failed to load resume analysis history:', err);
    }
  };

  const handleUploadResume = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !user?.student_id) return;
    setUploading(true);
    setErrorMessage(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('student_id', String(user.student_id));

    try {
      const res = await api.post('/resumes/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      if (res.data.success) {
        setResumeUploaded(true);
        // Automatically trigger analysis for target role
        handleRunAnalysis();
      }
    } catch (err: any) {
      setErrorMessage(err.response?.data?.message || 'Failed to upload and parse resume');
    } finally {
      setUploading(false);
    }
  };

  const handleRunAnalysis = async () => {
    if (!user?.student_id) return;
    setAnalyzing(true);
    setErrorMessage(null);

    const effectiveRole = customRole.trim() || targetRole;

    const formData = new FormData();
    formData.append('student_id', String(user.student_id));
    formData.append('target_role', effectiveRole);

    try {
      const res = await api.post('/resumes/analyze', formData);
      if (res.data.success) {
        setAnalysisResult(res.data.data.analysis_data);
      }
    } catch (err: any) {
      setErrorMessage(err.response?.data?.message || 'Failed to run role analysis');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              ATS Diagnostics
            </span>
            <span className="text-xs font-semibold text-slate-500">Resume & Job Fit Matching</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">ATS Resume vs Target Job Role Matching</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Upload your resume (PDF/DOCX) and compare against target hiring benchmarks for skill and keyword gaps
          </p>
        </div>

        <div className="flex items-center space-x-2 text-xs font-bold px-3.5 py-2 rounded-xl bg-amber-50 text-amber-900 border border-amber-200 shadow-sm">
          <FileSearch className="w-4 h-4 mr-1 text-amber-700" />
          ATS Diagnostic Engine Active
        </div>
      </div>

      {errorMessage && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium flex items-start">
          <AlertCircle className="w-4 h-4 mr-2 shrink-0 mt-0.5 text-rose-600" />
          <span>{errorMessage}</span>
        </div>
      )}

      {/* Upload and Target Role Selector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Upload Form */}
        <div className="lg:col-span-1 p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-5">
          <h3 className="text-sm font-black text-slate-900">1. Select Target Job Role</h3>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase">Predefined Roles</label>
            <select
              value={targetRole}
              onChange={(e) => {
                setTargetRole(e.target.value);
                setCustomRole('');
              }}
              className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs font-bold text-slate-800 outline-none focus:border-amber-500"
            >
              {predefinedRoles.map((r) => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 mb-1.5 uppercase">Or Enter Custom Role</label>
            <input
              type="text"
              value={customRole}
              onChange={(e) => setCustomRole(e.target.value)}
              placeholder="e.g. AI Prompt Engineer"
              className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
            />
          </div>

          <div className="pt-4 border-t border-slate-100">
            <h3 className="text-sm font-black text-slate-900 mb-3">2. Upload Resume (PDF / DOCX)</h3>

            <form onSubmit={handleUploadResume} className="space-y-4">
              <div className="p-4 border-2 border-dashed border-slate-300 hover:border-amber-400 rounded-xl text-center bg-slate-50 transition-colors">
                <FileText className="w-8 h-8 text-amber-600 mx-auto mb-2" />
                <p className="text-xs text-slate-800 font-bold truncate">
                  {file ? file.name : 'Choose PDF or DOCX resume'}
                </p>
                <input
                  type="file"
                  accept=".pdf, .docx, .doc"
                  onChange={(e) => {
                    if (e.target.files?.[0]) setFile(e.target.files[0]);
                  }}
                  id="resume-file"
                  className="hidden"
                />
                <label
                  htmlFor="resume-file"
                  className="mt-3 inline-block px-3.5 py-1.5 bg-slate-900 hover:bg-slate-800 text-xs font-bold text-white rounded-lg cursor-pointer transition-colors shadow-sm"
                >
                  Browse File
                </label>
              </div>

              <button
                type="submit"
                disabled={!file || uploading}
                className="w-full py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 transition-all flex items-center justify-center disabled:opacity-50"
              >
                {uploading ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Extracting & Analyzing...
                  </>
                ) : (
                  'Upload & Analyze Resume'
                )}
              </button>
            </form>

            {resumeUploaded && !file && (
              <button
                type="button"
                onClick={handleRunAnalysis}
                disabled={analyzing}
                className="w-full mt-2 py-2.5 bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold text-xs rounded-xl border border-slate-300 transition-all flex items-center justify-center disabled:opacity-50"
              >
                {analyzing ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Analyzing Target Role...
                  </>
                ) : (
                  `Re-Analyze for '${customRole.trim() || targetRole}'`
                )}
              </button>
            )}
          </div>
        </div>

        {/* Analysis Results Display */}
        <div className="lg:col-span-2 space-y-6">
          {analyzing ? (
            <div className="p-16 rounded-2xl bg-white border border-slate-200 shadow-sm text-center space-y-3">
              <Loader2 className="w-10 h-10 text-amber-500 animate-spin mx-auto" />
              <h3 className="text-base font-black text-slate-900">Running ATS & Skill Benchmark Analysis...</h3>
              <p className="text-xs text-slate-500">Comparing extracted keywords and experience against hiring rubrics.</p>
            </div>
          ) : analysisResult ? (
            <div className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm space-y-6">
              {/* Match Score Header */}
              <div className="flex items-center justify-between pb-4 border-b border-slate-100">
                <div>
                  <span className="text-[10px] font-bold text-slate-500 uppercase">Target Role Benchmark</span>
                  <h2 className="text-xl font-black text-slate-900 mt-0.5">{analysisResult.target_role}</h2>
                </div>
                <div className="text-right">
                  <div className="text-2xl font-black text-amber-800 font-mono">{analysisResult.match_score}%</div>
                  <span className="text-[10px] font-black bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded border border-emerald-300">{analysisResult.match_level}</span>
                </div>
              </div>

              {/* Executive Summary */}
              <p className="text-xs text-slate-700 leading-relaxed italic bg-slate-50 p-4 rounded-xl border border-slate-200">
                "{analysisResult.executive_summary}"
              </p>

              {/* Skills Comparison */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="flex items-center space-x-1.5 text-xs font-bold text-emerald-800">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span>Present Skills Detected</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {analysisResult.present_skills?.map((sk: string, i: number) => (
                      <span key={i} className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 border border-emerald-300 text-[11px] font-bold">
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-2">
                  <div className="flex items-center space-x-1.5 text-xs font-bold text-rose-800">
                    <AlertCircle className="w-4 h-4 text-rose-600" />
                    <span>Critical Missing Skills</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {analysisResult.missing_skills?.map((sk: string, i: number) => (
                      <span key={i} className="px-2 py-0.5 rounded bg-rose-100 text-rose-800 border border-rose-300 text-[11px] font-bold">
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Missing Keywords & ATS Improvements */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 space-y-3">
                <span className="text-xs font-black text-amber-900 uppercase tracking-wider block">
                  Missing ATS Keywords for {analysisResult.target_role}
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {analysisResult.missing_keywords?.map((kw: string, i: number) => (
                    <span key={i} className="px-2.5 py-0.5 rounded bg-amber-100 text-amber-900 border border-amber-300 text-[11px] font-mono font-bold">
                      + {kw}
                    </span>
                  ))}
                </div>

                <div className="pt-2 border-t border-slate-200">
                  <span className="text-[11px] font-bold text-slate-800 block mb-1">Resume Bullet Point Optimizations:</span>
                  <ul className="space-y-1 text-xs text-slate-600 list-disc list-inside">
                    {analysisResult.resume_improvements?.map((imp: string, i: number) => (
                      <li key={i}>{imp}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Recommended Capstone Projects */}
              {analysisResult.recommended_projects && (
                <div className="space-y-3">
                  <span className="text-xs font-black text-slate-900 uppercase tracking-wider block">
                    Recommended Portfolio Projects to Bridge Gap
                  </span>
                  <div className="space-y-2">
                    {analysisResult.recommended_projects.map((proj: any, idx: number) => (
                      <div key={idx} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs">
                        <h4 className="font-bold text-amber-900 mb-1">{proj.title}</h4>
                        <p className="text-slate-600">{proj.description}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {/* AI Provenance & Verification */}
              {analysisResult.provenance && (
                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500 pt-3 border-t border-slate-100">
                  <div className="flex items-center space-x-2">
                    <Sparkles className="w-3.5 h-3.5 text-amber-500" />
                    <span>Engine: <b className="text-slate-700 capitalize">{analysisResult.provenance.provider}</b> ({analysisResult.provenance.model})</span>
                    {analysisResult.provenance.fallback_used && (
                      <span className="text-amber-700 font-semibold bg-amber-50 px-2 py-0.5 rounded border border-amber-200">Secondary Fallback Triggered</span>
                    )}
                  </div>
                  {analysisResult.provenance.latency_ms > 0 && (
                    <span className="text-slate-400 font-mono">Response Time: {analysisResult.provenance.latency_ms}ms</span>
                  )}
                </div>
              )}
            </div>
          ) : (
            <div className="p-12 rounded-2xl bg-white border border-slate-200 shadow-sm text-center space-y-3">
              <FileSearch className="w-12 h-12 text-slate-300 mx-auto" />
              <h3 className="text-base font-bold text-slate-900">No Resume Analysis Yet</h3>
              <p className="text-xs text-slate-500">Upload your PDF/DOCX resume on the left panel to begin instant ATS matching.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
