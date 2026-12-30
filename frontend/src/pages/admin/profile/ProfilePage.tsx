import React, { useState, useEffect } from 'react';
import { useAuth } from '../../../context/AuthContext';
import { useNavigate } from 'react-router-dom';
import api from '../../../services/api';
import { User, Mail, Shield, Save, Key, UserPlus, Trash2, Edit2, Phone, X, Eye, EyeOff, CheckCircle2 } from 'lucide-react';

const emptyInvite = { full_name: '', username: '', email: '', phone: '' };

export const ProfilePage: React.FC = () => {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'profile' | 'admins'>('profile');
  const [admins, setAdmins] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [profile, setProfile] = useState<any>(null);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({ full_name: '', email: '', phone: '' });
  const [msg, setMsg] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Invite modal
  const [showInvite, setShowInvite] = useState(false);
  const [inviteForm, setInviteForm] = useState(emptyInvite);
  const [inviting, setInviting] = useState(false);
  const [generatedPw, setGeneratedPw] = useState<string | null>(null);

  // View modal
  const [viewing, setViewing] = useState<any>(null);
  const [viewLoading, setViewLoading] = useState(false);

  // Delete confirm
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const fetchProfile = async () => {
    try {
      const res = await api.get('/admin/me');
      if (res.data.success) {
        setProfile(res.data.data);
        setForm({
          full_name: res.data.data.full_name || '',
          email: res.data.data.email || '',
          phone: res.data.data.phone || '',
        });
      }
    } catch (err) {
      console.error('Failed to load profile:', err);
    }
  };

  const fetchAdmins = async () => {
    setLoading(true);
    try {
      const res = await api.get('/admin/users');
      if (res.data.success) setAdmins(res.data.data);
    } catch (err) {
      console.error('Failed to load admins:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchProfile(); }, []);
  useEffect(() => { if (activeTab === 'admins') fetchAdmins(); }, [activeTab]);

  const handleSaveProfile = async () => {
    setSaving(true);
    setMsg(null);
    try {
      const res = await api.put('/admin/me', form);
      if (res.data.success) {
        setProfile(res.data.data);
        setEditing(false);
        setMsg({ type: 'success', text: 'Profile updated successfully.' });
      } else {
        setMsg({ type: 'error', text: res.data.message || 'Failed to update profile.' });
      }
    } catch (err: any) {
      setMsg({ type: 'error', text: err.response?.data?.detail || err.response?.data?.message || 'Failed to update profile.' });
    } finally {
      setSaving(false);
    }
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setInviting(true);
    setMsg(null);
    try {
      const res = await api.post('/admin/users', inviteForm);
      if (res.data.success) {
        setGeneratedPw(res.data.data.temporary_password);
        setInviteForm(emptyInvite);
        fetchAdmins();
      } else {
        setMsg({ type: 'error', text: res.data.message || 'Failed to create admin.' });
      }
    } catch (err: any) {
      setMsg({ type: 'error', text: err.response?.data?.detail || err.response?.data?.message || 'Failed to create admin.' });
    } finally {
      setInviting(false);
    }
  };

  const handleView = async (adminId: number) => {
    setViewLoading(true);
    setViewing(null);
    try {
      const res = await api.get(`/admin/users/${adminId}`);
      if (res.data.success) setViewing(res.data.data);
    } catch (err: any) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to load admin details.' });
    } finally {
      setViewLoading(false);
    }
  };

  const handleDelete = async (adminId: number) => {
    try {
      const res = await api.delete(`/admin/users/${adminId}`);
      if (res.data.success) {
        setDeletingId(null);
        fetchAdmins();
        setMsg({ type: 'success', text: 'Admin account deleted.' });
      } else {
        setMsg({ type: 'error', text: res.data.message || 'Failed to delete admin.' });
      }
    } catch (err: any) {
      setMsg({ type: 'error', text: err.response?.data?.detail || err.response?.data?.message || 'Failed to delete admin.' });
    }
  };

  const copyPw = async () => {
    if (generatedPw) {
      try { await navigator.clipboard.writeText(generatedPw); } catch {}
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-black text-slate-900">Account Management</h1>
        <div className="flex bg-slate-200 p-1 rounded-xl">
          <button
            onClick={() => setActiveTab('profile')}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              activeTab === 'profile' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            My Profile
          </button>
          <button
            onClick={() => setActiveTab('admins')}
            className={`px-4 py-2 rounded-lg text-sm font-bold transition-all ${
              activeTab === 'admins' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Manage Admins
          </button>
        </div>
      </div>

      {msg && (
        <div className={`px-4 py-3 rounded-xl text-sm font-medium ${msg.type === 'success' ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-rose-50 text-rose-800 border border-rose-200'}`}>
          {msg.text}
        </div>
      )}

      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden">
        {activeTab === 'profile' ? (
          <div className="p-8">
            <div className="flex items-center space-x-4 mb-8">
              <div className="w-16 h-16 bg-amber-100 rounded-full flex items-center justify-center text-amber-700">
                <User className="w-8 h-8" />
              </div>
              <div>
                <h2 className="text-xl font-bold">{profile?.full_name || user?.full_name}</h2>
                <p className="text-sm text-slate-500">{(profile?.role || user?.role || 'admin').toUpperCase()}</p>
              </div>
            </div>

            <div className="grid gap-6">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <label className="text-xs font-bold text-slate-500 uppercase">Username</label>
                  <p className="font-medium p-3 bg-slate-50 rounded-lg">{profile?.username || user?.username}</p>
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-bold text-slate-500 uppercase">Email</label>
                  {editing ? (
                    <input
                      type="email"
                      value={form.email}
                      onChange={(e) => setForm({ ...form, email: e.target.value })}
                      className="w-full font-medium p-3 bg-white border border-slate-300 rounded-lg focus:border-amber-500 outline-none"
                    />
                  ) : (
                    <p className="font-medium p-3 bg-slate-50 rounded-lg">{profile?.email || user?.email || 'N/A'}</p>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <label className="text-xs font-bold text-slate-500 uppercase">Full Name</label>
                  {editing ? (
                    <input
                      type="text"
                      value={form.full_name}
                      onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                      className="w-full font-medium p-3 bg-white border border-slate-300 rounded-lg focus:border-amber-500 outline-none"
                    />
                  ) : (
                    <p className="font-medium p-3 bg-slate-50 rounded-lg">{profile?.full_name || 'N/A'}</p>
                  )}
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-bold text-slate-500 uppercase">Phone / Mobile</label>
                  {editing ? (
                    <input
                      type="tel"
                      value={form.phone}
                      onChange={(e) => setForm({ ...form, phone: e.target.value })}
                      className="w-full font-medium p-3 bg-white border border-slate-300 rounded-lg focus:border-amber-500 outline-none"
                    />
                  ) : (
                    <p className="font-medium p-3 bg-slate-50 rounded-lg">{profile?.phone || 'N/A'}</p>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <label className="text-xs font-bold text-slate-500 uppercase">Must Change Password</label>
                  <p className="font-medium p-3 bg-slate-50 rounded-lg">{profile?.must_change_password ? 'Yes' : 'No'}</p>
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-bold text-slate-500 uppercase">Last Login</label>
                  <p className="font-medium p-3 bg-slate-50 rounded-lg">{profile?.last_login_at ? new Date(profile.last_login_at).toLocaleString() : 'N/A'}</p>
                </div>
              </div>
            </div>

            <div className="flex items-center space-x-3 mt-8">
              {editing ? (
                <>
                  <button
                    onClick={handleSaveProfile}
                    disabled={saving}
                    className="flex items-center px-4 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold rounded-lg transition-all disabled:opacity-50"
                  >
                    <Save className="w-4 h-4 mr-2" />
                    {saving ? 'Saving...' : 'Save Changes'}
                  </button>
                  <button
                    onClick={() => { setEditing(false); setForm({ full_name: profile?.full_name || '', email: profile?.email || '', phone: profile?.phone || '' }); }}
                    className="flex items-center px-4 py-2 bg-slate-200 hover:bg-slate-300 text-slate-700 text-xs font-bold rounded-lg transition-all"
                  >
                    Cancel
                  </button>
                </>
              ) : (
                <>
                  <button
                    onClick={() => setEditing(true)}
                    className="flex items-center px-4 py-2 bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-lg transition-all"
                  >
                    <Edit2 className="w-4 h-4 mr-2" />
                    Edit Profile
                  </button>
                  <button
                    onClick={() => navigate('/change-password')}
                    className="flex items-center px-4 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold rounded-lg transition-all"
                  >
                    <Key className="w-4 h-4 mr-2" />
                    Change Password
                  </button>
                </>
              )}
            </div>
          </div>
        ) : (
          <div className="p-8">
            <div className="flex justify-between items-center mb-6">
              <h3 className="font-bold text-lg">Platform Administrators</h3>
              <button
                onClick={() => { setShowInvite(true); setGeneratedPw(null); setInviteForm(emptyInvite); }}
                className="flex items-center px-4 py-2 bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold rounded-lg transition-all"
              >
                <UserPlus className="w-4 h-4 mr-2" />
                Invite New Admin
              </button>
            </div>

            {loading ? (
              <p className="text-sm text-slate-500">Loading...</p>
            ) : (
              <div className="border border-slate-200 rounded-xl overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50 text-slate-500">
                    <tr>
                      <th className="px-4 py-3 text-left">Username</th>
                      <th className="px-4 py-3 text-left">Name</th>
                      <th className="px-4 py-3 text-left">Email</th>
                      <th className="px-4 py-3 text-left">Status</th>
                      <th className="px-4 py-3 text-left">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {admins.map(a => (
                      <tr key={a.id}>
                        <td className="px-4 py-3 font-medium">{a.username}</td>
                        <td className="px-4 py-3">{a.full_name || '—'}</td>
                        <td className="px-4 py-3">{a.email}</td>
                        <td className="px-4 py-3">
                          <span className={`text-xs font-bold px-2 py-1 rounded ${a.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-rose-100 text-rose-700'}`}>
                            {a.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </td>
                        <td className="px-4 py-3 flex space-x-2">
                          <button
                            onClick={() => handleView(a.id)}
                            className="px-3 py-1.5 text-xs font-bold rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700"
                          >
                            View
                          </button>
                          <button
                            onClick={() => setDeletingId(a.id)}
                            className="px-3 py-1.5 text-xs font-bold rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-600"
                          >
                            Delete
                          </button>
                        </td>
                      </tr>
                    ))}
                    {admins.length === 0 && (
                      <tr><td colSpan={5} className="px-4 py-6 text-center text-slate-400">No administrators found.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Invite Modal */}
      {showInvite && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold">Invite New Admin</h3>
              <button onClick={() => setShowInvite(false)} className="p-1 hover:bg-slate-100 rounded"><X className="w-4 h-4" /></button>
            </div>

            {generatedPw ? (
              <div className="space-y-4">
                <div className="p-4 bg-emerald-50 border border-emerald-200 rounded-xl">
                  <p className="text-sm font-bold text-emerald-800 mb-2 flex items-center">
                    <CheckCircle2 className="w-4 h-4 mr-2" /> Admin account created.
                  </p>
                  <p className="text-xs text-emerald-700 mb-3">
                    Share this temporary password with the new admin. It will NOT be shown again. The new admin must change it on first login.
                  </p>
                  <div className="flex items-center space-x-2">
                    <code className="flex-1 p-2 bg-white border border-emerald-200 rounded font-mono text-sm break-all">{generatedPw}</code>
                    <button onClick={copyPw} className="px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold rounded-lg">Copy</button>
                  </div>
                </div>
                <button
                  onClick={() => { setShowInvite(false); setGeneratedPw(null); }}
                  className="w-full py-2.5 bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-lg"
                >
                  Done
                </button>
              </div>
            ) : (
              <form onSubmit={handleInvite} className="space-y-3">
                <div>
                  <label className="text-xs font-bold text-slate-500 uppercase">Full Name</label>
                  <input required type="text" value={inviteForm.full_name}
                    onChange={(e) => setInviteForm({ ...inviteForm, full_name: e.target.value })}
                    className="w-full mt-1 p-2.5 border border-slate-300 rounded-lg text-sm focus:border-amber-500 outline-none" />
                </div>
                <div>
                  <label className="text-xs font-bold text-slate-500 uppercase">Username</label>
                  <input required type="text" value={inviteForm.username}
                    onChange={(e) => setInviteForm({ ...inviteForm, username: e.target.value })}
                    className="w-full mt-1 p-2.5 border border-slate-300 rounded-lg text-sm focus:border-amber-500 outline-none" />
                </div>
                <div>
                  <label className="text-xs font-bold text-slate-500 uppercase">Email</label>
                  <input required type="email" value={inviteForm.email}
                    onChange={(e) => setInviteForm({ ...inviteForm, email: e.target.value })}
                    className="w-full mt-1 p-2.5 border border-slate-300 rounded-lg text-sm focus:border-amber-500 outline-none" />
                </div>
                <div>
                  <label className="text-xs font-bold text-slate-500 uppercase">Phone / Mobile</label>
                  <input type="tel" value={inviteForm.phone}
                    onChange={(e) => setInviteForm({ ...inviteForm, phone: e.target.value })}
                    className="w-full mt-1 p-2.5 border border-slate-300 rounded-lg text-sm focus:border-amber-500 outline-none" />
                </div>
                <p className="text-xs text-slate-500 italic">
                  A temporary password will be generated by the system. The new admin must change it on first login.
                </p>
                <button
                  type="submit"
                  disabled={inviting}
                  className="w-full py-2.5 bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold rounded-lg transition-all disabled:opacity-50"
                >
                  {inviting ? 'Creating...' : 'Create Admin & Generate Password'}
                </button>
              </form>
            )}
          </div>
        </div>
      )}

      {/* View Modal */}
      {viewing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold">Admin Details</h3>
              <button onClick={() => setViewing(null)} className="p-1 hover:bg-slate-100 rounded"><X className="w-4 h-4" /></button>
            </div>
            <div className="space-y-3 text-sm">
              {[
                ['ID', viewing.id],
                ['Username', viewing.username],
                ['Full Name', viewing.full_name || '—'],
                ['Email', viewing.email],
                ['Phone', viewing.phone || '—'],
                ['Role', viewing.role],
                ['Status', viewing.is_active ? 'Active' : 'Inactive'],
                ['Must Change Password', viewing.must_change_password ? 'Yes' : 'No'],
                ['Last Login', viewing.last_login_at ? new Date(viewing.last_login_at).toLocaleString() : 'Never'],
                ['Created', viewing.created_at ? new Date(viewing.created_at).toLocaleString() : '—'],
              ].map(([label, val]) => (
                <div key={String(label)} className="flex justify-between border-b border-slate-100 pb-2">
                  <span className="text-slate-500 font-medium">{label}</span>
                  <span className="font-bold text-slate-900">{String(val)}</span>
                </div>
              ))}
              <p className="text-xs text-slate-400 italic pt-2">
                Passwords are never displayed. Each admin changes their own password.
              </p>
            </div>
          </div>
        </div>
      )}
      {viewLoading && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md p-6 text-center text-sm text-slate-500">Loading details...</div>
        </div>
      )}

      {/* Delete Confirm Modal */}
      {deletingId !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-sm p-6">
            <h3 className="text-lg font-bold mb-2">Delete Admin?</h3>
            <p className="text-sm text-slate-600 mb-4">This action cannot be undone.</p>
            <div className="flex space-x-3">
              <button
                onClick={() => setDeletingId(null)}
                className="flex-1 py-2.5 bg-slate-200 hover:bg-slate-300 text-slate-700 text-xs font-bold rounded-lg"
              >
                Cancel
              </button>
              <button
                onClick={() => handleDelete(deletingId!)}
                className="flex-1 py-2.5 bg-rose-600 hover:bg-rose-700 text-white text-xs font-bold rounded-lg"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProfilePage;