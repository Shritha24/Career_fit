import React, { useEffect, useState } from 'react';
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
  BrainCircuit,
  Building2,
  X,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';

import { extractBatchList, BatchItem } from '../../utils/batchUtils';

interface CollegeItem {
  id: number;
  name: string;
  code: string;
}

export const StudentsPage: React.FC = () => {
  // College & Batch Selection for Admin
  const [colleges, setColleges] = useState<CollegeItem[]>([]);
  const [selectedCollegeId, setSelectedCollegeId] = useState<number | null>(null);
  const [batches, setBatches] = useState<BatchItem[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<number | null>(null);

  // Student directory data & filters
  const [students, setStudents] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [department, setDepartment] = useState('');
  const [semester, setSemester] = useState<string>('');
  const [assessmentStatus, setAssessmentStatus] = useState<string>('');
  const [reportStatus, setReportStatus] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('name');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc');
  const [loading, setLoading] = useState(true);

  // Pagination
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [pageSize, setPageSize] = useState<number>(25);

  // Export States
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

  // Load Colleges on Mount
  useEffect(() => {
    fetchColleges();
  }, []);

  const fetchColleges = async () => {
    try {
      const res = await api.get('/colleges');
      if (res.data.success && res.data.data.length > 0) {
        setColleges(res.data.data);
        setSelectedCollegeId(res.data.data[0].id);
      }
    } catch (err) {
      console.error('Failed to fetch colleges:', err);
    }
  };

  // Load Batches when College changes
  useEffect(() => {
    if (selectedCollegeId) {
      fetchBatches(selectedCollegeId);
    } else {
      setBatches([]);
      setSelectedBatchId(null);
    }
  }, [selectedCollegeId]);

  const fetchBatches = async (collegeId: number) => {
    try {
      const res = await api.get(`/colleges/${collegeId}/batches`);
      if (res.data.success) {
        const batchList = extractBatchList(res.data.data);
        setBatches(batchList);
        setSelectedBatchId(null); // Default to all batches for this college
      }
    } catch (err) {
      console.error('Failed to fetch batches:', err);
      setBatches([]);
    }
  };

  // Fetch Students when filters or selection change
  useEffect(() => {
    if (selectedCollegeId) {
      fetchStudents();
    }
  }, [selectedCollegeId, selectedBatchId, search, department, semester, assessmentStatus, reportStatus, sortBy, sortOrder]);

  const fetchStudents = async () => {
    if (!selectedCollegeId) return;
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

      const res = await api.get(`/colleges/${selectedCollegeId}/students`, { params });
      if (res.data.success) {
        setStudents(res.data.data.students || []);
        setCurrentPage(1); // Reset to page 1 on filter change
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
    setSelectedBatchId(null);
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
    if (!selectedCollegeId) return;
    setExportingCsv(true);
    try {
      const q = buildExportQueryParams();
      const colName = colleges.find(c => c.id === selectedCollegeId)?.name || 'College';
      const safeCollege = colName.replace(/[^a-zA-Z0-9_-]/g, '_');
      const filename = `Admin_Students_Directory_${safeCollege}_${new Date().toISOString().split('T')[0]}.csv`;
      await downloadAuthenticatedFile(`/colleges/${selectedCollegeId}/students/export-csv?${q}`, filename);
    } catch (err) {
      alert('Failed to export CSV. Please try again.');
    } finally {
      setExportingCsv(false);
    }
  };

  const handleExportXlsx = async () => {
    if (!selectedCollegeId) return;
    setExportingXlsx(true);
    try {
      const q = buildExportQueryParams();
      const colName = colleges.find(c => c.id === selectedCollegeId)?.name || 'College';
      const safeCollege = colName.replace(/[^a-zA-Z0-9_-]/g, '_');
      const filename = `Admin_Students_Directory_${safeCollege}_${new Date().toISOString().split('T')[0]}.xlsx`;
      await downloadAuthenticatedFile(`/colleges/${selectedCollegeId}/students/export-xlsx?${q}`, filename);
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

  // Metrics calculation
  const totalStudentsCount = students.length;
  const assessedStudentsCount = students.filter(s => s.has_assessment || s.has_responses || (s.overall_percentage !== null && s.overall_percentage !== undefined)).length;
  const psychometricCount = students.filter(s => s.has_psychometric || s.psychometric_status === 'COMPLETED').length;
  const publishedReportsCount = students.filter(s => s.report_status === 'PUBLISHED').length;

  // Pagination calculation
  const totalPages = Math.ceil(totalStudentsCount / pageSize) || 1;
  const paginatedStudents = students.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  const selectedCollege = colleges.find(c => c.id === selectedCollegeId);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-16">
      {/* Platform Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-navy-950 font-black text-xs rounded uppercase tracking-wider">
              Admin Platform
            </span>
            <span className="text-xs font-semibold text-slate-500">Student Directory</span>
          </div>
          <h1 className="text-2xl font-black text-navy-950 mt-1 tracking-tight">
            Institutional Student Directory & Performance Intelligence
          </h1>
          <p className="text-xs text-slate-600 mt-0.5">
            Search candidates across colleges and batches, inspect section scores (Technical, Verbal, Aptitude), psychometrics & download official reports.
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
            className="px-3.5 py-2 bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 font-bold text-xs rounded-xl shadow-xs inline-flex items-center gap-1.5 transition-all disabled:opacity-50"
            title="Export filtered records as Excel (.xlsx)"
          >
            {exportingXlsx ? <Loader2 className="w-3.5 h-3.5 animate-spin text-amber-600" /> : <FileText className="w-3.5 h-3.5 text-slate-600" />}
            <span>Export Excel</span>
          </button>
        </div>
      </div>

      {/* Banner Message */}
      {bannerMsg && (
        <div className={`p-4 rounded-xl flex items-center justify-between text-xs font-bold ${
          bannerMsg.type === 'success' ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-rose-50 text-rose-800 border border-rose-200'
        }`}>
          <span>{bannerMsg.text}</span>
          <button onClick={() => setBannerMsg(null)} className="p-1 hover:opacity-75">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* 4 Summary Metric Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Total Enrolled</p>
            <h3 className="text-2xl font-black text-navy-950 mt-1">{totalStudentsCount}</h3>
            <p className="text-[11px] text-slate-400 mt-0.5">In active scope</p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center">
            <Users className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Evaluated</p>
            <h3 className="text-2xl font-black text-emerald-700 mt-1">{assessedStudentsCount}</h3>
            <p className="text-[11px] text-emerald-600 font-semibold mt-0.5">
              {totalStudentsCount > 0 ? `${Math.round((assessedStudentsCount / totalStudentsCount) * 100)}% evaluated` : '0%'}
            </p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
            <Award className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Psychometrics</p>
            <h3 className="text-2xl font-black text-indigo-700 mt-1">{psychometricCount}</h3>
            <p className="text-[11px] text-indigo-600 font-semibold mt-0.5">13 traits profile</p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center">
            <BrainCircuit className="w-5 h-5" />
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
          <div>
            <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">Reports Published</p>
            <h3 className="text-2xl font-black text-amber-600 mt-1">{publishedReportsCount}</h3>
            <p className="text-[11px] text-amber-700 font-semibold mt-0.5">Live on portal</p>
          </div>
          <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
            <CheckCircle2 className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Filter and Selection Card */}
      <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
        {/* Row 1: College & Batch Selector */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pb-4 border-b border-slate-100">
          <div>
            <label className="block text-xs font-bold text-navy-950 mb-1 flex items-center gap-1">
              <Building2 className="w-3.5 h-3.5 text-amber-500" />
              Select College
            </label>
            <select
              value={selectedCollegeId || ''}
              onChange={(e) => setSelectedCollegeId(Number(e.target.value))}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
            >
              {colleges.map((c) => (
                <option key={c.id} value={c.id}>{c.name} ({c.code})</option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold text-navy-950 mb-1 flex items-center gap-1">
              <Layers className="w-3.5 h-3.5 text-amber-500" />
              Assessment Batch
            </label>
            <select
              value={selectedBatchId || ''}
              onChange={(e) => setSelectedBatchId(e.target.value ? Number(e.target.value) : null)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
            >
              <option value="">All Batches ({batches.length} available)</option>
              {batches.map((b) => (
                <option key={b.id} value={b.id}>
                  Batch {b.id}: {b.name} ({b.status})
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Row 2: Search & Granular Filters */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
          {/* Search Box */}
          <div className="lg:col-span-2 relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search by USN, Name, Email..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-8 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-900 focus:outline-none focus:ring-2 focus:ring-amber-500"
            />
            {search && (
              <button
                onClick={() => setSearch('')}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* Department Filter */}
          <div>
            <select
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
            >
              <option value="">All Departments</option>
              <option value="Computer Science and Engineering">Computer Science</option>
              <option value="Information Science and Engineering">Information Science</option>
              <option value="Electronics and Communication Engineering">Electronics & Comm</option>
              <option value="Mechanical Engineering">Mechanical Eng</option>
              <option value="Civil Engineering">Civil Eng</option>
              <option value="Electrical and Electronics Engineering">Electrical Eng</option>
            </select>
          </div>

          {/* Semester Filter */}
          <div>
            <select
              value={semester}
              onChange={(e) => setSemester(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
            >
              <option value="">All Semesters</option>
              {[1, 2, 3, 4, 5, 6, 7, 8].map(s => (
                <option key={s} value={s}>Semester {s}</option>
              ))}
            </select>
          </div>

          {/* Assessment Status Filter */}
          <div>
            <select
              value={assessmentStatus}
              onChange={(e) => setAssessmentStatus(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
            >
              <option value="">All Exam Status</option>
              <option value="assessed">Evaluated / Scored</option>
              <option value="pending">Pending Evaluation</option>
            </select>
          </div>

          {/* Report Status Filter */}
          <div>
            <select
              value={reportStatus}
              onChange={(e) => setReportStatus(e.target.value)}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-amber-500"
            >
              <option value="">All Report Status</option>
              <option value="PUBLISHED">Published Live</option>
              <option value="APPROVED">Approved QA</option>
              <option value="GENERATED">Generated PDF</option>
              <option value="PENDING">Pending Report</option>
            </select>
          </div>
        </div>

        {/* Clear Filters Button if any filter active */}
        {(search || department || semester || assessmentStatus || reportStatus || selectedBatchId !== null) && (
          <div className="flex justify-end pt-1">
            <button
              onClick={handleResetFilters}
              className="text-xs text-rose-600 hover:text-rose-800 font-bold inline-flex items-center gap-1"
            >
              <X className="w-3.5 h-3.5" />
              Reset All Active Filters
            </button>
          </div>
        )}
      </div>

      {/* Students Data Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="p-16 text-center space-y-3">
            <Loader2 className="w-8 h-8 animate-spin text-amber-500 mx-auto" />
            <p className="text-xs font-bold text-slate-600">Loading student directory records...</p>
          </div>
        ) : paginatedStudents.length === 0 ? (
          <div className="p-16 text-center space-y-3">
            <Users className="w-10 h-10 text-slate-300 mx-auto" />
            <h4 className="text-sm font-bold text-slate-800">No student records match the active criteria</h4>
            <p className="text-xs text-slate-500 max-w-sm mx-auto">
              Try broadening your search term or adjusting department and batch filters.
            </p>
            <button
              onClick={handleResetFilters}
              className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-bold rounded-xl"
            >
              Reset Filters
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-700 uppercase font-bold tracking-wider">
                <tr>
                  <th className="py-3 px-4 cursor-pointer group" onClick={() => handleSort('name')}>
                    <div className="flex items-center gap-1.5">
                      <span>Candidate Identity</span>
                      {renderSortIcon('name')}
                    </div>
                  </th>
                  <th className="py-3 px-4 cursor-pointer group" onClick={() => handleSort('department')}>
                    <div className="flex items-center gap-1.5">
                      <span>Department / Sem</span>
                      {renderSortIcon('department')}
                    </div>
                  </th>
                  <th className="py-3 px-4 cursor-pointer group" onClick={() => handleSort('percentage')}>
                    <div className="flex items-center gap-1.5">
                      <span>Deterministic Marks</span>
                      {renderSortIcon('percentage')}
                    </div>
                  </th>
                  <th className="py-3 px-4">
                    <span>13-Trait Psychometrics</span>
                  </th>
                  <th className="py-3 px-4 cursor-pointer group" onClick={() => handleSort('report_status')}>
                    <div className="flex items-center gap-1.5">
                      <span>Diagnostic Report</span>
                      {renderSortIcon('report_status')}
                    </div>
                  </th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {paginatedStudents.map((st: any) => {
                  const hasAssessment = st.has_assessment || st.has_responses || (st.overall_percentage !== null && st.overall_percentage !== undefined);
                  const pct = st.overall_percentage !== null && st.overall_percentage !== undefined ? Math.round(st.overall_percentage) : null;
                  const hasPsychometric = st.has_psychometric || st.psychometric_status === 'COMPLETED';

                  return (
                    <tr key={st.id} className="hover:bg-slate-50/80 transition-colors">
                      {/* Identity */}
                      <td className="py-3 px-4">
                        <div className="font-bold text-navy-950">{st.name}</div>
                        <div className="font-mono text-[11px] text-amber-700 font-semibold">{st.usn}</div>
                        <div className="text-[10px] text-slate-400 truncate max-w-[200px]">{st.email}</div>
                      </td>

                      {/* Dept & Sem */}
                      <td className="py-3 px-4">
                        <div className="font-semibold text-slate-800">{st.department || st.branch || 'General'}</div>
                        <div className="text-[11px] text-slate-500">
                          Sem {st.semester || '-'} • Section {st.section || 'A'}
                        </div>
                      </td>

                      {/* Marks */}
                      <td className="py-3 px-4">
                        {pct !== null ? (
                          <div className="space-y-1">
                            <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                              pct >= 70 ? 'bg-emerald-100 text-emerald-800' :
                              pct >= 50 ? 'bg-blue-100 text-blue-800' :
                              'bg-amber-100 text-amber-800'
                            }`}>
                              {pct}% Overall
                            </span>
                            {st.section_breakdown && (
                              <div className="text-[10px] text-slate-500 space-x-1.5">
                                <span>T: {st.section_breakdown.technical ?? '-'}%</span>
                                <span>•</span>
                                <span>V: {st.section_breakdown.verbal ?? '-'}%</span>
                                <span>•</span>
                                <span>A: {st.section_breakdown.aptitude ?? '-'}%</span>
                              </div>
                            )}
                          </div>
                        ) : hasAssessment ? (
                          <span className="text-[11px] text-amber-600 font-semibold flex items-center gap-1">
                            <Clock className="w-3 h-3" /> Submitted / Pending Scored
                          </span>
                        ) : (
                          <span className="text-[11px] text-slate-400">No Assessment</span>
                        )}
                      </td>

                      {/* Psychometrics */}
                      <td className="py-3 px-4">
                        {hasPsychometric ? (
                          <div className="space-y-1">
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-indigo-50 border border-indigo-200 text-indigo-700 rounded text-[11px] font-bold">
                              <CheckCircle2 className="w-3 h-3 text-indigo-600" />
                              13 Traits Profile
                            </span>
                            {st.dominant_traits && st.dominant_traits.length > 0 && (
                              <p className="text-[10px] text-slate-500 truncate max-w-[160px]">
                                {st.dominant_traits.slice(0, 2).join(', ')}
                              </p>
                            )}
                          </div>
                        ) : (
                          <span className="text-[11px] text-slate-400">Pending</span>
                        )}
                      </td>

                      {/* Report */}
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <span className={`px-2 py-0.5 rounded text-[11px] font-bold ${
                            st.report_status === 'PUBLISHED' ? 'bg-emerald-100 text-emerald-800' :
                            st.report_status === 'APPROVED' ? 'bg-blue-100 text-blue-800' :
                            st.report_status === 'GENERATED' ? 'bg-purple-100 text-purple-800' :
                            'bg-slate-100 text-slate-600'
                          }`}>
                            {st.report_status === 'PUBLISHED' ? 'Published' :
                             st.report_status === 'APPROVED' ? 'Approved' :
                             st.report_status === 'GENERATED' ? 'Generated' : 'Pending'}
                          </span>
                          {st.report_id && (
                            <button
                              type="button"
                              onClick={() => handleDownloadPDF(st.report_id, st.name, st.usn)}
                              className="p-1 text-slate-600 hover:text-navy-950 hover:bg-slate-100 rounded transition-colors"
                              title="Download Official 6-Page Career Report PDF"
                            >
                              <Download className="w-3.5 h-3.5" />
                            </button>
                          )}
                        </div>
                      </td>

                      {/* Actions */}
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button
                            type="button"
                            onClick={() => handleOpenEditStudent(st)}
                            className="p-1.5 text-slate-500 hover:text-navy-950 hover:bg-slate-100 rounded transition-colors"
                            title="Edit Student Profile"
                          >
                            <Edit className="w-3.5 h-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleResetStudentPassword(st.id, st.name)}
                            className="p-1.5 text-slate-500 hover:text-amber-600 hover:bg-amber-50 rounded transition-colors"
                            title="Reset Student Password"
                          >
                            <KeyRound className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Footer */}
        {!loading && totalStudentsCount > 0 && (
          <div className="p-4 bg-slate-50 border-t border-slate-200 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-600">
            <div className="flex items-center gap-2">
              <span>Showing {((currentPage - 1) * pageSize) + 1} to {Math.min(currentPage * pageSize, totalStudentsCount)} of {totalStudentsCount} candidates</span>
              <select
                value={pageSize}
                onChange={(e) => {
                  setPageSize(Number(e.target.value));
                  setCurrentPage(1);
                }}
                className="ml-2 px-2 py-1 bg-white border border-slate-300 rounded text-xs"
              >
                <option value={10}>10 / page</option>
                <option value={25}>25 / page</option>
                <option value={50}>50 / page</option>
                <option value={100}>100 / page</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                disabled={currentPage <= 1}
                className="px-2.5 py-1 bg-white border border-slate-300 rounded text-xs font-bold disabled:opacity-40 hover:bg-slate-100 flex items-center gap-1"
              >
                <ChevronLeft className="w-3.5 h-3.5" /> Prev
              </button>
              <span className="font-semibold text-slate-800">
                Page {currentPage} of {totalPages}
              </span>
              <button
                onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                disabled={currentPage >= totalPages}
                className="px-2.5 py-1 bg-white border border-slate-300 rounded text-xs font-bold disabled:opacity-40 hover:bg-slate-100 flex items-center gap-1"
              >
                Next <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Edit Student Profile Modal */}
      {editStudentModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="font-bold text-navy-950 text-sm">Edit Student Profile</h3>
              <button onClick={() => setEditStudentModalOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-4 h-4" />
              </button>
            </div>

            {editStudentError && (
              <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-xl">
                {editStudentError}
              </div>
            )}

            <form onSubmit={handleSaveStudent} className="space-y-3 text-xs">
              <div>
                <label className="block font-bold text-slate-700 mb-1">Full Name</label>
                <input
                  type="text"
                  required
                  value={editStudentForm.name}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, name: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-xs"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1">Email</label>
                <input
                  type="email"
                  required
                  value={editStudentForm.email}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, email: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-xs"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1">Phone</label>
                <input
                  type="text"
                  value={editStudentForm.phone}
                  onChange={(e) => setEditStudentForm({ ...editStudentForm, phone: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Department</label>
                  <input
                    type="text"
                    value={editStudentForm.department}
                    onChange={(e) => setEditStudentForm({ ...editStudentForm, department: e.target.value, branch: e.target.value })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-xs"
                  />
                </div>
                <div>
                  <label className="block font-bold text-slate-700 mb-1">Semester</label>
                  <input
                    type="number"
                    min={1}
                    max={8}
                    value={editStudentForm.semester}
                    onChange={(e) => setEditStudentForm({ ...editStudentForm, semester: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-lg text-xs"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  onClick={() => setEditStudentModalOpen(false)}
                  className="px-4 py-2 text-slate-600 hover:bg-slate-100 rounded-lg font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={savingStudent}
                  className="px-4 py-2 bg-amber-400 hover:bg-amber-500 text-navy-950 font-bold rounded-lg shadow-sm flex items-center gap-1.5"
                >
                  {savingStudent ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : null}
                  <span>Save Changes</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Password Reset Modal */}
      {resetModalOpen && tempPasswordData && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-sm w-full p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="font-bold text-navy-950 text-sm flex items-center gap-1.5">
                <KeyRound className="w-4 h-4 text-amber-500" />
                Temporary Password Generated
              </h3>
              <button onClick={() => setResetModalOpen(false)} className="text-slate-400 hover:text-slate-600">
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="p-4 bg-amber-50 rounded-xl border border-amber-200 space-y-2 text-xs">
              <p className="text-amber-900 font-semibold">Share these temporary credentials with the student:</p>
              <div className="space-y-1 font-mono text-xs bg-white p-3 rounded-lg border border-amber-300">
                <div><b>USN:</b> {tempPasswordData.usn}</div>
                <div><b>Temp Password:</b> <span className="text-amber-700 font-bold">{tempPasswordData.temporary_password}</span></div>
              </div>
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => copyToClipboard(`USN: ${tempPasswordData.usn}\nPassword: ${tempPasswordData.temporary_password}`)}
                className="flex-1 py-2 bg-navy-950 hover:bg-navy-900 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied ? 'Copied!' : 'Copy Credentials'}</span>
              </button>
              <button
                type="button"
                onClick={() => setResetModalOpen(false)}
                className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-xl text-xs font-semibold"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};

export default StudentsPage;
