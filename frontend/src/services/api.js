import axios from 'axios';
import jwtDecode from 'jwt-decode';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for API calls
api.interceptors.request.use(
  async (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      // Check if token is expired
      try {
        const decoded = jwtDecode(token);
        const currentTime = Date.now() / 1000;
        
        if (decoded.exp < currentTime) {
          // Token expired, try to refresh
          const refreshed = await refreshToken();
          if (refreshed) {
            config.headers.Authorization = `Bearer ${localStorage.getItem('access_token')}`;
          }
        } else {
          config.headers.Authorization = `Bearer ${token}`;
        }
      } catch (error) {
        console.error('Token validation error:', error);
        localStorage.removeItem('access_token');
        window.location.href = '/login';
      }
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    // Handle 401 Unauthorized errors
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      try {
        const refreshed = await refreshToken();
        if (refreshed) {
          originalRequest.headers.Authorization = `Bearer ${localStorage.getItem('access_token')}`;
          return api(originalRequest);
        }
      } catch (refreshError) {
        // Redirect to login
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
      }
    }
    
    // Handle 403 Forbidden errors
    if (error.response?.status === 403) {
      console.error('Access forbidden:', error.response.data);
    }
    
    // Handle 500 Internal Server errors
    if (error.response?.status >= 500) {
      console.error('Server error:', error.response.data);
    }
    
    return Promise.reject(error);
  }
);

// Token refresh function
const refreshToken = async () => {
  try {
    const refresh_token = localStorage.getItem('refresh_token');
    if (!refresh_token) {
      throw new Error('No refresh token available');
    }
    
    const response = await api.post('/auth/refresh', {
      refresh_token,
    });
    
    if (response.data.access_token) {
      localStorage.setItem('access_token', response.data.access_token);
      if (response.data.refresh_token) {
        localStorage.setItem('refresh_token', response.data.refresh_token);
      }
      return true;
    }
  } catch (error) {
    console.error('Token refresh failed:', error);
    return false;
  }
};

// Helper function to handle API errors
export const handleApiError = (error) => {
  let message = 'An unexpected error occurred';
  
  if (error.response) {
    // Server responded with error status
    message = error.response.data?.detail || 
              error.response.data?.message || 
              `Error: ${error.response.status} - ${error.response.statusText}`;
  } else if (error.request) {
    // Request was made but no response
    message = 'No response from server. Please check your connection.';
  } else {
    // Request setup error
    message = error.message || message;
  }
  
  return {
    success: false,
    message,
    status: error.response?.status,
    data: error.response?.data,
  };
};

// Authentication APIs
export const authAPI = {
  login: async (username, password) => {
    try {
      const response = await api.post('/auth/login', null, {
        params: { username, password },
      });
      
      if (response.data.access_token) {
        localStorage.setItem('access_token', response.data.access_token);
        localStorage.setItem('refresh_token', response.data.refresh_token || '');
        localStorage.setItem('user_role', response.data.role || 'viewer');
      }
      
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  logout: () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user_role');
    window.location.href = '/login';
  },
  
  getCurrentUser: async () => {
    try {
      const response = await api.get('/auth/me');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

// Forecast APIs
export const forecastAPI = {
  getCurrentForecasts: async (params = {}) => {
    try {
      const response = await api.get('/forecast/current', { params });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  predictDisaster: async (data) => {
    try {
      const response = await api.post('/forecast/predict', data);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  batchPredict: async (requests) => {
    try {
      const response = await api.post('/forecast/predict/batch', { requests });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  predictWithUncertainty: async (data) => {
    try {
      const response = await api.post('/forecast/predict/uncertainty', data);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getForecastHistory: async (days = 7, region = null) => {
    try {
      const response = await api.get('/forecast/history', {
        params: { days, region },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getDisasterHotspots: async (threshold = 0.7) => {
    try {
      const response = await api.get('/forecast/hotspots', {
        params: { threshold },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getModelPerformance: async () => {
    try {
      const response = await api.get('/forecast/performance');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  explainPrediction: async (predictionId) => {
    try {
      const response = await api.get(`/forecast/explain/${predictionId}`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

// Optimization APIs
export const optimizationAPI = {
  optimizeResources: async (request) => {
    try {
      const response = await api.post('/optimize/allocate', request);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  multiObjectiveOptimization: async (request) => {
    try {
      const response = await api.post('/optimize/allocate/multi-objective', request);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  simulateScenario: async (request) => {
    try {
      const response = await api.post('/optimize/simulate', request);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  compareMethods: async (request) => {
    try {
      const response = await api.post('/optimize/compare', request);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getOptimizationResults: async (optimizationId) => {
    try {
      const response = await api.get(`/optimize/results/${optimizationId}`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getOptimizationPerformance: async () => {
    try {
      const response = await api.get('/optimize/performance');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getDepots: async (region = null) => {
    try {
      const response = await api.get('/optimize/depots', {
        params: { region },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  createDepot: async (depotData) => {
    try {
      const response = await api.post('/optimize/depots', depotData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  updateDepot: async (depotId, depotData) => {
    try {
      const response = await api.put(`/optimize/depots/${depotId}`, depotData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  deleteDepot: async (depotId) => {
    try {
      const response = await api.delete(`/optimize/depots/${depotId}`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

// Dashboard APIs
export const dashboardAPI = {
  getSummary: async () => {
    try {
      const response = await api.get('/dashboard/summary');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getRecentAlerts: async (limit = 20, severity = null) => {
    try {
      const response = await api.get('/dashboard/recent-alerts', {
        params: { limit, severity },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getResourceAllocation: async (optimizationId = null) => {
    try {
      const response = await api.get('/dashboard/resource-allocation', {
        params: { optimization_id: optimizationId },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getHeatmapData: async (hazardType = 'all') => {
    try {
      const response = await api.get('/dashboard/heatmap-data', {
        params: { hazard_type: hazardType },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getPerformanceCharts: async (days = 30) => {
    try {
      const response = await api.get('/dashboard/performance-charts', {
        params: { days },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getSimulationPresets: async () => {
    try {
      const response = await api.get('/dashboard/simulation-presets');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

// Admin APIs
export const adminAPI = {
  // Model Management
  retrainModel: async (config = {}) => {
    try {
      const response = await api.post('/admin/model/retrain', config);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getModelStatus: async () => {
    try {
      const response = await api.get('/admin/model/status');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getModelVersions: async () => {
    try {
      const response = await api.get('/admin/model/versions');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  // User Management
  getUsers: async (role = null) => {
    try {
      const response = await api.get('/admin/users', {
        params: { role },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  createUser: async (userData) => {
    try {
      const response = await api.post('/admin/users', userData);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  deleteUser: async (userId) => {
    try {
      const response = await api.delete(`/admin/users/${userId}`);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  // System Configuration
  getAlertThresholds: async () => {
    try {
      const response = await api.get('/admin/thresholds');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  updateAlertThresholds: async (thresholds) => {
    try {
      const response = await api.post('/admin/thresholds', thresholds);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getAuditLogs: async (days = 7, userId = null, action = null) => {
    try {
      const response = await api.get('/admin/audit-logs', {
        params: { days, user_id: userId, action },
      });
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getSystemHealth: async () => {
    try {
      const response = await api.get('/admin/system-health');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getSystemConfig: async () => {
    try {
      const response = await api.get('/admin/system/config');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  updateSystemConfig: async (config) => {
    try {
      const response = await api.put('/admin/system/config', config);
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  createBackup: async () => {
    try {
      const response = await api.post('/admin/system/backup');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

// System Metrics
export const metricsAPI = {
  getSystemMetrics: async () => {
    try {
      const response = await api.get('/metrics');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
  
  getPredictionStatistics: async () => {
    try {
      const response = await api.get('/stats/global');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

// Health check
export const healthAPI = {
  check: async () => {
    try {
      const response = await api.get('/health');
      return response.data;
    } catch (error) {
      throw handleApiError(error);
    }
  },
};

export default api;