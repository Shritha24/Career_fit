import React from 'react';
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth, UserRole } from '../../context/AuthContext';

interface ProtectedRouteProps {
  allowedRoles?: UserRole[];
  allowPasswordChangeOnly?: boolean;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ allowedRoles, allowPasswordChangeOnly }) => {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-950 flex flex-col items-center justify-center gap-4">
        <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-b-2 border-yellow-400"></div>
        <p className="text-sm font-medium text-slate-300">Restoring session...</p>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/" replace />;
  }

  // If user must change password, restrict them to /change-password until completed
  if (user.must_change_password) {
    if (location.pathname !== '/change-password') {
      return <Navigate to="/change-password" replace />;
    }
    return <Outlet />;
  }

  // If user has already changed password and visits /change-password, redirect to their home dashboard
  if (allowPasswordChangeOnly && !user.must_change_password) {
    if (user.role === 'admin') return <Navigate to="/admin/dashboard" replace />;
    if (user.role === 'tpo') return <Navigate to="/tpo/dashboard" replace />;
    return <Navigate to="/student/dashboard" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    // Redirect to their respective home dashboard if they try to access unauthorized role routes
    if (user.role === 'admin') return <Navigate to="/admin/dashboard" replace />;
    if (user.role === 'tpo') return <Navigate to="/tpo/dashboard" replace />;
    return <Navigate to="/student/dashboard" replace />;
  }

  return <Outlet />;
};
