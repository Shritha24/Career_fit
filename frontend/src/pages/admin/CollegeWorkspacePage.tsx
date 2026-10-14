import React, { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import api from '../../services/api';
import {
  Building2, Plus, Users, Calendar, ArrowLeft,
  Layers, CheckCircle2, AlertCircle, FileText, ChevronRight,
  TrendingUp, Download, Loader2, Sparkles, Send, Trash2,
  KeyRound, Edit, ShieldCheck, Copy, Check, Lock, RefreshCw, XCircle
} from 'lucide-react';
import { extractBatchList } from '../../utils/batchUtils';

export const CollegeWorkspacePage: React.FC = () => {
  const { collegeId } = useParams<{ collegeId: string }>();
  const navigate = useNavigate();

  const [collegeData, setCollegeData] = useState<any>(null);
  const [batches, setBatches] = useState<any[]>([]);
  const [students, setStudents] = useState<any[]>([]);
  const [tpoData, setTpoData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [loadingTpo, setLoadingTpo] = useState(false);
  const [activeTab, setActiveTab] = useState<'batches' | 'students' | 'tpo'>('batches');

  // Create Batch Modal State
  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [batchCode, setBatchCode] = useState('');
  const [batchName, setBatchName] = useState('Comprehensive Technical + Verbal + Aptitude Examination');
  const [assessmentDate, setAssessmentDate] = useState(new Date().toISOString().split('T')[0]);
  const [assessmentTypes, setAssessmentTypes] = useState<string[]>(['Technical', 'Verbal', 'Aptitude']);
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  // Edit TPO Modal State
  const [editTpoModalOpen, setEditTpoModalOpen] = useState(false);
  const [editTpoForm, setEditTpoForm] = useState({
    tpo_name: '',
    tpo_email: '',
    tpo_phone: '',
    tpo_username: ''
  });
  const [savingTpo, setSavingTpo] = useState(false);
  const [editTpoError, setEditTpoError] = useState<string | null>(null);

  // Reset Password Dialog State
  const [resetModalOpen, setResetModalOpen] = useState(false);
  const [tempPasswordData, setTempPasswordData] = useState<any>(null);
  const [resettingPassword, setResettingPassword] = useState(false);
  const [copied, setCopied] = useState(false);

  // Notification Banner
  const [bannerMsg, setBannerMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [pageError, setPageError] = useState<string | null>(null);
  const [studentError, setStudentError] = useState<string | null>(null);

  useEffect(() => {
    if (collegeId) {
      fetchCollegeWorkspaceData();
    }
  }, [collegeId]);

  const fetchCollegeWorkspaceData = async () => {
    setLoading(true);
    setPageError(null);
    setStudentError(null);

    // 1. Fetch batches and college details
    try {
      const batchRes = await api.get(`/colleges/${collegeId}/batches`);
      if (batchRes.data.success) {
        setCollegeData(batchRes.data.data?.college || null);
        setBatches(extractBatchList(batchRes.data.data));
      }
    } catch (err: any) {
      console.error('Failed to load college batches:', err);
      setPageError(err.response?.data?.message || err.response?.data?.detail || 'Failed to load college workspace details.');
    }

    // 2. Fetch students for this college
    try {
      const studentRes = await api.get(`/colleges/${collegeId}/students`);
      if (studentRes.data.success) {
        const raw = studentRes.data.data;
        const stuList = Array.isArray(raw)
          ? raw
          : (raw?.students || raw?.items || []);
        setStudents(stuList);
      }
    } catch (err: any) {
      console.error('Failed to load college students:', err);
      setStudentError('Student roster is currently unavailable.');
    }

    // 3. Fetch TPO details
    await fetchTpoDetails();

    setLoading(false);
  };

  const fetchTpoDetails = async () => {
    setLoadingTpo(true);
    try {
      const tpoRes = await api.get(`/colleges/${collegeId}/tpo`);
      if (tpoRes.data.success) {
        setTpoData(tpoRes.data.data);
        setEditTpoForm({
          tpo_name: tpoRes.data.data.tpo_name || '',
          tpo_email: tpoRes.data.data.tpo_email || '',
          tpo_phone: tpoRes.data.data.tpo_phone || '',
          tpo_username: tpoRes.data.data.tpo_username || ''
        });
      }
    } catch (err) {
      console.error('Failed to load TPO data:', err);
    } finally {
      setLoadingTpo(false);
    }
  };

  const handleCreateBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setSubmitting(true);

    try {
      const payload = {
        batch_code: batchCode.toUpperCase().trim(),
        name: batchName.trim(),
        assessment_date: assessmentDate,
        assessment_types: assessmentTypes
      };

      const res = await api.post(`/colleges/${collegeId}/batches`, payload);
      if (res.data.success) {
        setCreateModalOpen(false);
        setBatchCode('');
        fetchCollegeWorkspaceData();
        navigate(`/admin/colleges/${collegeId}/batches/${res.data.data.id}`);
      }
    } catch (err: any) {
      setFormError(err.response?.data?.message || err.response?.data?.detail || 'Failed to create assessment batch');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteBatch = async (batchId: number, code: string) => {
    if (!window.confirm(`Are you sure you want to delete batch ${code}? This will remove all associated responses and reports.`)) {
      return;
    }

    try {
      const res = await api.delete(`/batches/${batchId}`);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: `Batch ${code} deleted successfully.` });
        fetchCollegeWorkspaceData();
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || 'Failed to delete batch' });
    }
  };

  const handleSaveTpo = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingTpo(true);
    setEditTpoError(null);

    try {
      const res = await api.put(`/colleges/${collegeId}/tpo`, editTpoForm);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: 'TPO details updated successfully.' });
        setEditTpoModalOpen(false);
        fetchTpoDetails();
      }
    } catch (err: any) {
      setEditTpoError(err.response?.data?.message || err.response?.data?.detail || 'Failed to update TPO details');
    } finally {
      setSavingTpo(false);
    }
  };

  const handleResetTpoPassword = async () => {
    if (!window.confirm('Are you sure you want to reset this TPO password? A new temporary password will be generated.')) {
      return;
    }

    setResettingPassword(true);
    setCopied(false);

    try {
      const res = await api.post(`/colleges/${collegeId}/tpo/reset-password`, {});
      if (res.data.success) {
        setTempPasswordData(res.data.data);
        setResetModalOpen(true);
        fetchTpoDetails();
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to reset password' });
    } finally {
      setResettingPassword(false);
    }
  };

  const handleToggleTpoStatus = async () => {
    try {
      const res = await api.post(`/colleges/${collegeId}/tpo/toggle-status`, {});
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: res.data.message });
        fetchTpoDetails();
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || 'Failed to toggle status' });
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'PUBLISHED':
        return <span className="px-2.5 py-1 bg-emerald-100 text-emerald-800 text-xs font-bold rounded-full flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" /> Published</span>;
      case 'APPROVED':
        return <span className="px-2.5 py-1 bg-blue-100 text-blue-800 text-xs font-bold rounded-full flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" /> Approved</span>;
      case 'REPORTS_GENERATED':
        return <span className="px-2.5 py-1 bg-amber-100 text-amber-800 text-xs font-bold rounded-full flex items-center gap-1"><FileText className="w-3.5 h-3.5" /> Reports Ready</span>;
      case 'AI_ANALYZED':
        return <span className="px-2.5 py-1 bg-purple-100 text-purple-800 text-xs font-bold rounded-full flex items-center gap-1"><Sparkles className="w-3.5 h-3.5" /> AI Analyzed</span>;
      case 'EVALUATED':
        return <span className="px-2.5 py-1 bg-indigo-100 text-indigo-800 text-xs font-bold rounded-full flex items-center gap-1"><TrendingUp className="w-3.5 h-3.5" /> Evaluated</span>;
      case 'DATA_UPLOADED':
        return <span className="px-2.5 py-1 bg-sky-100 text-sky-800 text-xs font-bold rounded-full flex items-center gap-1"><Layers className="w-3.5 h-3.5" /> Data Uploaded</span>;
      default:
        return <span className="px-2.5 py-1 bg-slate-100 text-slate-700 text-xs font-bold rounded-full">Draft Setup</span>;
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[500px] space-y-4">
        <Loader2 className="w-10 h-10 animate-spin text-amber-500" />
        <p className="text-slate-600 font-medium">Loading College Workspace...</p>
      </div>
    );
  }

  if (pageError && !collegeData) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] space-y-4 text-center p-8 bg-white rounded-2xl border border-slate-200 shadow-sm">
        <AlertCircle className="w-12 h-12 text-red-500" />
        <h2 className="text-xl font-bold text-slate-900">Failed to Load College Workspace</h2>
        <p className="text-sm text-slate-600 max-w-md">{pageError}</p>
        <div className="flex gap-3 pt-2">
          <Link
            to="/admin/colleges"
            className="px-4 py-2 bg-slate-100 text-slate-700 text-xs font-bold rounded-xl hover:bg-slate-200 transition-all"
          >
            Back to Colleges
          </Link>
          <button
            onClick={fetchCollegeWorkspaceData}
            className="px-4 py-2 bg-slate-900 text-white text-xs font-bold rounded-xl hover:bg-slate-800 transition-all"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Breadcrumb Navigation */}
      <div className="flex items-center space-x-2 text-sm text-slate-600">
        <Link to="/admin/colleges" className="hover:text-slate-900 flex items-center gap-1 font-medium transition-colors">
          <ArrowLeft className="w-4 h-4" /> All Colleges
        </Link>
        <ChevronRight className="w-4 h-4 text-slate-400" />
        <span className="font-bold text-slate-900">{collegeData?.name} ({collegeData?.code})</span>
      </div>

      {/* Global Notification Banner */}
      {bannerMsg && (
        <div className={`p-4 rounded-xl border flex items-center justify-between shadow-sm ${
          bannerMsg.type === 'success' ? 'bg-emerald-50 border-emerald-200 text-emerald-900' : 'bg-red-50 border-red-200 text-red-900'
        }`}>
          <div className="flex items-center gap-2 text-sm font-semibold">
            {bannerMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" /> : <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />}
            <span>{bannerMsg.text}</span>
          </div>
          <button onClick={() => setBannerMsg(null)} className="text-slate-400 hover:text-slate-600 text-sm font-bold">×</button>
        </div>
      )}

      {/* College Hero Header Banner */}
      <div className="bg-slate-950 text-white rounded-2xl p-6 sm:p-8 shadow-xl border border-slate-800 relative overflow-hidden">
        <div className="absolute right-0 top-0 w-96 h-96 bg-gradient-to-bl from-amber-400/10 to-transparent rounded-full blur-3xl pointer-events-none" />
        
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 relative z-10">
          <div className="space-y-3">
            <div className="flex items-center space-x-3">
              <span className="px-3 py-1 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
                Active College Workspace
              </span>
              <span className="px-3 py-1 bg-slate-800 text-amber-300 font-mono text-xs rounded border border-slate-700">
                {collegeData?.code}
              </span>
              <span className="text-xs text-slate-400">
                AY {collegeData?.academic_year}
              </span>
            </div>

            <h1 className="text-2xl sm:text-3xl font-black tracking-tight text-white">
              {collegeData?.name}
            </h1>

            <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
              <div className="flex items-center gap-1.5">
                <Users className="w-4 h-4 text-amber-400" />
                <span>TPO: <strong>{collegeData?.tpo_name || 'Assigned Lead'}</strong> ({collegeData?.tpo_email})</span>
              </div>
              <div className="flex items-center gap-1.5">
                <Calendar className="w-4 h-4 text-amber-400" />
                <span>Enrolled Students: <strong>{students.length}</strong></span>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={() => setCreateModalOpen(true)}
              className="px-5 py-3 bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold rounded-xl shadow-lg transition-all flex items-center space-x-2 text-sm"
            >
              <Plus className="w-4 h-4" />
              <span>+ Create Assessment Batch</span>
            </button>
          </div>
        </div>

        {/* Quick Stats Grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-8 pt-6 border-t border-slate-800">
          <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Total Batches</p>
            <p className="text-2xl font-black text-amber-400 mt-1">{batches.length}</p>
          </div>
          <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Enrolled Students</p>
            <p className="text-2xl font-black text-white mt-1">{students.length}</p>
          </div>
          <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Reports Generated</p>
            <p className="text-2xl font-black text-emerald-400 mt-1">
              {batches.reduce((acc, b) => acc + (b.stats?.generated_reports || 0), 0)}
            </p>
          </div>
          <div className="bg-slate-900/80 p-4 rounded-xl border border-slate-800">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Published Batches</p>
            <p className="text-2xl font-black text-sky-400 mt-1">
              {batches.filter(b => b.is_published).length}
            </p>
          </div>
        </div>
      </div>

      {/* Navigation Tabs */}
      <div className="flex border-b border-slate-200">
        <button
          onClick={() => setActiveTab('batches')}
          className={`pb-4 px-6 font-bold text-sm border-b-2 transition-all flex items-center space-x-2 ${
            activeTab === 'batches'
              ? 'border-amber-500 text-slate-950 font-black'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Assessment Batches ({batches.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('students')}
          className={`pb-4 px-6 font-bold text-sm border-b-2 transition-all flex items-center space-x-2 ${
            activeTab === 'students'
              ? 'border-amber-500 text-slate-950 font-black'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>Student Roster ({students.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('tpo')}
          className={`pb-4 px-6 font-bold text-sm border-b-2 transition-all flex items-center space-x-2 ${
            activeTab === 'tpo'
              ? 'border-amber-500 text-slate-950 font-black'
              : 'border-transparent text-slate-500 hover:text-slate-800'
          }`}
        >
          <KeyRound className="w-4 h-4" />
          <span>TPO Account & Access</span>
        </button>
      </div>

      {/* Tab 1: Assessment Batches List */}
      {activeTab === 'batches' && (
        <div className="space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h2 className="text-lg font-black text-slate-900">College Assessment Batches</h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Each batch isolates exam question papers, answer keys, student responses, AI skill gap analysis, and certified PDF reports.
              </p>
            </div>
            <button
              onClick={() => setCreateModalOpen(true)}
              className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold rounded-lg text-xs flex items-center space-x-2 shadow-sm"
            >
              <Plus className="w-4 h-4 text-amber-400" />
              <span>+ New Assessment Batch</span>
            </button>
          </div>

          {batches.length === 0 ? (
            <div className="bg-white border-2 border-dashed border-slate-200 rounded-2xl p-12 text-center space-y-4">
              <div className="w-16 h-16 bg-amber-50 rounded-2xl flex items-center justify-center mx-auto text-amber-600">
                <Layers className="w-8 h-8" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">No Assessment Batches Created Yet</h3>
                <p className="text-xs text-slate-500 max-w-md mx-auto mt-1">
                  Create a new assessment batch to upload external test responses, verify questions, compute deterministic scores, and generate 6-page reports.
                </p>
              </div>
              <button
                onClick={() => setCreateModalOpen(true)}
                className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md transition-all"
              >
                + Create First Assessment Batch
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {batches.map((b) => (
                <div
                  key={b.id}
                  className="bg-white border border-slate-200 hover:border-amber-400 rounded-2xl p-6 shadow-sm hover:shadow-md transition-all flex flex-col justify-between"
                >
                  <div className="space-y-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="flex items-center space-x-2">
                          <span className="font-mono text-xs font-bold px-2 py-0.5 bg-slate-100 text-slate-800 rounded border border-slate-200">
                            {b.batch_code}
                          </span>
                          <span className="text-xs text-slate-400">
                            {b.assessment_date}
                          </span>
                        </div>
                        <h3 className="text-base font-black text-slate-900 mt-2">
                          {b.name}
                        </h3>
                      </div>
                      <div>
                        {getStatusBadge(b.status)}
                      </div>
                    </div>

                    <div className="grid grid-cols-4 gap-2 pt-2">
                      <div className={`p-2 rounded-lg text-center ${b.is_questions_verified ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-50 text-slate-400'}`}>
                        <p className="text-[10px] font-bold">1. Questions</p>
                        <p className="text-xs font-black">{b.is_questions_verified ? '✓ Verified' : 'Pending'}</p>
                      </div>
                      <div className={`p-2 rounded-lg text-center ${b.is_scored ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-50 text-slate-400'}`}>
                        <p className="text-[10px] font-bold">2. Evaluated</p>
                        <p className="text-xs font-black">{b.is_scored ? '✓ Scored' : 'Pending'}</p>
                      </div>
                      <div className={`p-2 rounded-lg text-center ${b.is_reports_generated ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-50 text-slate-400'}`}>
                        <p className="text-[10px] font-bold">3. Reports</p>
                        <p className="text-xs font-black">{b.is_reports_generated ? '✓ Ready' : 'Pending'}</p>
                      </div>
                      <div className={`p-2 rounded-lg text-center ${b.is_published ? 'bg-emerald-50 text-emerald-800' : 'bg-slate-50 text-slate-400'}`}>
                        <p className="text-[10px] font-bold">4. Published</p>
                        <p className="text-xs font-black">{b.is_published ? '✓ Live' : 'Draft'}</p>
                      </div>
                    </div>

                    <div className="flex items-center justify-between text-xs text-slate-600 bg-slate-50 p-3 rounded-xl">
                      <span>Evaluated: <strong>{b.stats?.evaluated_students || 0} / {b.stats?.total_students || 0}</strong> students</span>
                      <span>Mean Score: <strong className="text-amber-600">{b.stats?.mean_score || 0}%</strong></span>
                    </div>
                  </div>

                  <div className="pt-5 mt-4 border-t border-slate-100 flex items-center justify-between gap-3">
                    <button
                      onClick={() => handleDeleteBatch(b.id, b.batch_code)}
                      className="text-xs text-red-500 hover:text-red-700 p-2 rounded hover:bg-red-50 transition-colors"
                      title="Delete Batch"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>

                    <button
                      onClick={() => navigate(`/admin/colleges/${collegeId}/batches/${b.id}`)}
                      className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl flex items-center space-x-2 transition-all shadow-sm"
                    >
                      <span>Open Batch Workspace</span>
                      <ChevronRight className="w-4 h-4 text-amber-400" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Student Roster */}
      {activeTab === 'students' && (
        <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-black text-slate-900">Enrolled Students Roster</h2>
              <p className="text-xs text-slate-500">
                Verified student list for {collegeData?.name}. Response files will match against these USNs.
              </p>
            </div>
            <Link
              to="/admin/students"
              className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-900 font-bold text-xs rounded-xl"
            >
              Manage Students
            </Link>
          </div>

          {studentError ? (
            <div className="p-8 text-center bg-slate-50 border border-slate-200 rounded-xl space-y-3">
              <p className="text-xs text-slate-600">{studentError}</p>
              <button
                onClick={fetchCollegeWorkspaceData}
                className="px-3 py-1.5 bg-white border border-slate-300 text-slate-700 text-xs font-bold rounded-lg hover:bg-slate-100"
              >
                Retry Loading Students
              </button>
            </div>
          ) : students.length === 0 ? (
            <div className="p-8 text-center text-xs text-slate-500 bg-slate-50 rounded-xl">
              No enrolled students registered for this college yet. Use{' '}
              <Link to="/admin/students" className="font-bold text-amber-700 underline">
                Manage Students
              </Link>{' '}
              to upload student roster.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 text-slate-500 font-bold uppercase tracking-wider border-b border-slate-200">
                  <tr>
                    <th className="py-3 px-4">USN</th>
                    <th className="py-3 px-4">Student Name</th>
                    <th className="py-3 px-4">Department</th>
                    <th className="py-3 px-4">Semester</th>
                    <th className="py-3 px-4">Email</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {students.map((s) => (
                    <tr key={s.id} className="hover:bg-slate-50/80">
                      <td className="py-3 px-4 font-mono font-bold text-slate-900">{s.usn}</td>
                      <td className="py-3 px-4 font-bold text-slate-800">{s.name}</td>
                      <td className="py-3 px-4 text-slate-600">{s.department}</td>
                      <td className="py-3 px-4 text-slate-600">Sem {s.semester}</td>
                      <td className="py-3 px-4 text-slate-500">{s.email}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: TPO Account & Access Management */}
      {activeTab === 'tpo' && (
        <div className="space-y-6">
          <div className="bg-white border border-slate-200 rounded-2xl p-6 sm:p-8 shadow-sm space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-100">
              <div>
                <span className="px-2.5 py-0.5 bg-amber-100 text-amber-900 text-xs font-bold rounded uppercase tracking-wider">
                  TPO Account Management
                </span>
                <h2 className="text-xl font-black text-slate-900 mt-1">Training & Placement Officer Access</h2>
                <p className="text-xs text-slate-500 mt-0.5">Manage administrative credentials, account status, and password resets for this college.</p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => setEditTpoModalOpen(true)}
                  className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-900 font-bold text-xs rounded-xl inline-flex items-center gap-1.5 transition-colors"
                >
                  <Edit className="w-3.5 h-3.5" />
                  Edit TPO Profile
                </button>

                <button
                  onClick={handleResetTpoPassword}
                  disabled={resettingPassword}
                  className="px-4 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5 transition-all disabled:opacity-50"
                >
                  {resettingPassword ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <KeyRound className="w-3.5 h-3.5" />}
                  Reset Password
                </button>
              </div>
            </div>

            {loadingTpo ? (
              <div className="p-12 text-center text-slate-500">
                <Loader2 className="w-8 h-8 animate-spin mx-auto mb-2 text-amber-500" />
                Loading TPO Profile...
              </div>
            ) : tpoData ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">TPO Officer Name</span>
                  <p className="text-sm font-bold text-slate-900">{tpoData.tpo_name || 'N/A'}</p>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Official Email</span>
                  <p className="text-sm font-mono text-slate-900 font-semibold">{tpoData.tpo_email || 'N/A'}</p>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Contact Phone</span>
                  <p className="text-sm text-slate-900 font-medium">{tpoData.tpo_phone || 'N/A'}</p>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Login Username</span>
                  <p className="text-sm font-mono font-bold text-slate-900">{tpoData.tpo_username || 'N/A'}</p>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Account Status</span>
                  <div className="flex items-center justify-between">
                    <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                      tpoData.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'
                    }`}>
                      {tpoData.account_status}
                    </span>
                    <button
                      onClick={handleToggleTpoStatus}
                      className="text-xs text-slate-600 hover:text-slate-900 underline font-semibold"
                    >
                      {tpoData.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                  </div>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Password Status</span>
                  <p className="text-sm font-semibold text-slate-800">{tpoData.password_status}</p>
                  {tpoData.must_change_password && (
                    <span className="text-[11px] text-amber-700 font-bold">Change required upon next login</span>
                  )}
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Last Login</span>
                  <p className="text-xs text-slate-700 font-medium">{tpoData.last_login_at || 'Never'}</p>
                </div>

                <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-1">
                  <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">Password Changed At</span>
                  <p className="text-xs text-slate-700 font-medium">{tpoData.password_changed_at || 'Never'}</p>
                </div>
              </div>
            ) : (
              <div className="p-8 text-center text-xs text-slate-500">
                No TPO user record found for this college.
              </div>
            )}
          </div>
        </div>
      )}

      {/* MODAL: EDIT TPO PROFILE */}
      {editTpoModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="bg-white w-full max-w-md rounded-2xl shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h3 className="text-base font-black text-white">Edit TPO Profile</h3>
                <p className="text-xs text-slate-400">{collegeData?.name}</p>
              </div>
              <button
                onClick={() => setEditTpoModalOpen(false)}
                className="text-slate-400 hover:text-white font-bold"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveTpo} className="p-6 space-y-4">
              {editTpoError && (
                <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-xl flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{editTpoError}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Officer Full Name <span className="text-amber-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={editTpoForm.tpo_name}
                  onChange={(e) => setEditTpoForm({ ...editTpoForm, tpo_name: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Official Email Address <span className="text-amber-500">*</span>
                </label>
                <input
                  type="email"
                  required
                  value={editTpoForm.tpo_email}
                  onChange={(e) => setEditTpoForm({ ...editTpoForm, tpo_email: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Contact Phone Number
                </label>
                <input
                  type="text"
                  value={editTpoForm.tpo_phone}
                  onChange={(e) => setEditTpoForm({ ...editTpoForm, tpo_phone: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Login Username
                </label>
                <input
                  type="text"
                  value={editTpoForm.tpo_username}
                  onChange={(e) => setEditTpoForm({ ...editTpoForm, tpo_username: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none font-mono font-bold"
                />
              </div>

              <div className="pt-4 flex items-center justify-end space-x-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditTpoModalOpen(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-600 hover:text-slate-900"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingTpo}
                  className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md flex items-center space-x-2 disabled:opacity-50"
                >
                  {savingTpo ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                  <span>Save Changes</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: RESET PASSWORD ONE-TIME DISPLAY */}
      {resetModalOpen && tempPasswordData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="bg-white w-full max-w-md rounded-2xl shadow-2xl border border-slate-200 overflow-hidden p-6 space-y-4 animate-in fade-in zoom-in duration-150">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <div className="w-9 h-9 rounded-xl bg-amber-100 text-amber-800 flex items-center justify-center">
                  <KeyRound className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-bold text-slate-900 text-base">Temporary Password Generated</h3>
                  <p className="text-[11px] text-slate-500">For user: {tempPasswordData.username}</p>
                </div>
              </div>
              <button onClick={() => setResetModalOpen(false)} className="text-slate-400 hover:text-slate-600">✕</button>
            </div>

            <div className="p-4 bg-amber-50 border border-amber-300 rounded-xl space-y-2">
              <p className="text-xs text-amber-900 font-semibold">
                Please provide this temporary password to the TPO. The officer will be required to change this password immediately upon their next login.
              </p>
              
              <div className="flex items-center justify-between bg-white p-3 rounded-lg border border-amber-200">
                <span className="font-mono text-base font-black text-slate-900 tracking-wider">
                  {tempPasswordData.temporary_password}
                </span>
                <button
                  type="button"
                  onClick={() => copyToClipboard(tempPasswordData.temporary_password)}
                  className="px-3 py-1.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-lg inline-flex items-center gap-1 transition-colors"
                >
                  {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  {copied ? 'Copied!' : 'Copy'}
                </button>
              </div>
            </div>

            <p className="text-[11px] text-slate-400 text-center">
              ⚠️ For security, this temporary password will not be shown again.
            </p>

            <div className="pt-2 flex justify-end">
              <button
                onClick={() => setResetModalOpen(false)}
                className="w-full py-2.5 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl"
              >
                I have securely shared this password
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Batch Modal */}
      {createModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="bg-white w-full max-w-lg rounded-2xl shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h3 className="text-base font-black text-white">Create Assessment Batch</h3>
                <p className="text-xs text-slate-400">For {collegeData?.name}</p>
              </div>
              <button
                onClick={() => setCreateModalOpen(false)}
                className="text-slate-400 hover:text-white text-lg font-bold"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleCreateBatch} className="p-6 space-y-4">
              {formError && (
                <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-xl flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{formError}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Batch Code <span className="text-amber-500">*</span>
                </label>
                <input
                  type="text"
                  placeholder="e.g. BATCH-2026-002"
                  value={batchCode}
                  onChange={(e) => setBatchCode(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none uppercase font-mono font-bold"
                />
                <p className="text-[11px] text-slate-400 mt-1">Leave empty to auto-generate (e.g. BATCH-2026-001)</p>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Assessment Batch Name <span className="text-amber-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Spring 2026 Comprehensive Core Examination"
                  value={batchName}
                  onChange={(e) => setBatchName(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Examination Conducted Date
                </label>
                <input
                  type="date"
                  value={assessmentDate}
                  onChange={(e) => setAssessmentDate(e.target.value)}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Included Assessment Modules
                </label>
                <div className="flex items-center gap-3 pt-1">
                  {['Technical', 'Verbal', 'Aptitude'].map((type) => (
                    <label key={type} className="flex items-center space-x-2 text-xs text-slate-700 font-semibold cursor-pointer">
                      <input
                        type="checkbox"
                        checked={assessmentTypes.includes(type)}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setAssessmentTypes([...assessmentTypes, type]);
                          } else {
                            setAssessmentTypes(assessmentTypes.filter(t => t !== type));
                          }
                        }}
                        className="rounded border-slate-300 text-amber-500 focus:ring-amber-400"
                      />
                      <span>{type}</span>
                    </label>
                  ))}
                </div>
              </div>

              <div className="pt-4 flex items-center justify-end space-x-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setCreateModalOpen(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-600 hover:text-slate-900"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md flex items-center space-x-2 disabled:opacity-50"
                >
                  {submitting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Plus className="w-4 h-4" />}
                  <span>Create & Open Batch</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
