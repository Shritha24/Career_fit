import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { GraduationCap, AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';

export const StudentLogin: React.FC = () => {
  const [ident, setIdent] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const response = await api.post('/auth/login', {
        username_or_email: ident.trim(),
        password: password,
      });

      if (response.data.success) {
        const payload = response.data.data;
        if (payload.role !== 'student' && payload.role !== 'admin') {
          setError('Access denied: Please use the TPO portal for institutional administrator accounts.');
          setLoading(false);
          return;
        }

        login(payload.access_token, payload);
        if (payload.must_change_password) {
          navigate('/change-password');
        } else {
          navigate('/student/dashboard');
        }
      } else {
        setError(response.data.message || 'Login failed');
      }
    } catch (err: any) {
      setError(err.response?.data?.message || err.response?.data?.detail || 'Invalid USN/Email or password');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 text-slate-900">
      <Link to="/" className="inline-flex items-center text-xs text-slate-400 hover:text-white mb-8 transition-colors">
        <ArrowLeft className="w-4 h-4 mr-1.5" />
        Back to Public Portal
      </Link>

      <div className="w-full max-w-md bg-white border border-slate-200 rounded-3xl p-8 shadow-2xl">
        <div className="flex flex-col items-center text-center mb-8">
          <div className="w-14 h-14 rounded-2xl bg-amber-100 border border-amber-200 flex items-center justify-center mb-4">
            <GraduationCap className="w-7 h-7 text-amber-800" />
          </div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight">Student Career Portal</h2>
          <p className="text-xs text-amber-800 font-bold uppercase tracking-wider mt-1">
            Personal Diagnostic & Intelligence Access
          </p>
        </div>

        {error && (
          <div className="mb-6 p-4 rounded-xl bg-rose-50 border border-rose-200 flex items-start text-xs text-rose-800 font-medium">
            <AlertCircle className="w-4 h-4 mr-2.5 shrink-0 mt-0.5 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
              USN, Student ID, or Email
            </label>
            <input
              type="text"
              required
              value={ident}
              onChange={(e) => setIdent(e.target.value)}
              placeholder="e.g. 1AB23CS001"
              className="w-full px-4 py-3 bg-slate-50 border border-slate-300 focus:border-amber-500 rounded-xl text-sm text-slate-900 placeholder-slate-400 outline-none transition-colors font-mono font-bold"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full px-4 py-3 bg-slate-50 border border-slate-300 focus:border-amber-500 rounded-xl text-sm text-slate-900 placeholder-slate-400 outline-none transition-colors"
            />
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={loading}
              className="w-full py-3.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center justify-center transition-all disabled:opacity-50"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Verifying Student Identity...
                </>
              ) : (
                'Sign In to Student Dashboard'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
