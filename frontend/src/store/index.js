import { configureStore, createSlice } from '@reduxjs/toolkit';

// Forecast Slice
const forecastSlice = createSlice({
  name: 'forecast',
  initialState: {
    currentForecasts: [],
    hotspots: [],
    history: [],
    loading: false,
    error: null,
    selectedForecast: null,
  },
  reducers: {
    setForecasts: (state, action) => {
      state.currentForecasts = action.payload;
    },
    setHotspots: (state, action) => {
      state.hotspots = action.payload;
    },
    setHistory: (state, action) => {
      state.history = action.payload;
    },
    setLoading: (state, action) => {
      state.loading = action.payload;
    },
    setError: (state, action) => {
      state.error = action.payload;
    },
    setSelectedForecast: (state, action) => {
      state.selectedForecast = action.payload;
    },
    addForecast: (state, action) => {
      state.currentForecasts.unshift(action.payload);
    },
  },
});

// Optimization Slice
const optimizationSlice = createSlice({
  name: 'optimization',
  initialState: {
    currentAllocation: null,
    optimizationHistory: [],
    depots: [],
    simulationResults: null,
    loading: false,
    error: null,
  },
  reducers: {
    setCurrentAllocation: (state, action) => {
      state.currentAllocation = action.payload;
    },
    setOptimizationHistory: (state, action) => {
      state.optimizationHistory = action.payload;
    },
    setDepots: (state, action) => {
      state.depots = action.payload;
    },
    setSimulationResults: (state, action) => {
      state.simulationResults = action.payload;
    },
    setLoading: (state, action) => {
      state.loading = action.payload;
    },
    setError: (state, action) => {
      state.error = action.payload;
    },
    addOptimizationResult: (state, action) => {
      state.optimizationHistory.unshift(action.payload);
    },
  },
});

// Alert Slice
const alertSlice = createSlice({
  name: 'alert',
  initialState: {
    alerts: [],
    unreadCount: 0,
    thresholds: {
      CRITICAL: 0.9,
      HIGH: 0.7,
      MEDIUM: 0.5,
      LOW: 0.3,
    },
    loading: false,
    error: null,
  },
  reducers: {
    setAlerts: (state, action) => {
      state.alerts = action.payload;
      state.unreadCount = action.payload.filter(a => !a.acknowledged).length;
    },
    addAlert: (state, action) => {
      state.alerts.unshift(action.payload);
      if (!action.payload.acknowledged) {
        state.unreadCount += 1;
      }
    },
    acknowledgeAlert: (state, action) => {
      const alert = state.alerts.find(a => a.id === action.payload);
      if (alert && !alert.acknowledged) {
        alert.acknowledged = true;
        state.unreadCount -= 1;
      }
    },
    setThresholds: (state, action) => {
      state.thresholds = action.payload;
    },
    setLoading: (state, action) => {
      state.loading = action.payload;
    },
    setError: (state, action) => {
      state.error = action.payload;
    },
  },
});

// UI Slice
const uiSlice = createSlice({
  name: 'ui',
  initialState: {
    theme: 'dark',
    sidebarOpen: true,
    notifications: [],
    currentModal: null,
    mapLayers: {
      hazards: true,
      depots: true,
      routes: true,
    },
    mapSettings: {
      zoom: 2,
      center: [0, 20],
      pitch: 45,
    },
  },
  reducers: {
    toggleTheme: (state) => {
      state.theme = state.theme === 'dark' ? 'light' : 'dark';
    },
    toggleSidebar: (state) => {
      state.sidebarOpen = !state.sidebarOpen;
    },
    addNotification: (state, action) => {
      state.notifications.push({
        id: Date.now(),
        ...action.payload,
        timestamp: new Date().toISOString(),
      });
    },
    removeNotification: (state, action) => {
      state.notifications = state.notifications.filter(
        n => n.id !== action.payload
      );
    },
    setCurrentModal: (state, action) => {
      state.currentModal = action.payload;
    },
    toggleMapLayer: (state, action) => {
      const layer = action.payload;
      state.mapLayers[layer] = !state.mapLayers[layer];
    },
    setMapSettings: (state, action) => {
      state.mapSettings = { ...state.mapSettings, ...action.payload };
    },
  },
});

// Export actions
export const {
  setForecasts,
  setHotspots,
  setHistory,
  setLoading: setForecastLoading,
  setError: setForecastError,
  setSelectedForecast,
  addForecast,
} = forecastSlice.actions;

export const {
  setCurrentAllocation,
  setOptimizationHistory,
  setDepots,
  setSimulationResults,
  setLoading: setOptimizationLoading,
  setError: setOptimizationError,
  addOptimizationResult,
} = optimizationSlice.actions;

export const {
  setAlerts,
  addAlert,
  acknowledgeAlert,
  setThresholds,
  setLoading: setAlertLoading,
  setError: setAlertError,
} = alertSlice.actions;

export const {
  toggleTheme,
  toggleSidebar,
  addNotification,
  removeNotification,
  setCurrentModal,
  toggleMapLayer,
  setMapSettings,
} = uiSlice.actions;

// Configure store
export const store = configureStore({
  reducer: {
    forecast: forecastSlice.reducer,
    optimization: optimizationSlice.reducer,
    alert: alertSlice.reducer,
    ui: uiSlice.reducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: false,
    }),
  devTools: process.env.NODE_ENV !== 'production',
});

// Selectors
export const selectCurrentForecasts = (state) => state.forecast.currentForecasts;
export const selectHotspots = (state) => state.forecast.hotspots;
export const selectForecastHistory = (state) => state.forecast.history;
export const selectSelectedForecast = (state) => state.forecast.selectedForecast;
export const selectForecastLoading = (state) => state.forecast.loading;

export const selectCurrentAllocation = (state) => state.optimization.currentAllocation;
export const selectOptimizationHistory = (state) => state.optimization.optimizationHistory;
export const selectDepots = (state) => state.optimization.depots;
export const selectSimulationResults = (state) => state.optimization.simulationResults;
export const selectOptimizationLoading = (state) => state.optimization.loading;

export const selectAlerts = (state) => state.alert.alerts;
export const selectUnreadCount = (state) => state.alert.unreadCount;
export const selectThresholds = (state) => state.alert.thresholds;
export const selectAlertLoading = (state) => state.alert.loading;

export const selectSidebarOpen = (state) => state.ui.sidebarOpen;
export const selectMapLayers = (state) => state.ui.mapLayers;
export const selectMapSettings = (state) => state.ui.mapSettings;
export const selectNotifications = (state) => state.ui.notifications;