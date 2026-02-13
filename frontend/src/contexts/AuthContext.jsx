import React, { createContext, useState, useContext, useEffect } from 'react';
import authService from '../services/auth';
import { authAPI } from '../services/api';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  useEffect(() => {
    // Check authentication status on mount
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const authenticated = authService.isAuthenticated();
      
      if (authenticated) {
        const userData = authService.getUserData();
        const role = authService.getUserRole();
        
        setUser({
          ...userData,
          role,
          permissions: authService.decodeToken()?.permissions || [],
        });
        setIsAuthenticated(true);
      }
    } catch (error) {
      console.error('Auth check failed:', error);
    } finally {
      setLoading(false);
    }
  };

  const login = async (username, password) => {
    try {
      const response = await authAPI.login(username, password);
      
      authService.setAuthData(
        response.access_token,
        response.refresh_token,
        { username, role: response.role }
      );
      
      setUser({
        username,
        role: response.role,
        permissions: response.permissions || [],
      });
      setIsAuthenticated(true);
      
      return true;
    } catch (error) {
      console.error('Login failed:', error);
      return false;
    }
  };

  const logout = () => {
    authService.clearAuthData();
    setUser(null);
    setIsAuthenticated(false);
  };

  const value = {
    user,
    loading,
    isAuthenticated,
    login,
    logout,
    hasRole: (role) => authService.hasRole(role),
    hasPermission: (permission) => authService.hasPermission(permission),
    getRoleDisplayName: () => authService.getRoleDisplayName(),
    getRoleColor: () => authService.getRoleColor(),
    getAvailableRoutes: () => authService.getAvailableRoutes(),
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};