import jwtDecode from 'jwt-decode';

class AuthService {
  constructor() {
    this.tokenKey = 'access_token';
    this.refreshTokenKey = 'refresh_token';
    this.userKey = 'user_data';
    this.roleKey = 'user_role';
  }

  // Store authentication data
  setAuthData(token, refreshToken = null, userData = null) {
    localStorage.setItem(this.tokenKey, token);
    if (refreshToken) {
      localStorage.setItem(this.refreshTokenKey, refreshToken);
    }
    if (userData) {
      localStorage.setItem(this.userKey, JSON.stringify(userData));
      
      // Extract and store role
      try {
        const decoded = jwtDecode(token);
        localStorage.setItem(this.roleKey, decoded.role || 'viewer');
      } catch (error) {
        console.error('Failed to decode token:', error);
      }
    }
  }

  // Clear authentication data
  clearAuthData() {
    localStorage.removeItem(this.tokenKey);
    localStorage.removeItem(this.refreshTokenKey);
    localStorage.removeItem(this.userKey);
    localStorage.removeItem(this.roleKey);
  }

  // Get authentication token
  getToken() {
    return localStorage.getItem(this.tokenKey);
  }

  // Get refresh token
  getRefreshToken() {
    return localStorage.getItem(this.refreshTokenKey);
  }

  // Get current user data
  getUserData() {
    const userData = localStorage.getItem(this.userKey);
    return userData ? JSON.parse(userData) : null;
  }

  // Get user role
  getUserRole() {
    return localStorage.getItem(this.roleKey) || 'viewer';
  }

  // Check if user is authenticated
  isAuthenticated() {
    const token = this.getToken();
    if (!token) return false;
    
    try {
      const decoded = jwtDecode(token);
      const currentTime = Date.now() / 1000;
      return decoded.exp > currentTime;
    } catch (error) {
      return false;
    }
  }

  // Check if user has required role
  hasRole(requiredRole) {
    const userRole = this.getUserRole();
    
    const roleHierarchy = {
      'viewer': 1,
      'operator': 2,
      'admin': 3,
    };
    
    const userLevel = roleHierarchy[userRole] || 0;
    const requiredLevel = roleHierarchy[requiredRole] || 0;
    
    return userLevel >= requiredLevel;
  }

  // Check if user has specific permission
  hasPermission(permission) {
    const token = this.getToken();
    if (!token) return false;
    
    try {
      const decoded = jwtDecode(token);
      const permissions = decoded.permissions || [];
      return permissions.includes(permission);
    } catch (error) {
      return false;
    }
  }

  // Get token expiration time
  getTokenExpiration() {
    const token = this.getToken();
    if (!token) return null;
    
    try {
      const decoded = jwtDecode(token);
      return decoded.exp * 1000; // Convert to milliseconds
    } catch (error) {
      return null;
    }
  }

  // Check if token is about to expire (within 5 minutes)
  isTokenExpiringSoon() {
    const expiration = this.getTokenExpiration();
    if (!expiration) return true;
    
    const fiveMinutes = 5 * 60 * 1000;
    return Date.now() > (expiration - fiveMinutes);
  }

  // Decode token without validation
  decodeToken() {
    const token = this.getToken();
    if (!token) return null;
    
    try {
      return jwtDecode(token);
    } catch (error) {
      return null;
    }
  }

  // Get available routes based on role
  getAvailableRoutes() {
    const role = this.getUserRole();
    
    const routes = {
      viewer: [
        { path: '/dashboard', name: 'Dashboard', icon: 'Dashboard' },
        { path: '/map', name: 'Live Map', icon: 'Map' },
        { path: '/forecasts', name: 'Forecasts', icon: 'Timeline' },
        { path: '/alerts', name: 'Alerts', icon: 'Warning' },
        { path: '/allocation', name: 'Resource Allocation', icon: 'LocalHospital' },
        { path: '/performance', name: 'Performance', icon: 'Assessment' },
      ],
      operator: [
        { path: '/dashboard', name: 'Dashboard', icon: 'Dashboard' },
        { path: '/map', name: 'Live Map', icon: 'Map' },
        { path: '/forecasts', name: 'Forecasts', icon: 'Timeline' },
        { path: '/alerts', name: 'Alerts', icon: 'Warning' },
        { path: '/allocation', name: 'Resource Allocation', icon: 'LocalHospital' },
        { path: '/simulation', name: 'Simulation', icon: 'Timeline' },
        { path: '/performance', name: 'Performance', icon: 'Assessment' },
      ],
      admin: [
        { path: '/dashboard', name: 'Dashboard', icon: 'Dashboard' },
        { path: '/map', name: 'Live Map', icon: 'Map' },
        { path: '/forecasts', name: 'Forecasts', icon: 'Timeline' },
        { path: '/alerts', name: 'Alerts', icon: 'Warning' },
        { path: '/allocation', name: 'Resource Allocation', icon: 'LocalHospital' },
        { path: '/simulation', name: 'Simulation', icon: 'Timeline' },
        { path: '/performance', name: 'Performance', icon: 'Assessment' },
        { path: '/admin', name: 'Admin Panel', icon: 'Settings' },
      ],
    };
    
    return routes[role] || routes.viewer;
  }

  // Get role display name
  getRoleDisplayName() {
    const role = this.getUserRole();
    const roleNames = {
      'admin': 'System Administrator',
      'operator': 'Emergency Operator',
      'viewer': 'Disaster Analyst',
    };
    return roleNames[role] || role;
  }

  // Get role color for UI
  getRoleColor() {
    const role = this.getUserRole();
    const roleColors = {
      'admin': '#ff4d4d',
      'operator': '#ffb86b',
      'viewer': '#00f3ff',
    };
    return roleColors[role] || '#00f3ff';
  }

  // Get role icon
  getRoleIcon() {
    const role = this.getUserRole();
    const roleIcons = {
      'admin': 'Security',
      'operator': 'Engineering',
      'viewer': 'Visibility',
    };
    return roleIcons[role] || 'Person';
  }
}

// Create singleton instance
const authService = new AuthService();
export default authService;