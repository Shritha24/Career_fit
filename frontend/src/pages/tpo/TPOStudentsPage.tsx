import React, { useEffect, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  Users,
  Search,
  FileText,
  Download,
  Filter,
  CheckCircle2,
  AlertCircle,
  Clock,
  Loader2,
  KeyRound,
  Edit,
  Copy,
  Check,
  Layers,
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  FileSpreadsheet,
  RefreshCw,
  Award,
  BrainCircuit
} from 'lucide-react';

import { extractBatchList, BatchItem } from '../../utils/batchUtils';

export const TPOStudentsPage: React.FC = () => {
  const { user } = useAuth();
  const [students, setStudents] = useState<any[]>([]);
  const [batches, setBatches] = useState<BatchItem[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);
  const [search, setSearch] = useState('');
  const [department, setDepartment] = useState('');
  const [semester, setSemester] = useState<string>('');
  const [assessmentStatus, setAssessmentStatus] = useState<string>('');
  const [reportStatus, setReportStatus] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('name');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc');
  const [loading, setLoading] = useState(true);
  const [exportingCsv, setExportingCsv] = useState(false);
  const [exportingXlsx, setExportingXlsx] = useState(false);

  // Edit Student Modal State
  const [editStudentModalOpen, setEditStudentModalOpen] = useState(false);
  const [editingStudentId, setEditingStudentId] = useState<number | null>(null);
  const [editStudentForm, setEditStudentForm] = useState({
    name: '',
    email: '',
    phone: '',
    department: '',
    branch: '',
    semester: 6,
    section: 'A'
  });
  const [savingStudent, setSavingStudent] = useState(false);
  const [editStudentError, setEditStudentError] = useState<string | null>(null);

  // Reset Student Password State
  const [resetModalOpen, setResetModalOpen] = useState(false);
  const [tempPasswordData, setTempPasswordData] = useState<any>(null);
  const [resettingPassword, setResettingPassword] = useState(false);
  const [copied, setCopied] = useState(false);
  const [bannerMsg, setBannerMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  useEffect(() => {
    if (user?.college_id) {
      fetchBatches();
    }
  }, [user]);

  useEffect(() => {
    if (user?.college_id) {
      fetchStudents();
    }
  }, [user, search, department, semester, assessmentStatus, reportStatus, selectedBatchId, sortBy, sortOrder]);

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

  const fetchStudents = async () => {
    if (!user?.college_id) return;
    setLoading(true);
    try {
      const params: any = {};
      if (selectedBatchId) params.batch_id = selectedBatchId;
      if (search.trim()) params.search = search.trim();
      if (department) params.department = department;
      if (semester) params.semester = parseInt(semester, 10);
      if (assessmentStatus) params.assessment_status = assessmentStatus;
      if (reportStatus) params.report_status = reportStatus;
      if (sortBy) params.sort_by = sortBy;
      if (sortOrder) params.sort_order = sortOrder;

      const res = await api.get(`/colleges/${user.college_id}/students`, { params });
      if (res.data.success) {
        setStudents(res.data.data.students || []);
      }
    } catch (err) {
      console.error('Failed to fetch students:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSort = (columnKey: string) => {
    if (sortBy === columnKey) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortBy(columnKey);
      setSortOrder('asc');
    }
  };

  const handleResetFilters = () => {
    setSearch('');
    setDepartment('');
    setSemester('');
    setAssessmentStatus('');
    setReportStatus('');
    setSortBy('name');
    setSortOrder('asc');
  };

  const buildExportQueryParams = () => {
    const params = new URLSearchParams();
    if (selectedBatchId) params.append('batch_id', selectedBatchId.toString());
    if (search.trim()) params.append('search', search.trim());
    if (department) params.append('department', department);
    if (semester) params.append('semester', semester);
    if (assessmentStatus) params.append('assessment_status', assessmentStatus);
    if (reportStatus) params.append('report_status', reportStatus);
    if (sortBy) params.append('sort_by', sortBy);
    if (sortOrder) params.append('sort_order', sortOrder);
    return params.toString();
  };

  const handleExportCsv = async () => {
    if (!user?.college_id) return;
    setExportingCsv(true);
    try {
      const q = buildExportQueryParams();
      const safeCollege = (user.college_name || 'College').replace(/[^a-zA-Z0-9_-]/g, '_');
      const filename = `Students_Directory_${safeCollege}_${new Date().toISOString().split('T')[0]}.csv`;
      await downloadAuthenticatedFile(`/colleges/${user.college_id}/students/export-csv?${q}`, filename);
    } catch (err) {
      alert('Failed to export CSV. Please try again.');
    } finally {
      setExportingCsv(false);
    }
  };

  const handleExportXlsx = async () => {
    if (!user?.college_id) return;
    setExportingXlsx(true);
    try {
      const q = buildExportQueryParams();
      const safeCollege = (user.college_name || 'College').replace(/[^a-zA-Z0-9_-]/g, '_');
      const filename = `Students_Directory_${safeCollege}_${new Date().toISOString().split('T')[0]}.xlsx`;
      await downloadAuthenticatedFile(`/colleges/${user.college_id}/students/export-xlsx?${q}`, filename);
    } catch (err) {
      alert('Failed to export Excel. Please try again.');
    } finally {
      setExportingXlsx(false);
    }
  };

  const handleOpenEditStudent = (st: any) => {
    setEditingStudentId(st.id);
    setEditStudentForm({
      name: st.name || '',
      email: st.email || '',
      phone: st.phone || '',
      department: st.department || '',
      branch: st.branch || st.department || '',
      semester: st.semester || 6,
      section: st.section || 'A'
    });
    setEditStudentError(null);
    setEditStudentModalOpen(true);
  };

  const handleSaveStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingStudentId) return;
    setSavingStudent(true);
    setEditStudentError(null);

    try {
      const res = await api.put(`/students/${editingStudentId}`, editStudentForm);
      if (res.data.success) {
        setBannerMsg({ type: 'success', text: `Student details for ${res.data.data.name} updated successfully.` });
        setEditStudentModalOpen(false);
        fetchStudents();
      }
    } catch (err: any) {
      setEditStudentError(err.response?.data?.message || err.response?.data?.detail || 'Failed to update student');
    } finally {
      setSavingStudent(false);
    }
  };

  const handleResetStudentPassword = async (studentId: number, studentName: string) => {
    if (!window.confirm(`Are you sure you want to reset password for student ${studentName}? A temporary password will be generated.`)) {
      return;
    }

    setResettingPassword(true);
    setCopied(false);

    try {
      const res = await api.post(`/students/${studentId}/reset-password`, {});
      if (res.data.success) {
        setTempPasswordData(res.data.data);
        setResetModalOpen(true);
        fetchStudents();
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || err.response?.data?.detail || 'Failed to reset student password' });
    } finally {
      setResettingPassword(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadPDF = async (reportId: number, studentName: string, usn: string) => {
    try {
      const safeUsn = (usn || 'STUDENT').replace(/[^a-zA-Z0-9_-]/g, '_');
      const safeName = (studentName || 'Candidate').replace(/\s+/g, '_');
      await downloadAuthenticatedFile(
        `/reports/${reportId}/download`,
        `${safeUsn}_${safeName}_Career_Report.pdf`
      );
    } catch (err) {
      alert('Report is still undergoing administrative review or generation.');
    }
  };

  const renderSortIcon = (columnKey: string) => {
    if (sortBy !== columnKey) {
      return <ArrowUpDown className="w-3 h-3 text-slate-400 opacity-60 group-hover:opacity-100" />;
    }
    return sortOrder === 'asc' ? (
      <ArrowUp className="w-3 h-3 text-amber-600 font-bold" />
    ) : (
      <ArrowDown className="w-3 h-3 text-amber-600 font-bold" />
    );
  };

  const hasValidatedRiasecData = students.some((st: any) => Boolean(st.riasec_score || st.riasec_code || st.riasec));
  const dynamicTechMax = students.find((s: any) => s.technical_max && s.technical_max > 0)?.technical_max || 20;
  const dynamicVerbMax = students.find((s: any) => s.verbal_max && s.verbal_max > 0)?.verbal_max || 20;
  const dynamicAptMax = students.find((s: any) => s.aptitude_max && s.aptitude_max > 0)?.aptitude_max || 20;
  const dynamicOverallMax = students.find((s: any) => s.overall_max && s.overall_max > 0)?.overall_max || (dynamicTechMax + dynamicVerbMax + dynamicAptMax);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Placement Cell
            </span>
            <span className="text-xs font-semibold text-slate-500">{user?.college_name}</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Enrolled Students Roster & Intelligence Directory</h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Search candidates by USN, inspect section scores (Technical, Verbal, Aptitude), workplace psychometrics & download verified reports
          </p>
        </div>

        {/* Action Export Buttons */}
        <div className="flex items-center gap-2">
          <button
            onClick={handleExportCsv}
            disabled={exportingCsv || students.length === 0}
            className="px-3.5 py-2 bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 font-bold text-xs rounded-xl shadow-xs inline-flex items-center gap-1.5 transition-all disabled:opacity-50"
            title="Export filtered records as CSV"
          >
            {exportingCsv ? <Loader2 className="w-3.5 h-3.5 animate-spin text-amber-600" /> : <FileText className="w-3.5 h-3.5 text-slate-600" />}
            <span>Export CSV</span>
          </button>
          <button
            onClick={handleExportXlsx}
            disabled={exportingXlsx || students.length === 0}
            className="px-3.5 py-2 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs rounded-xl shadow-sm inline-flex items-center gap-1.5 transition-all disabled:opacity-50"
            title="Export filtered records as formatted Excel (.xlsx)"
          >
            {exportingXlsx ? <Loader2 className="w-3.5 h-3.5 animate-spin text-white" /> : <FileSpreadsheet className="w-3.5 h-3.5 text-white" />}
            <span>Export Excel</span>
          </button>
        </div>
      </div>

      {/* Notification Banner */}
      {bannerMsg && (
        <div className={`p-4 rounded-xl border flex items-center justify-between shadow-sm ${
          bannerMsg.type === 'success' ? 'bg-emerald-50 border-emerald-200 text-emerald-900' : 'bg-red-50 border-red-200 text-red-900'
        }`}>
          <div className="flex items-center gap-2 text-sm font-semibold">
            {bannerMsg.type === 'success' ? <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" /> : <AlertCircle className="w-4 h-4 text-red-600 shrink-0" />}
            <span>{bannerMsg.text}</span>
          </div>
          <button onClick={() => setBannerMsg(null)} className="text-slate-400 hover:text-slate-600 text-sm font-bold">✕</button>
        </div>
      )}

      {/* Filter Toolbar */}
      <div className="bg-white border border-slate-200 rounded-2xl p-4 shadow-sm space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Search Input */}
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search candidate USN, name, email..."
              className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 font-medium outline-none focus:border-amber-500 focus:bg-white transition-all"
            />
          </div>

          {/* Batch Selector */}
          <div className="flex items-center space-x-2">
            <Layers className="w-4 h-4 text-slate-500 shrink-0" />
            <select
              value={selectedBatchId || ''}
              onChange={(e) => setSelectedBatchId(e.target.value ? Number(e.target.value) : null)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-800 outline-none focus:border-amber-500 focus:bg-white transition-all"
            >
              <option value="">All Cohorts / Batches</option>
              {batches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_code} — {b.name}
                </option>
              ))}
            </select>
          </div>

          {/* Department Filter */}
          <div className="flex items-center space-x-2">
            <Filter className="w-4 h-4 text-slate-500 shrink-0" />
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-800 outline-none focus:border-amber-500 focus:bg-white transition-all"
            >
              <option value="">All Departments</option>
              <option value="Computer Science and Engineering">Computer Science</option>
              <option value="Information Science and Engineering">Information Science</option>
              <option value="Electronics and Communication">Electronics & Comm.</option>
              <option value="Artificial Intelligence & Data Science">AI & Data Science</option>
              <option value="Mechanical Engineering">Mechanical</option>
              <option value="Civil Engineering">Civil</option>
            </select>
          </div>

          {/* Semester Filter */}
          <div>
            <select
              value={semester}
              onChange={(e) => setSemester(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-800 outline-none focus:border-amber-500 focus:bg-white transition-all"
            >
              <option value="">All Semesters</option>
              <option value="1">Semester 1</option>
              <option value="2">Semester 2</option>
              <option value="3">Semester 3</option>
              <option value="4">Semester 4</option>
              <option value="5">Semester 5</option>
              <option value="6">Semester 6</option>
              <option value="7">Semester 7</option>
              <option value="8">Semester 8</option>
            </select>
          </div>
        </div>

        {/* Secondary Filter Row */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <div className="flex flex-wrap items-center gap-2">
            {/* Assessment Status */}
            <select
              value={assessmentStatus}
              onChange={(e) => setAssessmentStatus(e.target.value)}
              className="px-3 py-1.5 bg-slate-50 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 outline-none focus:border-amber-500"
            >
              <option value="">Assessment: All</option>
              <option value="COMPLETED">Assessed (Completed)</option>
              <option value="PENDING">Pending Assessment</option>
            </select>

            {/* Report Status */}
            <select
              value={reportStatus}
              onChange={(e) => setReportStatus(e.target.value)}
              className="px-3 py-1.5 bg-slate-50 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 outline-none focus:border-amber-500"
            >
              <option value="">Report: All</option>
              <option value="PUBLISHED">Published PDF</option>
              <option value="GENERATED">Generated (Review)</option>
              <option value="NOT_GENERATED">Not Generated</option>
            </select>

            {/* Sort Presets Dropdown */}
            <select
              value={`${sortBy}-${sortOrder}`}
              onChange={(e) => {
                const [sb, so] = e.target.value.split('-');
                setSortBy(sb);
                setSortOrder(so as 'asc' | 'desc');
              }}
              className="px-3 py-1.5 bg-slate-50 border border-slate-300 rounded-lg text-xs font-semibold text-slate-700 outline-none focus:border-amber-500"
            >
              <option value="name-asc">Sort: Name (A → Z)</option>
              <option value="name-desc">Sort: Name (Z → A)</option>
              <option value="overall_score-desc">Sort: Highest Marks First ({dynamicOverallMax} → 0)</option>
              <option value="overall_score-asc">Sort: Lowest Marks First (0 → {dynamicOverallMax})</option>
              <option value="usn-asc">Sort: USN (Ascending)</option>
              <option value="technical_score-desc">Sort: Highest Tech Marks First</option>
              <option value="verbal_score-desc">Sort: Highest Verbal Marks First</option>
              <option value="aptitude_score-desc">Sort: Highest Aptitude Marks First</option>
            </select>

            {(search || department || semester || assessmentStatus || reportStatus || sortBy !== 'name' || sortOrder !== 'asc') && (
              <button
                onClick={handleResetFilters}
                className="px-2.5 py-1.5 text-xs text-amber-800 hover:text-amber-950 font-bold inline-flex items-center gap-1 transition-colors"
              >
                <RefreshCw className="w-3 h-3" />
                Reset Filters
              </button>
            )}
          </div>

          <div className="text-xs font-bold text-slate-500">
            Showing <span className="text-slate-900 font-extrabold">{students.length}</span> students
          </div>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-20">
            <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
            <span className="text-xs text-slate-500 mt-2 font-semibold">Loading students directory...</span>
          </div>
        ) : students.length === 0 ? (
          <div className="p-16 text-center text-slate-500 text-xs">
            <Users className="w-10 h-10 mx-auto text-slate-300 mb-2" />
            <p className="font-bold text-slate-700">No candidates found</p>
            <p className="text-slate-400 mt-0.5">Try adjusting your search query or filters.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-black text-slate-600 uppercase tracking-wider select-none">
                  {/* Sl. No. Header */}
                  <th className="py-3.5 px-3 text-center w-12 font-bold text-slate-500">
                    #
                  </th>

                  {/* USN & Code Header */}
                  <th
                    onClick={() => handleSort('usn')}
                    className="py-3.5 px-4 cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center gap-1.5">
                      <span>USN & Code</span>
                      {renderSortIcon('usn')}
                    </div>
                  </th>

                  {/* Student Name Header */}
                  <th
                    onClick={() => handleSort('name')}
                    className="py-3.5 px-4 cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center gap-1.5">
                      <span>Student Name</span>
                      {renderSortIcon('name')}
                    </div>
                  </th>

                  {/* Cohort / Batch Header */}
                  <th className="py-3.5 px-3 text-left">
                    <span>Batch / Cohort</span>
                  </th>

                  {/* Department & Sem */}
                  <th
                    onClick={() => handleSort('department')}
                    className="py-3.5 px-4 cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center gap-1.5">
                      <span>Dept & Sem</span>
                      {renderSortIcon('department')}
                    </div>
                  </th>

                  {/* Section Scores: Technical, Verbal, Aptitude */}
                  <th
                    onClick={() => handleSort('technical_score')}
                    className="py-3.5 px-3 text-center cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center justify-center gap-1">
                      <span>Tech ({dynamicTechMax})</span>
                      {renderSortIcon('technical_score')}
                    </div>
                  </th>

                  <th
                    onClick={() => handleSort('verbal_score')}
                    className="py-3.5 px-3 text-center cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center justify-center gap-1">
                      <span>Verb ({dynamicVerbMax})</span>
                      {renderSortIcon('verbal_score')}
                    </div>
                  </th>

                  <th
                    onClick={() => handleSort('aptitude_score')}
                    className="py-3.5 px-3 text-center cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center justify-center gap-1">
                      <span>Apt ({dynamicAptMax})</span>
                      {renderSortIcon('aptitude_score')}
                    </div>
                  </th>

                  {/* Overall Score */}
                  <th
                    onClick={() => handleSort('overall_score')}
                    className="py-3.5 px-3 text-center cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center justify-center gap-1">
                      <span>Overall ({dynamicOverallMax})</span>
                      {renderSortIcon('overall_score')}
                    </div>
                  </th>

                  {/* Psychometrics (Hidden unless validated RIASEC data exists) */}
                  {hasValidatedRiasecData && (
                    <th className="py-3.5 px-3 text-center">RIASEC</th>
                  )}

                  {/* Report Status */}
                  <th
                    onClick={() => handleSort('report_status')}
                    className="py-3.5 px-3 text-center cursor-pointer hover:bg-slate-100 group transition-colors"
                  >
                    <div className="flex items-center justify-center gap-1">
                      <span>Report</span>
                      {renderSortIcon('report_status')}
                    </div>
                  </th>

                  {/* Actions */}
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {students.map((st, index) => (
                  <tr key={st.id} className="hover:bg-slate-50/80 transition-colors">
                    {/* Sl. No. */}
                    <td className="py-3.5 px-3 text-center font-mono font-bold text-slate-400 text-xs">
                      {index + 1}
                    </td>

                    {/* USN & Code */}
                    <td className="py-3.5 px-4">
                      <span className="font-bold text-slate-900 font-mono text-xs">{st.usn}</span>
                      <div className="text-[11px] text-amber-800 font-mono font-bold">{st.student_code}</div>
                    </td>

                    {/* Student Name */}
                    <td className="py-3.5 px-4">
                      <span className="font-bold text-slate-900">{st.name}</span>
                      <div className="text-[11px] text-slate-500 font-mono">{st.email}</div>
                    </td>

                    {/* Cohort / Batch */}
                    <td className="py-3.5 px-3">
                      <span className="inline-block px-2 py-0.5 bg-slate-100 text-slate-800 font-bold font-mono text-[11px] rounded border border-slate-200">
                        {st.batch_code || 'N/A'}
                      </span>
                    </td>

                    {/* Dept & Sem */}
                    <td className="py-3.5 px-4 text-slate-700">
                      <div className="font-semibold text-slate-900">{st.department}</div>
                      <div className="text-slate-500 text-[11px]">Sem {st.semester} • Sec {st.section || 'A'}</div>
                    </td>

                    {/* Technical Score */}
                    <td className="py-3.5 px-3 text-center font-mono font-bold">
                      {st.has_assessment_data ? (
                        <div>
                          <span className="text-slate-900 font-extrabold">{st.technical_score}</span>
                          <span className="text-[10px] text-slate-400">/{st.technical_max || 20}</span>
                          <div className="text-[10px] text-slate-500 font-semibold">{st.technical_percentage}%</div>
                        </div>
                      ) : (
                        <span className="text-slate-300 font-normal">-</span>
                      )}
                    </td>

                    {/* Verbal Score */}
                    <td className="py-3.5 px-3 text-center font-mono font-bold">
                      {st.has_assessment_data ? (
                        <div>
                          <span className="text-slate-900 font-extrabold">{st.verbal_score}</span>
                          <span className="text-[10px] text-slate-400">/{st.verbal_max || 20}</span>
                          <div className="text-[10px] text-slate-500 font-semibold">{st.verbal_percentage}%</div>
                        </div>
                      ) : (
                        <span className="text-slate-300 font-normal">-</span>
                      )}
                    </td>

                    {/* Aptitude Score */}
                    <td className="py-3.5 px-3 text-center font-mono font-bold">
                      {st.has_assessment_data ? (
                        <div>
                          <span className="text-slate-900 font-extrabold">{st.aptitude_score}</span>
                          <span className="text-[10px] text-slate-400">/{st.aptitude_max || 20}</span>
                          <div className="text-[10px] text-slate-500 font-semibold">{st.aptitude_percentage}%</div>
                        </div>
                      ) : (
                        <span className="text-slate-300 font-normal">-</span>
                      )}
                    </td>

                    {/* Overall Score */}
                    <td className="py-3.5 px-3 text-center font-mono font-bold">
                      {st.has_assessment_data ? (
                        <div className="inline-block px-2 py-0.5 bg-amber-50 border border-amber-200 rounded-lg">
                          <span className="text-slate-950 font-black">{st.overall_score}</span>
                          <span className="text-[10px] text-slate-500">/{st.overall_max || 60}</span>
                          <div className="text-[10px] text-amber-800 font-bold">{st.overall_percentage}%</div>
                        </div>
                      ) : (
                        <span className="text-slate-300 font-normal">-</span>
                      )}
                    </td>

                    {/* Psychometrics (Hidden unless validated RIASEC data exists) */}
                    {hasValidatedRiasecData && (
                      <td className="py-3.5 px-3 text-center">
                        {st.has_psychometric_data ? (
                          <span className="inline-flex items-center text-[10px] font-black text-indigo-900 bg-indigo-50 border border-indigo-200 px-2 py-0.5 rounded-md" title="RIASEC Psychometric Completed">
                            <BrainCircuit className="w-3 h-3 mr-1 text-indigo-600" /> Done
                          </span>
                        ) : (
                          <span className="text-[10px] text-slate-400 font-medium">Pending</span>
                        )}
                      </td>
                    )}

                    {/* Report Status */}
                    <td className="py-3.5 px-3 text-center">
                      {st.has_report && st.report_status === 'PUBLISHED' ? (
                        <span className="inline-flex items-center text-[10px] font-black text-emerald-800 bg-emerald-100 border border-emerald-300 px-2 py-0.5 rounded-full">
                          <CheckCircle2 className="w-3 h-3 mr-1 text-emerald-600" /> Published
                        </span>
                      ) : st.has_report ? (
                        <span className="inline-flex items-center text-[10px] font-bold text-amber-800 bg-amber-100 border border-amber-300 px-2 py-0.5 rounded-full">
                          <Clock className="w-3 h-3 mr-1 text-amber-600" /> Generated
                        </span>
                      ) : (
                        <span className="text-[10px] text-slate-400 font-medium">None</span>
                      )}
                    </td>

                    {/* Actions */}
                    <td className="py-3.5 px-4 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleOpenEditStudent(st)}
                          className="px-2 py-1 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded-lg inline-flex items-center gap-1 transition-colors"
                          title="Edit Candidate Metadata"
                        >
                          <Edit className="w-3.5 h-3.5 text-slate-600" />
                          Edit
                        </button>
                        <button
                          onClick={() => handleResetStudentPassword(st.id, st.name)}
                          className="px-2 py-1 text-xs font-bold text-amber-950 bg-amber-400 hover:bg-amber-300 rounded-lg inline-flex items-center gap-1 transition-colors shadow-xs"
                          title="Reset Candidate Password"
                        >
                          <KeyRound className="w-3.5 h-3.5 text-slate-950" />
                          PW
                        </button>
                        {st.has_report && st.report_status === 'PUBLISHED' ? (
                          <button
                            onClick={() => handleDownloadPDF(st.report_id || st.id, st.name, st.usn)}
                            className="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-lg shadow-sm flex items-center transition-all"
                            title="Download Published PDF Report"
                          >
                            <Download className="w-3.5 h-3.5 mr-1" />
                            PDF
                          </button>
                        ) : (
                          <span className="text-[10px] text-slate-400 italic px-1">Review</span>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* MODAL: EDIT STUDENT DETAILS */}
      {editStudentModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="bg-white w-full max-w-md rounded-2xl shadow-2xl border border-slate-200 overflow-hidden">
            <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between">
              <div>
                <h3 className="text-base font-black text-white">Edit Student Details</h3>
                <p className="text-xs text-slate-400">Update cohort metadata</p>
              </div>
              <button
                onClick={() => setEditStudentModalOpen(false)}
                className="text-slate-400 hover:text-white font-bold"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSaveStudent} className="p-6 space-y-4">
              {editStudentError && (
                <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-xl flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{editStudentError}</span>
                </div>
              )}

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Full Student Name <span className="text-amber-500">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={editStudentForm.name}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, name: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Email Address <span className="text-amber-500">*</span>
                </label>
                <input
                  type="email"
                  required
                  value={editStudentForm.email}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, email: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Phone Number
                </label>
                <input
                  type="text"
                  value={editStudentForm.phone}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, phone: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-700 mb-1">
                  Department / Branch
                </label>
                <input
                  type="text"
                  value={editStudentForm.department}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, department: e.target.value, branch: e.target.value })}
                  className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">
                    Semester
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="8"
                    value={editStudentForm.semester}
                    onChange={(e) => setEditStudentForm({ ...editStudentForm, semester: parseInt(e.target.value) || 6 })}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">
                    Section
                  </label>
                  <input
                    type="text"
                    value={editStudentForm.section}
                    onChange={(e) => setEditStudentForm({ ...editStudentForm, section: e.target.value.toUpperCase() })}
                    className="w-full px-3 py-2 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-amber-400 outline-none uppercase font-bold"
                  />
                </div>
              </div>

              <div className="pt-4 flex items-center justify-end space-x-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditStudentModalOpen(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-600 hover:text-slate-900"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingStudent}
                  className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md flex items-center space-x-2 disabled:opacity-50"
                >
                  {savingStudent ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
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
                  <h3 className="font-bold text-slate-900 text-base">Temporary Student Password</h3>
                  <p className="text-[11px] text-slate-500">Login ID: {tempPasswordData.username}</p>
                </div>
              </div>
              <button onClick={() => setResetModalOpen(false)} className="text-slate-400 hover:text-slate-600">✕</button>
            </div>

            <div className="p-4 bg-amber-50 border border-amber-300 rounded-xl space-y-2">
              <p className="text-xs text-amber-900 font-semibold">
                Please provide this temporary password to the student. They will be prompted to set a secure password upon logging in.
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
                I have securely provided this password
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
