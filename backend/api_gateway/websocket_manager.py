import asyncio
import json
from typing import Dict, List, Set, Any
from fastapi import WebSocket
import redis.asyncio as redis
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class WebSocketManager:
    """Manage WebSocket connections and real-time updates"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.active_connections: List[WebSocket] = []
        self.connection_roles: Dict[WebSocket, str] = {}
        self.subscription_topics: Dict[WebSocket, Set[str]] = {}
        
        # Pub/sub channels
        self.pubsub = None
        self.pubsub_task = None
        
        # Alert thresholds
        self.alert_thresholds = {
            'CRITICAL': 0.9,
            'HIGH': 0.7,
            'MEDIUM': 0.5,
            'LOW': 0.3
        }
        
    async def start(self):
        """Start Redis pub/sub listener"""
        self.pubsub = self.redis.pubsub()
        
        # Subscribe to relevant channels
        await self.pubsub.subscribe(
            'alerts:disaster',
            'alerts:system',
            'optimization:results',
            'model:training:complete',
            'forecast:updates',
            'dashboard:refresh'
        )
        
        self.pubsub_task = asyncio.create_task(self._pubsub_listener())
        logger.info("WebSocket manager started with Redis pub/sub")
    
    async def stop(self):
        """Stop Redis pub/sub listener"""
        if self.pubsub_task:
            self.pubsub_task.cancel()
            try:
                await self.pubsub_task
            except asyncio.CancelledError:
                pass
        
        if self.pubsub:
            await self.pubsub.unsubscribe()
            await self.pubsub.close()
        
        # Close all active connections
        for connection in self.active_connections:
            try:
                await connection.close()
            except:
                pass
        
        logger.info("WebSocket manager stopped")
    
    async def _pubsub_listener(self):
        """Listen for Redis pub/sub messages and broadcast to clients"""
        try:
            async for message in self.pubsub.listen():
                if message['type'] == 'message':
                    channel = message['channel']
                    data = json.loads(message['data'])
                    
                    # Determine which clients should receive this message
                    recipients = self._get_recipients_for_channel(channel, data)
                    
                    # Broadcast to recipients
                    for websocket in recipients:
                        try:
                            await websocket.send_json({
                                'type': channel,
                                'data': data,
                                'timestamp': datetime.utcnow().isoformat()
                            })
                        except:
                            # Remove dead connection
                            await self.remove_connection(websocket)
                            
        except asyncio.CancelledError:
            logger.info("Pub/sub listener cancelled")
            raise
        except Exception as e:
            logger.error(f"Pub/sub listener error: {e}")
    
    def _get_recipients_for_channel(self, channel: str, data: Dict) -> List[WebSocket]:
        """Determine which clients should receive messages for a channel"""
        recipients = []
        
        for websocket in self.active_connections:
            role = self.connection_roles.get(websocket)
            subscriptions = self.subscription_topics.get(websocket, set())
            
            # Role-based access control
            if channel == 'alerts:disaster':
                # All roles can receive disaster alerts
                if role in ['admin', 'operator', 'viewer']:
                    recipients.append(websocket)
                    
            elif channel == 'alerts:system':
                # Only admin and operator receive system alerts
                if role in ['admin', 'operator']:
                    recipients.append(websocket)
                    
            elif channel in ['optimization:results', 'model:training:complete']:
                # Admin and operator receive optimization results
                if role in ['admin', 'operator']:
                    recipients.append(websocket)
                    
            elif channel == 'forecast:updates':
                # All roles receive forecast updates if subscribed
                if 'forecast' in subscriptions:
                    recipients.append(websocket)
                    
            elif channel == 'dashboard:refresh':
                # All active dashboard clients
                recipients.append(websocket)
        
        return recipients
    
    def add_connection(self, websocket: WebSocket, role: str = 'viewer'):
        """Add a new WebSocket connection"""
        self.active_connections.append(websocket)
        self.connection_roles[websocket] = role
        self.subscription_topics[websocket] = set()
        logger.info(f"WebSocket connection added. Total: {len(self.active_connections)}")
    
    async def remove_connection(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        try:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
            
            if websocket in self.connection_roles:
                del self.connection_roles[websocket]
            
            if websocket in self.subscription_topics:
                del self.subscription_topics[websocket]
            
            try:
                await websocket.close()
            except:
                pass
                
            logger.info(f"WebSocket connection removed. Total: {len(self.active_connections)}")
            
        except Exception as e:
            logger.error(f"Error removing connection: {e}")
    
    async def handle_message(self, websocket: WebSocket, data: Dict):
        """Handle incoming WebSocket messages"""
        message_type = data.get('type')
        
        if message_type == 'subscribe':
            # Subscribe to topics
            topics = data.get('topics', [])
            for topic in topics:
                self.subscription_topics[websocket].add(topic)
            
            await websocket.send_json({
                'type': 'subscribed',
                'topics': topics,
                'timestamp': datetime.utcnow().isoformat()
            })
            
        elif message_type == 'unsubscribe':
            # Unsubscribe from topics
            topics = data.get('topics', [])
            for topic in topics:
                self.subscription_topics[websocket].discard(topic)
            
            await websocket.send_json({
                'type': 'unsubscribed',
                'topics': topics,
                'timestamp': datetime.utcnow().isoformat()
            })
            
        elif message_type == 'ping':
            # Keep-alive
            await websocket.send_json({
                'type': 'pong',
                'timestamp': datetime.utcnow().isoformat()
            })
            
        elif message_type == 'configure_alerts':
            # Configure alert thresholds (admin only)
            if self.connection_roles.get(websocket) == 'admin':
                thresholds = data.get('thresholds', {})
                self.alert_thresholds.update(thresholds)
                
                await websocket.send_json({
                    'type': 'alert_config_updated',
                    'thresholds': self.alert_thresholds,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
        elif message_type == 'request_forecast':
            # Request specific forecast data
            location = data.get('location')
            await self._send_forecast_data(websocket, location)
            
        elif message_type == 'request_optimization':
            # Request optimization results
            if self.connection_roles.get(websocket) in ['admin', 'operator']:
                optimization_id = data.get('optimization_id')
                await self._send_optimization_results(websocket, optimization_id)
    
    async def broadcast(self, message: Dict, role_filter: Optional[str] = None):
        """Broadcast message to all connected clients"""
        disconnected = []
        
        for websocket in self.active_connections:
            if role_filter and self.connection_roles.get(websocket) != role_filter:
                continue
                
            try:
                await websocket.send_json(message)
            except:
                disconnected.append(websocket)
        
        # Remove disconnected clients
        for websocket in disconnected:
            await self.remove_connection(websocket)
    
    async def send_alert(self, alert_type: str, alert_data: Dict):
        """Send alert to all connected clients"""
        alert_level = alert_data.get('alert_level', 'MEDIUM')
        probability = alert_data.get('probability', 0)
        
        # Check if alert meets threshold
        threshold = self.alert_thresholds.get(alert_level, 0.5)
        if probability < threshold:
            return  # Don't send if below threshold
        
        message = {
            'type': 'alert',
            'alert_type': alert_type,
            'data': alert_data,
            'severity': alert_level,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        await self.broadcast(message)
        
        # Log alert
        await self.redis.lpush(
            'alerts:history',
            json.dumps({
                **alert_data,
                'broadcast_time': message['timestamp']
            })
        )
        await self.redis.ltrim('alerts:history', 0, 999)  # Keep last 1000 alerts
    
    async def _send_forecast_data(self, websocket: WebSocket, location: Dict):
        """Send forecast data to specific client"""
        try:
            # Get forecast from Redis cache
            cache_key = f"forecast:latest:{location.get('lat', 0)}:{location.get('lon', 0)}"
            forecast_data = await self.redis.get(cache_key)
            
            if forecast_data:
                await websocket.send_json({
                    'type': 'forecast_data',
                    'data': json.loads(forecast_data),
                    'location': location,
                    'timestamp': datetime.utcnow().isoformat()
                })
            else:
                await websocket.send_json({
                    'type': 'error',
                    'message': 'No forecast data available for this location',
                    'timestamp': datetime.utcnow().isoformat()
                })
                
        except Exception as e:
            logger.error(f"Error sending forecast data: {e}")
            await websocket.send_json({
                'type': 'error',
                'message': str(e),
                'timestamp': datetime.utcnow().isoformat()
            })
    
    async def _send_optimization_results(self, websocket: WebSocket, optimization_id: str):
        """Send optimization results to specific client"""
        try:
            cache_key = f"optimization:result:{optimization_id}"
            result_data = await self.redis.get(cache_key)
            
            if result_data:
                await websocket.send_json({
                    'type': 'optimization_result',
                    'optimization_id': optimization_id,
                    'data': json.loads(result_data),
                    'timestamp': datetime.utcnow().isoformat()
                })
            else:
                await websocket.send_json({
                    'type': 'error',
                    'message': f'Optimization {optimization_id} not found',
                    'timestamp': datetime.utcnow().isoformat()
                })
                
        except Exception as e:
            logger.error(f"Error sending optimization results: {e}")
            await websocket.send_json({
                'type': 'error',
                'message': str(e),
                'timestamp': datetime.utcnow().isoformat()
            })
    
    async def get_connection_stats(self) -> Dict:
        """Get WebSocket connection statistics"""
        return {
            'total_connections': len(self.active_connections),
            'roles': {
                'admin': sum(1 for role in self.connection_roles.values() if role == 'admin'),
                'operator': sum(1 for role in self.connection_roles.values() if role == 'operator'),
                'viewer': sum(1 for role in self.connection_roles.values() if role == 'viewer')
            },
            'subscriptions': sum(len(topics) for topics in self.subscription_topics.values()),
            'timestamp': datetime.utcnow().isoformat()
        }