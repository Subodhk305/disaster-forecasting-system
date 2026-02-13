import React, { createContext, useState, useContext, useEffect, useCallback } from 'react';
import websocketService from '../services/websocket';
import { useAuth } from './AuthContext';

const WebSocketContext = createContext();

export const useWebSocket = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocket must be used within a WebSocketProvider');
  }
  return context;
};

export const WebSocketProvider = ({ children }) => {
  const { isAuthenticated, user } = useAuth();
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');

  useEffect(() => {
    if (isAuthenticated && user) {
      const token = localStorage.getItem('access_token');
      connect(token);
    } else {
      disconnect();
    }

    return () => {
      disconnect();
    };
  }, [isAuthenticated, user]);

  const connect = useCallback((token) => {
    if (!token) return;
    
    websocketService.connect(token);
    
    // Listen to connection events
    websocketService.on('connection', (status) => {
      setIsConnected(status.status === 'connected');
      setConnectionStatus(status.status);
    });

    // Listen to all message types
    const messageTypes = [
      'alerts:disaster',
      'alerts:system',
      'optimization:results',
      'model:training:complete',
      'forecast:updates',
      'dashboard:refresh',
      'error',
    ];

    messageTypes.forEach(type => {
      websocketService.on(type, (data) => {
        setLastMessage({ type, data });
      });
    });
  }, []);

  const disconnect = useCallback(() => {
    websocketService.disconnect();
    setIsConnected(false);
    setConnectionStatus('disconnected');
  }, []);

  const sendMessage = useCallback((type, data = {}) => {
    return websocketService.send(type, data);
  }, []);

  const subscribe = useCallback((topics) => {
    websocketService.subscribe(topics);
  }, []);

  const unsubscribe = useCallback((topics) => {
    websocketService.unsubscribe(topics);
  }, []);

  const requestForecast = useCallback((lat, lon) => {
    websocketService.requestForecast(lat, lon);
  }, []);

  const requestOptimization = useCallback((optimizationId) => {
    websocketService.requestOptimization(optimizationId);
  }, []);

  const configureAlerts = useCallback((thresholds) => {
    websocketService.configureAlerts(thresholds);
  }, []);

  const value = {
    isConnected,
    connectionStatus,
    lastMessage,
    sendMessage,
    subscribe,
    unsubscribe,
    requestForecast,
    requestOptimization,
    configureAlerts,
    getConnectionStatus: websocketService.getConnectionStatus.bind(websocketService),
  };

  return (
    <WebSocketContext.Provider value={value}>
      {children}
    </WebSocketContext.Provider>
  );
};