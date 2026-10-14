import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import { ShieldCheck, Lock, AlertCircle, CheckCircle2, XCircle, Loader2, KeyRound } from 'lucide-react';

export const ChangePasswordPage: React.FC = () => {
  const { user, login, logout } = useAuth();
  const navigate = useNavigate();

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  // Password rules validation
  const hasMinLength = newPassword.length >= 8;
  const hasUpper = /[A-Z]/.test(newPassword);
  const hasLower = /[a-z]/.test(newPassword);
  const hasDigit = /\d/.test(newPassword);
  const hasSpecial = /[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(newPassword);
  const passwordsMatch = newPassword === confirmPassword && newPassword.length > 0;
  const isFormValid = hasMinLength && hasUpper && hasLower && hasDigit && hasSpecial && passwordsMatch && currentPassword.length > 0;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!isFormValid) {
      setError('Please satisfy all password complexity requirements and ensure passwords match.');
      return;
    }

    setLoading(true);

    try {
      const response = await api.post('/auth/change-password', {
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });

      if (response.data.success) {
        setSuccess(true);
        const data = response.data.data;
        const targetRole = data?.role || user?.role || 'student';
        if (data && data.access_token) {
          const updatedUser = {
            ...user,
            ...data,
            role: targetRole,
            must_change_password: false
          };
          login(data.access_token, updatedUser);
        }

        setTimeout(() => {
          if (targetRole === 'admin') {
            navigate('/admin/dashboard');
          } else if (targetRole === 'tpo') {
            navigate('/tpo/dashboard');
          } else {
            navigate('/student/dashboard');
          }
        }, 1200);
      } else {
        setError(response.data.message || 'Failed to update password');
      }
    } catch (err: any) {
      setError(
        err.response?.data?.message ||
        err.response?.data?.detail ||
        'Password change failed. Please check your current password.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center p-6 text-slate-900">
      <div className="w-full max-w-md bg-white border border-slate-200 rounded-3xl p-8 shadow-2xl">
        <div className="flex flex-col items-center text-center mb-6">
          <div className="w-14 h-14 rounded-2xl bg-amber-100 border border-amber-200 flex items-center justify-center mb-3">
            <KeyRound className="w-7 h-7 text-amber-800" />
          </div>
          <h2 className="text-2xl font-black text-slate-900 tracking-tight">Security Setup Required</h2>
          <p className="text-xs text-amber-800 font-bold uppercase tracking-wider mt-1">
            Change Initial Password
          </p>
          <p className="text-xs text-slate-500 mt-2">
            Welcome <span className="font-semibold text-slate-800">{user?.full_name || user?.username}</span>. You must set a new strong personal password to continue.
          </p>
        </div>

        {error && (
          <div className="mb-4 p-4 rounded-xl bg-rose-50 border border-rose-200 flex items-start text-xs text-rose-800 font-medium">
            <AlertCircle className="w-4 h-4 mr-2.5 shrink-0 mt-0.5 text-rose-600" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="mb-4 p-4 rounded-xl bg-emerald-50 border border-emerald-200 flex items-start text-xs text-emerald-800 font-medium">
            <CheckCircle2 className="w-4 h-4 mr-2.5 shrink-0 mt-0.5 text-emerald-600" />
            <span>Password updated successfully! Redirecting to your dashboard...</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
              Current / Initial Password
            </label>
            <input
              type="password"
              required
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              placeholder="Enter current password"
              className="w-full px-4 py-3 bg-slate-50 border border-slate-300 focus:border-amber-500 rounded-xl text-sm text-slate-900 placeholder-slate-400 outline-none transition-colors"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
              New Password
            </label>
            <input
              type="password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              placeholder="Enter new strong password"
              className="w-full px-4 py-3 bg-slate-50 border border-slate-300 focus:border-amber-500 rounded-xl text-sm text-slate-900 placeholder-slate-400 outline-none transition-colors"
            />
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5">
              Confirm New Password
            </label>
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Re-enter new password"
              className="w-full px-4 py-3 bg-slate-50 border border-slate-300 focus:border-amber-500 rounded-xl text-sm text-slate-900 placeholder-slate-400 outline-none transition-colors"
            />
          </div>

          {/* Password Complexity Checklist */}
          <div className="p-3.5 bg-slate-50 border border-slate-200 rounded-xl space-y-1.5 text-[11px]">
            <p className="font-bold text-slate-700 mb-1">Password Requirements:</p>
            <div className="flex items-center space-x-2">
              {hasMinLength ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
              <span className={hasMinLength ? "text-emerald-700 font-medium" : "text-slate-500"}>At least 8 characters long</span>
            </div>
            <div className="flex items-center space-x-2">
              {hasUpper ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
              <span className={hasUpper ? "text-emerald-700 font-medium" : "text-slate-500"}>At least 1 uppercase letter (A-Z)</span>
            </div>
            <div className="flex items-center space-x-2">
              {hasLower ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
              <span className={hasLower ? "text-emerald-700 font-medium" : "text-slate-500"}>At least 1 lowercase letter (a-z)</span>
            </div>
            <div className="flex items-center space-x-2">
              {hasDigit ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
              <span className={hasDigit ? "text-emerald-700 font-medium" : "text-slate-500"}>At least 1 numeric digit (0-9)</span>
            </div>
            <div className="flex items-center space-x-2">
              {hasSpecial ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
              <span className={hasSpecial ? "text-emerald-700 font-medium" : "text-slate-500"}>At least 1 special character (!@#$%^&*)</span>
            </div>
            <div className="flex items-center space-x-2">
              {passwordsMatch ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0" /> : <XCircle className="w-3.5 h-3.5 text-slate-400 shrink-0" />}
              <span className={passwordsMatch ? "text-emerald-700 font-medium" : "text-slate-500"}>Passwords match</span>
            </div>
          </div>

          <div className="pt-2 flex flex-col space-y-2">
            <button
              type="submit"
              disabled={loading || !isFormValid}
              className="w-full py-3.5 bg-amber-400 hover:bg-amber-300 text-slate-950 font-black text-xs uppercase tracking-wider rounded-xl shadow-md shadow-amber-400/20 flex items-center justify-center transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Updating Password...
                </>
              ) : (
                'Set New Password & Continue'
              )}
            </button>

            <button
              type="button"
              onClick={logout}
              className="w-full py-2.5 text-xs text-slate-500 hover:text-slate-700 font-semibold text-center transition-colors"
            >
              Sign Out
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
