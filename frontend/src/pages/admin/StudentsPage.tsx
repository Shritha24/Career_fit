import React, { useEffect, useState } from 'react';
import api, { downloadAuthenticatedFile } from '../../services/api';
import {
  Users,
  UploadCloud,
  FileSpreadsheet,
  Search,
  CheckCircle2,
  AlertCircle,
  XCircle,
  Building2,
  Loader2,
  Download,
  Filter,
  Sparkles,
  FileText,
  KeyRound,
  Edit,
  Copy,
  Check,
  Lock
} from 'lucide-react';

export const StudentsPage: React.FC = () => {
  const [colleges, setColleges] = useState<any[]>([]);
  const [selectedCollegeId, setSelectedCollegeId] = useState<number | null>(null);
  const [students, setStudents] = useState<any[]>([]);
  const [loadingStudents, setLoadingStudents] = useState(false);
  const [search, setSearch] = useState('');

  // Upload State
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [validating, setValidating] = useState(false);
  const [importing, setImporting] = useState(false);
  const [validationResult, setValidationResult] = useState<any | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [importSuccess, setImportSuccess] = useState<string | null>(null);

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
    fetchColleges();
  }, []);

  useEffect(() => {
    if (selectedCollegeId) {
      fetchStudents(selectedCollegeId);
    }
  }, [selectedCollegeId, search]);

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

  const fetchStudents = async (colId: number) => {
    setLoadingStudents(true);
    try {
      const res = await api.get(`/colleges/${colId}/students`, {
        params: { search: search.trim() || undefined }
      });
      if (res.data.success) {
        setStudents(res.data.data.students || []);
      }
    } catch (err) {
      console.error('Failed to fetch students:', err);
    } finally {
      setLoadingStudents(false);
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
        if (selectedCollegeId) fetchStudents(selectedCollegeId);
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
        if (selectedCollegeId) fetchStudents(selectedCollegeId);
      }
    } catch (err: any) {
      setBannerMsg({ type: 'error', text: err.response?.data?.message || 'Failed to reset student password' });
    } finally {
      setResettingPassword(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleValidateFile = async () => {
    if (!file || !selectedCollegeId) return;
    setValidating(true);
    setUploadError(null);
    setValidationResult(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('preview_only', 'true');

    try {
      const res = await api.post(`/colleges/${selectedCollegeId}/students/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      if (res.data.success) {
        setValidationResult(res.data.data);
      }
    } catch (err: any) {
      setUploadError(err.response?.data?.message || err.response?.data?.detail || 'Failed to validate uploaded file');
    } finally {
      setValidating(false);
    }
  };

  const handleCommitImport = async () => {
    if (!file || !selectedCollegeId) return;
    setImporting(true);
    setUploadError(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('preview_only', 'false');

    try {
      const res = await api.post(`/colleges/${selectedCollegeId}/students/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      if (res.data.success) {
        setImportSuccess(res.data.message);
        if (selectedCollegeId) fetchStudents(selectedCollegeId);
        setTimeout(() => {
          setUploadModalOpen(false);
          setFile(null);
          setValidationResult(null);
          setImportSuccess(null);
        }, 1500);
      }
    } catch (err: any) {
      setUploadError(err.response?.data?.message || err.response?.data?.detail || 'Failed to import students');
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Student Master
            </span>
            <span className="text-xs font-semibold text-slate-500">Candidate Identity & Access Management</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Student Directory & Account Security</h1>
          <p className="text-xs text-slate-600 mt-0.5">Manage student profiles, password resets, onboarding credentials, and batch associations.</p>
        </div>

        <button
          onClick={() => {
            setFile(null);
            setValidationResult(null);
            setUploadError(null);
            setImportSuccess(null);
            setUploadModalOpen(true);
          }}
          className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all"
        >
          <UploadCloud className="w-4 h-4 mr-2" />
          Bulk Upload Students (.xlsx / .csv)
        </button>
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

      {/* College Selector & Filter Bar */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-4 rounded-2xl bg-white border border-slate-200 shadow-sm">
        <div className="flex items-center space-x-3 w-full md:w-auto">
          <Building2 className="w-5 h-5 text-amber-800 shrink-0" />
          <div className="w-full md:w-80">
            <select
              value={selectedCollegeId || ''}
              onChange={(e) => setSelectedCollegeId(Number(e.target.value))}
              className="w-full px-3 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs font-bold text-slate-900 outline-none focus:border-amber-500"
            >
              {colleges.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.code})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="relative w-full md:w-80">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search candidate USN, name, email..."
            className="w-full pl-9 pr-4 py-2 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 font-medium outline-none focus:border-amber-500"
          />
        </div>
      </div>

      {/* Students Data Table */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm">
        {loadingStudents ? (
          <div className="flex justify-center py-16">
            <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
          </div>
        ) : students.length === 0 ? (
          <div className="p-12 text-center">
            <Users className="w-12 h-12 text-slate-300 mx-auto mb-3" />
            <h3 className="text-base font-bold text-slate-900">No Students Found</h3>
            <p className="text-xs text-slate-500 mt-1">Upload a student CSV or XLSX to associate candidates with this college.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50 border-b border-slate-200 text-[11px] font-black text-slate-600 uppercase tracking-wider">
                  <th className="py-3.5 px-4">Student ID & USN</th>
                  <th className="py-3.5 px-4">Name</th>
                  <th className="py-3.5 px-4">Department & Sem</th>
                  <th className="py-3.5 px-4">Email & Phone</th>
                  <th className="py-3.5 px-4">Security / Status</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-xs">
                {students.map((st) => (
                  <tr key={st.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3.5 px-4">
                      <span className="font-mono font-bold text-slate-900">{st.student_code}</span>
                      <div className="text-[11px] font-mono text-amber-800 font-bold">{st.usn}</div>
                    </td>
                    <td className="py-3.5 px-4 font-bold text-slate-900">{st.name}</td>
                    <td className="py-3.5 px-4 text-slate-700 font-medium">
                      <div>{st.department}</div>
                      <div className="text-[11px] text-slate-400">Sem {st.semester} • Sec {st.section || 'A'}</div>
                    </td>
                    <td className="py-3.5 px-4 text-slate-700 font-mono text-[11px]">
                      <div>{st.email}</div>
                      <div className="text-slate-400">{st.phone || 'N/A'}</div>
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex flex-col gap-1">
                        <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-bold w-fit ${
                          st.is_active !== false ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'
                        }`}>
                          {st.is_active !== false ? 'Active' : 'Inactive'}
                        </span>
                        {st.must_change_password && (
                          <span className="text-[10px] text-amber-700 font-semibold">Change Required</span>
                        )}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => handleOpenEditStudent(st)}
                          className="px-2.5 py-1 text-xs font-semibold text-slate-700 bg-slate-100 hover:bg-slate-200 border border-slate-200 rounded-lg inline-flex items-center gap-1 transition-colors"
                          title="Edit Student Details"
                        >
                          <Edit className="w-3.5 h-3.5 text-slate-600" />
                          Edit
                        </button>
                        <button
                          onClick={() => handleResetStudentPassword(st.id, st.name)}
                          className="px-2.5 py-1 text-xs font-bold text-amber-950 bg-amber-400 hover:bg-amber-300 rounded-lg inline-flex items-center gap-1 transition-colors shadow-xs"
                          title="Reset Password"
                        >
                          <KeyRound className="w-3.5 h-3.5 text-slate-950" />
                          Reset PW
                        </button>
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

      {/* Modal: Upload & Validation Preview */}
      {uploadModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-xs">
          <div className="w-full max-w-3xl bg-white border border-slate-200 rounded-3xl p-6 md:p-8 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 mb-4 border-b border-slate-200">
              <div>
                <h3 className="text-lg font-black text-slate-900">Upload & Validate Student Data</h3>
                <p className="text-xs text-slate-500">
                  Target College: <span className="font-bold text-amber-800">{colleges.find(c => c.id === selectedCollegeId)?.name}</span>
                </p>
              </div>
              <button onClick={() => setUploadModalOpen(false)} className="text-slate-400 hover:text-slate-700">
                <XCircle className="w-5 h-5" />
              </button>
            </div>

            {uploadError && (
              <div className="mb-4 p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium flex items-start">
                <AlertCircle className="w-4 h-4 mr-2 shrink-0 mt-0.5 text-rose-600" />
                <span>{uploadError}</span>
              </div>
            )}

            {importSuccess && (
              <div className="mb-4 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-medium flex items-start">
                <CheckCircle2 className="w-4 h-4 mr-2 shrink-0 mt-0.5 text-emerald-600" />
                <span>{importSuccess}</span>
              </div>
            )}

            {/* File Dropzone & Template Helpers */}
            <div className="p-6 border-2 border-dashed border-slate-300 hover:border-amber-400 rounded-2xl text-center bg-slate-50 mb-6 transition-colors">
              <FileSpreadsheet className="w-10 h-10 text-amber-600 mx-auto mb-3" />
              <p className="text-xs font-bold text-slate-800">
                {file ? file.name : 'Select CSV or Excel (.xlsx) file containing student records'}
              </p>
              <p className="text-[11px] text-slate-500 mt-1">
                Required Columns: <code className="text-slate-900 font-bold font-mono">name, usn, email, department, semester</code>
              </p>

              <div className="flex flex-wrap items-center justify-center gap-2 mt-4">
                <input
                  type="file"
                  accept=".csv, .xlsx, .xls"
                  onChange={(e) => {
                    if (e.target.files?.[0]) {
                      setFile(e.target.files[0]);
                      setValidationResult(null);
                    }
                  }}
                  className="hidden"
                  id="file-upload"
                />
                <label
                  htmlFor="file-upload"
                  className="inline-flex items-center px-4 py-2 bg-slate-900 hover:bg-slate-800 text-xs font-bold text-white rounded-xl cursor-pointer transition-colors shadow-sm"
                >
                  Choose File
                </label>

                <button
                  type="button"
                  onClick={() => downloadAuthenticatedFile('/admin/templates/download/student_master_template.xlsx', 'student_master_template.xlsx')}
                  className="inline-flex items-center px-3.5 py-2 bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 text-xs font-bold rounded-xl shadow-xs transition-colors cursor-pointer"
                >
                  <Download className="w-3.5 h-3.5 mr-1.5 text-amber-500" />
                  Download Template (.xlsx)
                </button>

                <button
                  type="button"
                  onClick={() => downloadAuthenticatedFile('/admin/templates/download/student_master_sample.xlsx', 'student_master_sample.xlsx')}
                  className="inline-flex items-center px-3.5 py-2 bg-white hover:bg-slate-100 text-slate-800 border border-slate-300 text-xs font-bold rounded-xl shadow-xs transition-colors cursor-pointer"
                >
                  <FileText className="w-3.5 h-3.5 mr-1.5 text-emerald-600" />
                  Download Sample Data (.xlsx)
                </button>
              </div>
            </div>

            {/* Validation Preview Table */}
            {validationResult && (
              <div className="space-y-4 mb-6">
                <div className="grid grid-cols-3 gap-3">
                  <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-center">
                    <div className="text-base font-black text-slate-900">{validationResult.total_rows}</div>
                    <div className="text-[10px] text-slate-500 uppercase font-bold">Total Rows</div>
                  </div>
                  <div className="p-3 bg-emerald-50 rounded-xl border border-emerald-200 text-center">
                    <div className="text-base font-black text-emerald-700">{validationResult.valid_rows_count}</div>
                    <div className="text-[10px] text-emerald-800 uppercase font-bold">Valid Records</div>
                  </div>
                  <div className="p-3 bg-rose-50 rounded-xl border border-rose-200 text-center">
                    <div className="text-base font-black text-rose-700">{validationResult.invalid_rows_count}</div>
                    <div className="text-[10px] text-rose-800 uppercase font-bold">Invalid / Duplicate</div>
                  </div>
                </div>

                {validationResult.errors && validationResult.errors.length > 0 && (
                  <div className="p-4 bg-rose-50 border border-rose-200 rounded-2xl max-h-40 overflow-y-auto space-y-1">
                    <p className="text-xs font-black text-rose-800 uppercase tracking-wider">Validation Errors Found:</p>
                    {validationResult.errors.map((err: any, idx: number) => (
                      <p key={idx} className="text-xs text-rose-700">
                        Row {err.row}: {err.message}
                      </p>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div className="flex justify-end gap-3 pt-4 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setUploadModalOpen(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-100 rounded-xl"
              >
                Cancel
              </button>
              {!validationResult ? (
                <button
                  type="button"
                  onClick={handleValidateFile}
                  disabled={!file || validating}
                  className="px-5 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md flex items-center gap-2 disabled:opacity-50"
                >
                  {validating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                  Validate Records
                </button>
              ) : (
                <button
                  type="button"
                  onClick={handleCommitImport}
                  disabled={importing || validationResult.valid_rows_count === 0}
                  className="px-5 py-2.5 bg-emerald-500 hover:bg-emerald-600 text-white font-black text-xs rounded-xl shadow-md flex items-center gap-2 disabled:opacity-50"
                >
                  {importing ? <Loader2 className="w-4 h-4 animate-spin" /> : <UploadCloud className="w-4 h-4" />}
                  Import {validationResult.valid_rows_count} Students
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
