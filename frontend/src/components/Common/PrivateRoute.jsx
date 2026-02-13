import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';

const PrivateRoute = ({ children, adminOnly = false, operatorOnly = false }) => {
  const { isAuthenticated, hasRole, loading } = useAuth();

  if (loading) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '100vh',
        background: '#0a0a0f',
        color: '#00f3ff'
      }}>
        <div className="cyber-loader" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  if (adminOnly && !hasRole('admin')) {
    return <Navigate to="/dashboard" replace />;
  }

  if (operatorOnly && !hasRole('operator') && !hasRole('admin')) {
    return <Navigate to="/dashboard" replace />;
  }

  return children;
};

export default PrivateRoute;