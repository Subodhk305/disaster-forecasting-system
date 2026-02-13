import React, { useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Provider } from 'react-redux';
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';

import { store } from './store';
import { darkTheme } from './styles/theme';
import { AuthProvider } from './contexts/AuthContext';
import { WebSocketProvider } from './contexts/WebSocketContext';

// Layout Components
import Layout from './components/Layout/Layout';
import PrivateRoute from './components/Common/PrivateRoute';

// Pages
import Login from './components/Login/Login';
import Dashboard from './components/Dashboard/Dashboard';
import MapView from './components/MapView/MapView';
import Alerts from './components/Alerts/Alerts';
import Simulation from './components/Simulation/Simulation';
import AdminPanel from './components/AdminPanel/AdminPanel';
import ForecastAnalysis from './components/ForecastAnalysis/ForecastAnalysis';
import ResourceAllocation from './components/ResourceAllocation/ResourceAllocation';
import PerformanceMetrics from './components/PerformanceMetrics/PerformanceMetrics';

function App() {
  return (
    <Provider store={store}>
      <ThemeProvider theme={darkTheme}>
        <CssBaseline />
        <AuthProvider>
          <WebSocketProvider>
            <Router>
              <Routes>
                <Route path="/login" element={<Login />} />
                
                <Route path="/" element={<PrivateRoute><Layout /></PrivateRoute>}>
                  <Route index element={<Navigate to="/dashboard" />} />
                  <Route path="dashboard" element={<Dashboard />} />
                  <Route path="map" element={<MapView />} />
                  <Route path="forecasts" element={<ForecastAnalysis />} />
                  <Route path="alerts" element={<Alerts />} />
                  <Route path="allocation" element={<ResourceAllocation />} />
                  <Route path="simulation" element={<Simulation />} />
                  <Route path="performance" element={<PerformanceMetrics />} />
                  <Route path="admin" element={<PrivateRoute adminOnly><AdminPanel /></PrivateRoute>} />
                </Route>
              </Routes>
            </Router>
          </WebSocketProvider>
        </AuthProvider>
      </ThemeProvider>
    </Provider>
  );
}

export default App;