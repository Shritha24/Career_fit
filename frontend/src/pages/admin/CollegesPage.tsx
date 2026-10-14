import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../../services/api';
import { Building2, Plus, Users, Mail, Phone, Calendar, Shield, X, Loader2, CheckCircle2, AlertCircle, ChevronRight, Layers } from 'lucide-react';

export const CollegesPage: React.FC = () => {
  const [colleges, setColleges] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);

  // Form State
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [address, setAddress] = useState('');
  const [academicYear, setAcademicYear] = useState('2026-2027');
  const [tpoName, setTpoName] = useState('');
  const [tpoEmail, setTpoEmail] = useState('');
  const [tpoPhone, setTpoPhone] = useState('');
  const [tpoUsername, setTpoUsername] = useState('');
  const [tpoPassword, setTpoPassword] = useState('');

  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    fetchColleges();
  }, []);

  const fetchColleges = async () => {
    try {
      const res = await api.get('/colleges');
      if (res.data.success) {
        setColleges(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch colleges:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateCollege = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    setSuccessMsg(null);
    setSubmitting(true);

    try {
      const payload = {
        name,
        code: code.toUpperCase(),
        address,
        academic_year: academicYear,
        tpo_name: tpoName,
        tpo_email: tpoEmail,
        tpo_phone: tpoPhone,
        tpo_username: tpoUsername,
        tpo_initial_password: tpoPassword,
      };

      const res = await api.post('/colleges', payload);
      if (res.data.success) {
        setSuccessMsg(`College '${name}' and TPO account created successfully!`);
        fetchColleges();
        setTimeout(() => {
          setModalOpen(false);
          resetForm();
        }, 1200);
      }
    } catch (err: any) {
      setFormError(err.response?.data?.message || err.response?.data?.detail || 'Failed to create college');
    } finally {
      setSubmitting(false);
    }
  };

  const resetForm = () => {
    setName('');
    setCode('');
    setAddress('');
    setAcademicYear('2026-2027');
    setTpoName('');
    setTpoEmail('');
    setTpoPhone('');
    setTpoUsername('');
    setTpoPassword('');
    setFormError(null);
    setSuccessMsg(null);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-slate-200">
        <div>
          <div className="flex items-center space-x-2">
            <span className="px-2.5 py-0.5 bg-amber-400 text-slate-950 font-black text-xs rounded uppercase tracking-wider">
              Stage 1 & 2
            </span>
            <span className="text-xs font-semibold text-slate-500">Institution & TPO Provisioning</span>
          </div>
          <h1 className="text-2xl font-black text-slate-900 mt-1 tracking-tight">Colleges & TPO Accounts</h1>
          <p className="text-xs text-slate-600 mt-0.5">Manage institutional partners with isolated multi-tenant data boundaries</p>
        </div>

        <button
          onClick={() => {
            resetForm();
            setModalOpen(true);
          }}
          className="px-4 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all"
        >
          <Plus className="w-4 h-4 mr-1.5" />
          Create New College
        </button>
      </div>

      {/* College List */}
      {loading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="w-8 h-8 text-amber-500 animate-spin" />
        </div>
      ) : colleges.length === 0 ? (
        <div className="p-12 text-center bg-white rounded-2xl border border-slate-200 shadow-sm">
          <Building2 className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-900">No Colleges Registered Yet</h3>
          <p className="text-xs text-slate-500 mt-1">Click the 'Create New College' button above to onboard an institution.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {colleges.map((col) => (
            <div key={col.id} className="p-6 rounded-2xl bg-white border border-slate-200 shadow-sm hover:shadow-md transition-shadow">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="px-2.5 py-0.5 rounded text-xs font-mono font-black bg-amber-100 text-amber-900 border border-amber-300">
                      {col.code}
                    </span>
                    <span className="text-xs text-slate-500 font-medium flex items-center">
                      <Calendar className="w-3.5 h-3.5 mr-1 text-slate-400" />
                      {col.academic_year}
                    </span>
                  </div>
                  <h3 className="text-lg font-black text-slate-900 mt-2">{col.name}</h3>
                  {col.address && <p className="text-xs text-slate-500 mt-1">{col.address}</p>}
                </div>

                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-center min-w-16">
                  <div className="text-xl font-black text-slate-900">{col.student_count || 0}</div>
                  <div className="text-[10px] text-slate-500 font-bold uppercase">Students</div>
                </div>
              </div>

              {/* TPO Info */}
              <div className="mt-6 pt-4 border-t border-slate-100 grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-bold">TPO In-Charge</span>
                  <div className="text-slate-800 font-bold mt-0.5">{col.tpo_name || 'N/A'}</div>
                </div>
                <div>
                  <span className="text-[10px] text-slate-400 uppercase font-bold">Contact Email</span>
                  <div className="text-slate-700 font-mono mt-0.5 truncate flex items-center">
                    <Mail className="w-3 h-3 mr-1 text-slate-400 shrink-0" />
                    <span className="truncate">{col.tpo_email || 'N/A'}</span>
                  </div>
                </div>
              </div>

              {/* Workspace CTA Button */}
              <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between">
                <span className="text-[11px] text-slate-400 font-medium flex items-center">
                  <Layers className="w-3.5 h-3.5 mr-1 text-amber-500" />
                  Post-Exam Workspace
                </span>
                <Link
                  to={`/admin/colleges/${col.id}/workspace`}
                  className="px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs rounded-xl flex items-center space-x-1.5 transition-all shadow-sm group"
                >
                  <span>Open Workspace</span>
                  <ChevronRight className="w-3.5 h-3.5 text-amber-400 group-hover:translate-x-0.5 transition-transform" />
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal: Create College */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-xs">
          <div className="w-full max-w-2xl bg-white border border-slate-200 rounded-3xl p-6 md:p-8 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 mb-6 border-b border-slate-200">
              <div className="flex items-center space-x-3">
                <div className="p-2 rounded-xl bg-amber-100 text-amber-900 border border-amber-200">
                  <Building2 className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="text-lg font-black text-slate-900">Create New College & TPO</h3>
                  <p className="text-xs text-slate-500">Provisions isolated multi-tenant partition and TPO credentials</p>
                </div>
              </div>
              <button onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-slate-700 p-1">
                <X className="w-5 h-5" />
              </button>
            </div>

            {formError && (
              <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 font-medium flex items-start">
                <AlertCircle className="w-4 h-4 mr-2 shrink-0 mt-0.5 text-rose-600" />
                <span>{formError}</span>
              </div>
            )}

            {successMsg && (
              <div className="mb-6 p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-medium flex items-start">
                <CheckCircle2 className="w-4 h-4 mr-2 shrink-0 mt-0.5 text-emerald-600" />
                <span>{successMsg}</span>
              </div>
            )}

            <form onSubmit={handleCreateCollege} className="space-y-6">
              {/* College Information */}
              <div>
                <h4 className="text-xs font-black text-slate-800 uppercase tracking-wider mb-3">1. College Details</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="sm:col-span-2">
                    <label className="block text-xs font-bold text-slate-700 mb-1">College Name *</label>
                    <input
                      type="text"
                      required
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="e.g. Genesis Institute of Technology"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1">Unique College ID *</label>
                    <input
                      type="text"
                      required
                      value={code}
                      onChange={(e) => setCode(e.target.value.toUpperCase())}
                      placeholder="e.g. COL001"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-mono font-bold"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1">Academic Year *</label>
                    <input
                      type="text"
                      required
                      value={academicYear}
                      onChange={(e) => setAcademicYear(e.target.value)}
                      placeholder="2026-2027"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
                    />
                  </div>

                  <div className="sm:col-span-2">
                    <label className="block text-xs font-bold text-slate-700 mb-1">Address / Campus</label>
                    <input
                      type="text"
                      value={address}
                      onChange={(e) => setAddress(e.target.value)}
                      placeholder="Electronic City, Bangalore"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
                    />
                  </div>
                </div>
              </div>

              {/* TPO Credentials */}
              <div className="pt-4 border-t border-slate-200">
                <h4 className="text-xs font-black text-slate-800 uppercase tracking-wider mb-3">2. TPO Officer & Credentials</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1">TPO Full Name *</label>
                    <input
                      type="text"
                      required
                      value={tpoName}
                      onChange={(e) => setTpoName(e.target.value)}
                      placeholder="Dr. Vikram Sen"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1">TPO Email Address *</label>
                    <input
                      type="email"
                      required
                      value={tpoEmail}
                      onChange={(e) => setTpoEmail(e.target.value)}
                      placeholder="tpo@genesis.edu"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1">TPO Login Username *</label>
                    <input
                      type="text"
                      required
                      value={tpoUsername}
                      onChange={(e) => setTpoUsername(e.target.value)}
                      placeholder="tpo_col001"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-mono font-bold"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold text-slate-700 mb-1">TPO Initial Password *</label>
                    <input
                      type="password"
                      required
                      value={tpoPassword}
                      onChange={(e) => setTpoPassword(e.target.value)}
                      placeholder="••••••••"
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-300 rounded-xl text-xs text-slate-900 placeholder-slate-400 outline-none focus:border-amber-500 font-medium"
                    />
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-end space-x-3 pt-4 border-t border-slate-200">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2 text-xs font-bold text-slate-500 hover:text-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-6 py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs rounded-xl shadow-md shadow-amber-400/20 flex items-center transition-all disabled:opacity-50"
                >
                  {submitting ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Provisioning...
                    </>
                  ) : (
                    'Create College & TPO'
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
