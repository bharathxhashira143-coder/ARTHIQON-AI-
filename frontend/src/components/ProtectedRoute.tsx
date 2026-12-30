import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ROLE_HOME, type UserRole } from '../types';

export const ProtectedRoute: React.FC<{ roles?: UserRole[] }> = ({ roles }) => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-navy-950">
        <div className="text-center">
          <div className="h-10 w-10 rounded-full border-4 border-blue-600/20 border-t-blue-600 animate-spin mx-auto" />
          <p className="text-sm text-slate-500 mt-3 font-medium">Loading ARTHIQON AI…</p>
        </div>
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (roles && !roles.includes(user.role) && user.role !== 'super_admin') {
    return <Navigate to={ROLE_HOME[user.role]} replace />;
  }

  return <Outlet />;
};
