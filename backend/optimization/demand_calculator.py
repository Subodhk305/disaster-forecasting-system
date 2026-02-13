import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional, Tuple
import json
import redis
import logging
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor
import joblib

logger = logging.getLogger(__name__)

class DemandCalculator:
    """Calculate resource demand based on disaster characteristics"""
    
    def __init__(self, redis_client):
        self.redis = redis_client
        
        # Demand estimation parameters (based on EM-DAT analysis)
        self.demand_rates = {
            'earthquake': {
                'medical_teams': 0.0005,  # per 1000 population
                'shelters': 0.003,  # per 1000 population
                'food_packs': 0.8,   # per person
                'water_liters': 3.0,  # per person per day
                'blankets': 0.5,     # per person
                'first_aid_kits': 0.2,  # per person
                'search_rescue': 0.0001  # per 1000 population
            },
            'flood': {
                'medical_teams': 0.0003,
                'shelters': 0.005,
                'food_packs': 0.9,
                'water_liters': 4.0,
                'blankets': 0.7,
                'first_aid_kits': 0.15,
                'boats': 0.0002,
                'pumps': 0.0001
            },
            'storm': {
                'medical_teams': 0.0002,
                'shelters': 0.004,
                'food_packs': 0.7,
                'water_liters': 3.0,
                'blankets': 0.6,
                'first_aid_kits': 0.1,
                'generators': 0.0001
            },
            'fire': {
                'medical_teams': 0.0004,
                'shelters': 0.002,
                'food_packs': 0.6,
                'water_liters': 2.5,
                'blankets': 0.4,
                'first_aid_kits': 0.15,
                'fire_equipment': 0.0003
            },
            'tsunami': {
                'medical_teams': 0.0006,
                'shelters': 0.006,
                'food_packs': 0.9,
                'water_liters': 4.0,
                'blankets': 0.8,
                'first_aid_kits': 0.25,
                'search_rescue': 0.0002
            },
            'landslide': {
                'medical_teams': 0.0004,
                'shelters': 0.003,
                'food_packs': 0.7,
                'water_liters': 3.0,
                'blankets': 0.5,
                'first_aid_kits': 0.15,
                'excavators': 0.00005
            }
        }
        
        # Urgency multipliers
        self.urgency_multipliers = {
            'CRITICAL': 1.5,
            'HIGH': 1.2,
            'MEDIUM': 1.0,
            'LOW': 0.8
        }
        
        # Severity multipliers
        self.severity_multipliers = {
            (0.0, 0.2): 0.5,
            (0.2, 0.4): 0.8,
            (0.4, 0.6): 1.0,
            (0.6, 0.8): 1.3,
            (0.8, 1.0): 1.8
        }
        
        # ML model for demand prediction (trained on historical data)
        self.ml_model = None
        self.load_or_init_model()
    
    def estimate_demand(self, population: int, disaster_type: str, 
                       severity: float, urgency: str) -> Dict[str, float]:
        """
        Estimate resource demand for a disaster-affected location
        """
        try:
            # Get base demand rates for disaster type
            disaster_type = disaster_type.lower()
            if disaster_type not in self.demand_rates:
                disaster_type = 'earthquake'  # Default
            
            base_rates = self.demand_rates[disaster_type]
            
            # Get multipliers
            urgency_mult = self.urgency_multipliers.get(urgency, 1.0)
            severity_mult = self.get_severity_multiplier(severity)
            
            # Calculate demand
            demand = {}
            for resource, rate in base_rates.items():
                # Base demand
                base_demand = rate * population
                
                # Apply multipliers
                adjusted_demand = base_demand * urgency_mult * severity_mult
                
                # Apply minimum quantities
                if resource in ['medical_teams', 'search_rescue', 'boats', 'pumps', 
                              'generators', 'fire_equipment', 'excavators']:
                    adjusted_demand = max(1, round(adjusted_demand))
                else:
                    adjusted_demand = max(0, round(adjusted_demand, 1))
                
                demand[resource] = adjusted_demand
            
            # Add additional resources based on severity
            if severity > 0.7:
                demand['helicopters'] = max(1, round(population / 10000))
                demand['communication_equipment'] = max(1, round(population / 5000))
            
            # Use ML model for refined prediction if available
            if self.ml_model:
                ml_demand = self.predict_demand_ml(population, disaster_type, severity, urgency)
                # Blend both estimates (weighted average)
                for resource in demand:
                    if resource in ml_demand:
                        demand[resource] = round(0.7 * demand[resource] + 0.3 * ml_demand[resource], 1)
            
            return demand
            
        except Exception as e:
            logger.error(f"Error estimating demand: {e}")
            # Return fallback estimates
            return {
                'medical_teams': max(1, round(population / 2000)),
                'shelters': max(1, round(population / 300)),
                'food_packs': round(population * 0.7),
                'water_liters': round(population * 3.0),
                'blankets': round(population * 0.5),
                'first_aid_kits': round(population * 0.15)
            }
    
    def get_severity_multiplier(self, severity: float) -> float:
        """Get multiplier based on severity score"""
        for (low, high), multiplier in self.severity_multipliers.items():
            if low <= severity < high:
                return multiplier
        return 1.0
    
    def predict_demand_ml(self, population: int, disaster_type: str, 
                         severity: float, urgency: str) -> Dict[str, float]:
        """Use ML model to predict demand"""
        try:
            if self.ml_model is None:
                return {}
            
            # Prepare features
            features = np.array([[
                population,
                severity,
                self.urgency_multipliers.get(urgency, 1.0),
                self.encode_disaster_type(disaster_type),
                datetime.now().month,  # seasonal factor
                datetime.now().hour   # time of day factor
            ]])
            
            # Predict
            predictions = self.ml_model.predict(features)
            
            # Map predictions to resource types
            resource_types = ['medical_teams', 'shelters', 'food_packs', 
                            'water_liters', 'blankets', 'first_aid_kits']
            
            demand = {}
            for i, resource in enumerate(resource_types):
                if i < len(predictions):
                    demand[resource] = float(max(0, predictions[i]))
            
            return demand
            
        except Exception as e:
            logger.error(f"ML demand prediction error: {e}")
            return {}
    
    def encode_disaster_type(self, disaster_type: str) -> int:
        """Encode disaster type as integer"""
        encoding = {
            'earthquake': 0,
            'flood': 1,
            'storm': 2,
            'fire': 3,
            'tsunami': 4,
            'landslide': 5,
            'volcano': 6,
            'drought': 7
        }
        return encoding.get(disaster_type.lower(), 0)
    
    def load_or_init_model(self):
        """Load pre-trained ML model or initialize new one"""
        try:
            # Try to load from Redis cache
            model_key = "optimization:demand_model"
            model_data = self.redis.get(model_key)
            
            if model_data:
                # Load model from binary data
                import base64
                model_bytes = base64.b64decode(model_data)
                self.ml_model = joblib.loads(model_bytes)
                logger.info("Loaded ML demand prediction model from cache")
            else:
                # Initialize and train simple model
                self.init_default_model()
                
        except Exception as e:
            logger.error(f"Error loading demand model: {e}")
            self.init_default_model()
    
    def init_default_model(self):
        """Initialize default demand prediction model"""
        try:
            # Simple Random Forest model
            self.ml_model = RandomForestRegressor(
                n_estimators=50,
                max_depth=10,
                random_state=42
            )
            
            # Generate synthetic training data
            X_train, y_train = self.generate_synthetic_training_data()
            
            # Train model
            self.ml_model.fit(X_train, y_train)
            logger.info("Initialized default ML demand model")
            
            # Save to Redis
            model_bytes = joblib.dumps(self.ml_model)
            import base64
            self.redis.setex(
                "optimization:demand_model",
                604800,  # 7 days TTL
                base64.b64encode(model_bytes).decode('ascii')
            )
            
        except Exception as e:
            logger.error(f"Error initializing demand model: {e}")
            self.ml_model = None
    
    def generate_synthetic_training_data(self) -> Tuple[np.ndarray, np.ndarray]:
        """Generate synthetic training data for demand prediction"""
        np.random.seed(42)
        
        # Generate 1000 samples
        n_samples = 1000
        
        # Features: [population, severity, urgency_mult, disaster_type, month, hour]
        X_train = np.zeros((n_samples, 6))
        
        # Populations: 1000 to 500,000
        X_train[:, 0] = np.random.randint(1000, 500000, n_samples)
        
        # Severity: 0.1 to 1.0
        X_train[:, 1] = np.random.uniform(0.1, 1.0, n_samples)
        
        # Urgency multiplier: 0.8 to 1.5
        X_train[:, 2] = np.random.uniform(0.8, 1.5, n_samples)
        
        # Disaster type: 0-7
        X_train[:, 3] = np.random.randint(0, 8, n_samples)
        
        # Month: 1-12
        X_train[:, 4] = np.random.randint(1, 13, n_samples)
        
        # Hour: 0-23
        X_train[:, 5] = np.random.randint(0, 24, n_samples)
        
        # Generate target variables (6 resource types)
        y_train = np.zeros((n_samples, 6))
        
        for i in range(n_samples):
            pop = X_train[i, 0]
            severity = X_train[i, 1]
            urgency = X_train[i, 2]
            disaster = X_train[i, 3]
            
            # Medical teams
            y_train[i, 0] = max(1, pop * 0.0004 * severity * urgency)
            
            # Shelters
            y_train[i, 1] = max(1, pop * 0.003 * severity * urgency)
            
            # Food packs
            y_train[i, 2] = pop * 0.7 * severity * urgency
            
            # Water liters
            y_train[i, 3] = pop * 3.0 * severity * urgency
            
            # Blankets
            y_train[i, 4] = pop * 0.5 * severity * urgency
            
            # First aid kits
            y_train[i, 5] = pop * 0.15 * severity * urgency
        
        return X_train, y_train
    
    def calculate_demand_score(self, demand: Dict[str, float]) -> float:
        """Calculate normalized demand score (0-1)"""
        if not demand:
            return 0.0
        
        # Weighted sum of demand
        weights = {
            'medical_teams': 0.25,
            'shelters': 0.20,
            'food_packs': 0.15,
            'water_liters': 0.15,
            'blankets': 0.10,
            'first_aid_kits': 0.05,
            'search_rescue': 0.10
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for resource, quantity in demand.items():
            if resource in weights:
                # Normalize quantity
                if resource in ['medical_teams', 'search_rescue']:
                    normalized = min(quantity / 50, 1.0)
                elif resource in ['shelters']:
                    normalized = min(quantity / 200, 1.0)
                elif resource in ['food_packs', 'water_liters']:
                    normalized = min(quantity / 10000, 1.0)
                else:
                    normalized = min(quantity / 5000, 1.0)
                
                total_score += weights[resource] * normalized
                total_weight += weights[resource]
        
        return total_score / total_weight if total_weight > 0 else 0.0
    
    def aggregate_demand(self, locations: List[Dict]) -> Dict[str, float]:
        """Aggregate demand across multiple locations"""
        total_demand = {}
        
        for location in locations:
            location_demand = location.get('predicted_demand', {})
            for resource, quantity in location_demand.items():
                total_demand[resource] = total_demand.get(resource, 0) + quantity
        
        return total_demand
    
    def prioritize_locations(self, locations: List[Dict]) -> List[Dict]:
        """Prioritize locations based on demand severity and urgency"""
        scored_locations = []
        
        for location in locations:
            demand = location.get('predicted_demand', {})
            demand_score = self.calculate_demand_score(demand)
            
            # Combine with existing severity
            severity = location.get('severity_score', 0.5)
            urgency = location.get('urgency_level', 'MEDIUM')
            urgency_mult = self.urgency_multipliers.get(urgency, 1.0)
            
            # Calculate priority score
            priority_score = (
                0.4 * severity +
                0.4 * demand_score +
                0.2 * (urgency_mult - 0.8)
            )
            
            scored_locations.append({
                **location,
                'priority_score': round(priority_score, 3),
                'demand_score': round(demand_score, 3)
            })
        
        # Sort by priority (highest first)
        scored_locations.sort(key=lambda x: x['priority_score'], reverse=True)
        
        return scored_locations