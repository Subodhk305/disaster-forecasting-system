import { io } from 'socket.io-client';

class WebSocketService {
  constructor() {
    this.socket = null;
    this.listeners = new Map();
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 1000;
    this.isConnected = false;
    this.messageQueue = [];
  }

  connect(token) {
    if (this.socket?.connected) {
      return;
    }

    const wsUrl = process.env.REACT_APP_WS_URL || 'ws://localhost:8000/ws';
    
    this.socket = io(wsUrl, {
      transports: ['websocket'],
      query: { token },
      reconnection: true,
      reconnectionAttempts: this.maxReconnectAttempts,
      reconnectionDelay: this.reconnectDelay,
    });

    this.socket.on('connect', () => {
      console.log('WebSocket connected');
      this.isConnected = true;
      this.reconnectAttempts = 0;
      
      // Send queued messages
      while (this.messageQueue.length > 0) {
        const message = this.messageQueue.shift();
        this.send(message);
      }
      
      // Notify listeners
      this.emit('connection', { status: 'connected' });
    });

    this.socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason);
      this.isConnected = false;
      
      if (reason === 'io server disconnect') {
        // Server initiated disconnect, don't reconnect
        this.socket = null;
      }
      
      this.emit('connection', { status: 'disconnected', reason });
    });

    this.socket.on('connect_error', (error) => {
      console.error('WebSocket connection error:', error);
      this.reconnectAttempts++;
      
      if (this.reconnectAttempts >= this.maxReconnectAttempts) {
        console.error('Max reconnection attempts reached');
        this.socket?.close();
        this.socket = null;
      }
      
      this.emit('connection', { status: 'error', error: error.message });
    });

    // Handle different message types
    this.socket.on('alerts:disaster', (data) => {
      this.emit('alerts:disaster', data);
    });

    this.socket.on('alerts:system', (data) => {
      this.emit('alerts:system', data);
    });

    this.socket.on('optimization:results', (data) => {
      this.emit('optimization:results', data);
    });

    this.socket.on('model:training:complete', (data) => {
      this.emit('model:training:complete', data);
    });

    this.socket.on('forecast:updates', (data) => {
      this.emit('forecast:updates', data);
    });

    this.socket.on('dashboard:refresh', (data) => {
      this.emit('dashboard:refresh', data);
    });

    this.socket.on('error', (error) => {
      console.error('WebSocket error:', error);
      this.emit('error', error);
    });
  }

  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.isConnected = false;
      this.messageQueue = [];
      this.listeners.clear();
    }
  }

  send(type, data = {}) {
    const message = {
      type,
      ...data,
      timestamp: new Date().toISOString(),
    };

    if (!this.socket || !this.isConnected) {
      this.messageQueue.push(message);
      return false;
    }

    this.socket.emit('message', message);
    return true;
  }

  subscribe(topics) {
    this.send('subscribe', { topics });
  }

  unsubscribe(topics) {
    this.send('unsubscribe', { topics });
  }

  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, new Set());
    }
    this.listeners.get(event).add(callback);
  }

  off(event, callback) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).delete(callback);
    }
  }

  emit(event, data) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach(callback => {
        try {
          callback(data);
        } catch (error) {
          console.error(`Error in WebSocket listener for ${event}:`, error);
        }
      });
    }
  }

  // Specific message senders
  requestForecast(lat, lon) {
    this.send('request_forecast', { location: { lat, lon } });
  }

  requestOptimization(optimizationId) {
    this.send('request_optimization', { optimization_id: optimizationId });
  }

  configureAlerts(thresholds) {
    this.send('configure_alerts', { thresholds });
  }

  ping() {
    this.send('ping');
  }

  getConnectionStatus() {
    return {
      isConnected: this.isConnected,
      reconnectAttempts: this.reconnectAttempts,
      queuedMessages: this.messageQueue.length,
    };
  }
}

// Create singleton instance
const websocketService = new WebSocketService();
export default websocketService;