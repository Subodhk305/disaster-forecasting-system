import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
import xgboost as xgb
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib
import json
import logging
from datetime import datetime
import redis
from typing import Dict, List, Tuple, Any
import asyncio

from hybrid_model import HybridDisasterModel
from model_utils import DisasterDataset, EarlyStopping, ModelEvaluator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelTrainer:
    def __init__(self):
        self.redis_client = redis.Redis(host='redis', port=6379, decode_responses=True)
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"Using device: {self.device}")
        
        # Model configuration
        self.config = {
            'cnn': {
                'pretrained': True,
                'fine_tune': True,
                'dropout': 0.3,
                'feature_dim': 256
            },
            'lstm': {
                'input_dim': 10,  # Time series features
                'hidden_dim': 128,
                'num_layers': 2,
                'dropout': 0.3,
                'feature_dim': 128
            },
            'xgboost': {
                'n_estimators': 200,
                'max_depth': 6,
                'learning_rate': 0.01,
                'subsample': 0.8,
                'colsample_bytree': 0.8,
                'reg_alpha': 0.1,
                'reg_lambda': 1.0,
                'random_state': 42,
                'objective': 'multi:softprob',
                'num_class': 5  # Number of disaster classes
            },
            'training': {
                'batch_size': 32,
                'num_epochs': 50,
                'learning_rate': 0.001,
                'patience': 10,
                'min_delta': 0.001
            }
        }
        
        # Model components
        self.model = HybridDisasterModel(self.config)
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.evaluator = ModelEvaluator()
        
        # Training history
        self.history = {
            'train_loss': [],
            'val_loss': [],
            'train_accuracy': [],
            'val_accuracy': [],
            'best_epoch': 0,
            'best_val_loss': float('inf')
        }
    
    async def train_from_redis_data(self):
        """Train model using data from Redis queue"""
        logger.info("Starting model training from Redis data...")
        
        try:
            # Get training data from Redis
            training_data = self._get_training_data()
            
            if not training_data:
                logger.warning("No training data available in Redis")
                return
            
            # Prepare datasets
            X_train, X_val, y_train, y_val, feature_names = self._prepare_datasets(training_data)
            
            # Train CNN and LSTM components
            cnn_features, lstm_features = await self._train_deep_components(
                X_train, X_val, y_train, y_val
            )
            
            # Combine features for XGBoost
            X_combined_train = np.concatenate([cnn_features['train'], lstm_features['train']], axis=1)
            X_combined_val = np.concatenate([cnn_features['val'], lstm_features['val']], axis=1)
            
            # Train XGBoost classifier
            xgb_model, xgb_results = self._train_xgboost(
                X_combined_train, y_train,
                X_combined_val, y_val
            )
            
            # Save trained models
            self._save_models(xgb_model, feature_names)
            
            # Evaluate final model
            final_metrics = self._evaluate_final_model(
                X_combined_val, y_val, xgb_model
            )
            
            # Store results in Redis
            self._store_training_results(final_metrics)
            
            logger.info(f"Model training completed. Final F1: {final_metrics['f1_score']:.4f}")
            
            return final_metrics
            
        except Exception as e:
            logger.error(f"Error in model training: {e}")
            raise
    
    def _get_training_data(self) -> pd.DataFrame:
        """Retrieve and combine training data from Redis"""
        datasets = {}
        
        # Get data from different sources
        sources = ['usgs', 'noaa', 'nasa', 'emdat']
        
        for source in sources:
            try:
                data_key = f"processed:{source}:latest"
                data_json = self.redis_client.get(data_key)
                
                if data_json:
                    data = json.loads(data_json)
                    df = pd.DataFrame(data)
                    
                    # Add source identifier
                    df['data_source'] = source
                    datasets[source] = df
                    
                    logger.info(f"Retrieved {len(df)} records from {source}")
                else:
                    logger.warning(f"No data found for {source}")
                    
            except Exception as e:
                logger.error(f"Error retrieving {source} data: {e}")
        
        # Combine datasets
        if datasets:
            combined_df = pd.concat(datasets.values(), ignore_index=True)
            logger.info(f"Combined dataset shape: {combined_df.shape}")
            return combined_df
        else:
            return pd.DataFrame()
    
    def _prepare_datasets(self, df: pd.DataFrame) -> Tuple:
        """Prepare datasets for training"""
        try:
            # Feature selection
            feature_cols = self._select_features(df)
            logger.info(f"Selected {len(feature_cols)} features: {feature_cols}")
            
            # Prepare target variable (disaster type)
            df['target'] = self._create_target_variable(df)
            
            # Remove rows with missing target
            df = df.dropna(subset=['target'])
            
            # Encode labels
            y = self.label_encoder.fit_transform(df['target'])
            
            # Prepare features
            X = df[feature_cols].fillna(0)
            
            # Split into train/validation
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            logger.info(f"Training set: {X_train.shape}, Validation set: {X_val.shape}")
            
            return X_train, X_val, y_train, y_val, feature_cols
            
        except Exception as e:
            logger.error(f"Error preparing datasets: {e}")
            raise
    
    def _select_features(self, df: pd.DataFrame) -> List[str]:
        """Select features for model training"""
        # Common features across sources
        common_features = [
            'latitude', 'longitude', 'magnitude', 'depth_km',
            'precipitation_mm', 'max_temp_c', 'min_temp_c', 'avg_wind_ms',
            'severity_score', 'economic_impact_score', 'human_impact_score',
            'fire_risk_score', 'flood_risk_score', 'storm_risk_score',
            'grid_latitude', 'grid_longitude', 'x_mercator', 'y_mercator',
            'hour_of_day', 'day_of_week', 'month', 'season'
        ]
        
        # Check which features exist in the dataframe
        available_features = [f for f in common_features if f in df.columns]
        
        # Add any additional numeric features
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        additional_features = [col for col in numeric_cols 
                             if col not in available_features + ['target']]
        
        # Limit to top 50 features
        all_features = available_features + additional_features[:50-len(available_features)]
        
        return all_features
    
    def _create_target_variable(self, df: pd.DataFrame) -> pd.Series:
        """Create target variable for classification"""
        # Multi-hazard classification target
        # Priority: earthquake > flood > fire > storm > other
        
        target_series = pd.Series(index=df.index, dtype='object')
        
        # Earthquake detection
        earthquake_mask = (df['magnitude'] >= 4.0) | (df['event_type'] == 'earthquake')
        target_series[earthquake_mask] = 'earthquake'
        
        # Flood detection
        flood_mask = (df['flood_risk_score'] > 0.7) | (df['disaster_type'] == 'Flood')
        target_series[flood_mask & ~earthquake_mask] = 'flood'
        
        # Fire detection
        fire_mask = (df['fire_risk_score'] > 0.7) | (df['disaster_type'] == 'Wildfire')
        target_series[fire_mask & ~earthquake_mask & ~flood_mask] = 'fire'
        
        # Storm detection
        storm_mask = (df['storm_risk_score'] > 0.7) | (df['disaster_type'] == 'Storm')
        target_series[storm_mask & ~earthquake_mask & ~flood_mask & ~fire_mask] = 'storm'
        
        # Other or normal conditions
        other_mask = target_series.isna()
        target_series[other_mask] = 'normal'
        
        return target_series
    
    async def _train_deep_components(self, X_train, X_val, y_train, y_val) -> Dict:
        """Train CNN and LSTM components"""
        logger.info("Training deep learning components...")
        
        try:
            # Create datasets
            train_dataset = DisasterDataset(X_train, y_train, mode='train')
            val_dataset = DisasterDataset(X_val, y_val, mode='val')
            
            # Create data loaders
            train_loader = DataLoader(
                train_dataset, 
                batch_size=self.config['training']['batch_size'],
                shuffle=True,
                num_workers=2
            )
            val_loader = DataLoader(
                val_dataset,
                batch_size=self.config['training']['batch_size'],
                shuffle=False,
                num_workers=2
            )
            
            # Move model to device
            self.model.to(self.device)
            
            # Define loss and optimizer
            criterion = nn.CrossEntropyLoss()
            optimizer = optim.Adam(
                self.model.parameters(), 
                lr=self.config['training']['learning_rate']
            )
            
            # Early stopping
            early_stopping = EarlyStopping(
                patience=self.config['training']['patience'],
                min_delta=self.config['training']['min_delta']
            )
            
            # Training loop
            for epoch in range(self.config['training']['num_epochs']):
                # Training phase
                self.model.train()
                train_loss = 0.0
                train_correct = 0
                train_total = 0
                
                for batch_idx, (satellite_batch, timeseries_batch, labels_batch) in enumerate(train_loader):
                    satellite_batch = satellite_batch.to(self.device)
                    timeseries_batch = timeseries_batch.to(self.device)
                    labels_batch = labels_batch.to(self.device)
                    
                    optimizer.zero_grad()
                    
                    # Forward pass
                    outputs = self.model(satellite_batch, timeseries_batch)
                    loss = criterion(outputs, labels_batch)
                    
                    # Backward pass
                    loss.backward()
                    optimizer.step()
                    
                    # Statistics
                    train_loss += loss.item()
                    _, predicted = outputs.max(1)
                    train_total += labels_batch.size(0)
                    train_correct += predicted.eq(labels_batch).sum().item()
                    
                    if batch_idx % 10 == 0:
                        logger.info(f'Epoch [{epoch+1}/{self.config["training"]["num_epochs"]}], '
                                  f'Batch [{batch_idx}/{len(train_loader)}], '
                                  f'Loss: {loss.item():.4f}')
                
                train_accuracy = 100. * train_correct / train_total
                avg_train_loss = train_loss / len(train_loader)
                
                # Validation phase
                self.model.eval()
                val_loss = 0.0
                val_correct = 0
                val_total = 0
                
                with torch.no_grad():
                    for satellite_batch, timeseries_batch, labels_batch in val_loader:
                        satellite_batch = satellite_batch.to(self.device)
                        timeseries_batch = timeseries_batch.to(self.device)
                        labels_batch = labels_batch.to(self.device)
                        
                        outputs = self.model(satellite_batch, timeseries_batch)
                        loss = criterion(outputs, labels_batch)
                        
                        val_loss += loss.item()
                        _, predicted = outputs.max(1)
                        val_total += labels_batch.size(0)
                        val_correct += predicted.eq(labels_batch).sum().item()
                
                val_accuracy = 100. * val_correct / val_total
                avg_val_loss = val_loss / len(val_loader)
                
                # Update history
                self.history['train_loss'].append(avg_train_loss)
                self.history['val_loss'].append(avg_val_loss)
                self.history['train_accuracy'].append(train_accuracy)
                self.history['val_accuracy'].append(val_accuracy)
                
                logger.info(f'Epoch [{epoch+1}/{self.config["training"]["num_epochs"]}], '
                          f'Train Loss: {avg_train_loss:.4f}, Train Acc: {train_accuracy:.2f}%, '
                          f'Val Loss: {avg_val_loss:.4f}, Val Acc: {val_accuracy:.2f}%')
                
                # Check early stopping
                early_stopping(avg_val_loss)
                if early_stopping.early_stop:
                    logger.info(f"Early stopping triggered at epoch {epoch+1}")
                    self.history['best_epoch'] = epoch + 1
                    self.history['best_val_loss'] = avg_val_loss
                    break
            
            # Extract features from trained model
            cnn_features_train, lstm_features_train = self._extract_features(train_loader)
            cnn_features_val, lstm_features_val = self._extract_features(val_loader)
            
            return {
                'train': {
                    'cnn': cnn_features_train,
                    'lstm': lstm_features_train
                },
                'val': {
                    'cnn': cnn_features_val,
                    'lstm': lstm_features_val
                }
            }
            
        except Exception as e:
            logger.error(f"Error training deep components: {e}")
            raise
    
    def _extract_features(self, data_loader: DataLoader) -> Tuple[np.ndarray, np.ndarray]:
        """Extract features from CNN and LSTM components"""
        self.model.eval()
        cnn_features_list = []
        lstm_features_list = []
        
        with torch.no_grad():
            for satellite_batch, timeseries_batch, _ in data_loader:
                satellite_batch = satellite_batch.to(self.device)
                timeseries_batch = timeseries_batch.to(self.device)
                
                # Get features from CNN and LSTM
                cnn_features = self.model.cnn(satellite_batch).cpu().numpy()
                lstm_features = self.model.lstm(timeseries_batch).cpu().numpy()
                
                cnn_features_list.append(cnn_features)
                lstm_features_list.append(lstm_features)
        
        cnn_features = np.vstack(cnn_features_list)
        lstm_features = np.vstack(lstm_features_list)
        
        return cnn_features, lstm_features
    
    def _train_xgboost(self, X_train, y_train, X_val, y_val) -> Tuple:
        """Train XGBoost classifier on extracted features"""
        logger.info("Training XGBoost classifier...")
        
        try:
            # Scale features
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_val_scaled = self.scaler.transform(X_val)
            
            # Create DMatrix for XGBoost
            dtrain = xgb.DMatrix(X_train_scaled, label=y_train)
            dval = xgb.DMatrix(X_val_scaled, label=y_val)
            
            # Set XGBoost parameters
            params = self.config['xgboost'].copy()
            num_class = len(np.unique(y_train))
            params['num_class'] = num_class
            
            # Training with validation
            evals_result = {}
            model = xgb.train(
                params,
                dtrain,
                num_boost_round=params['n_estimators'],
                evals=[(dtrain, 'train'), (dval, 'val')],
                early_stopping_rounds=20,
                evals_result=evals_result,
                verbose_eval=10
            )
            
            # Make predictions
            y_pred_train = model.predict(dtrain)
            y_pred_val = model.predict(dval)
            
            # Convert probabilities to class predictions
            y_pred_train_class = np.argmax(y_pred_train, axis=1)
            y_pred_val_class = np.argmax(y_pred_val, axis=1)
            
            # Calculate metrics
            train_metrics = self.evaluator.calculate_metrics(
                y_train, y_pred_train_class, y_pred_train
            )
            val_metrics = self.evaluator.calculate_metrics(
                y_val, y_pred_val_class, y_pred_val
            )
            
            results = {
                'train': train_metrics,
                'val': val_metrics,
                'evals_result': evals_result,
                'feature_importance': self._get_feature_importance(model, X_train.shape[1])
            }
            
            logger.info(f"XGBoost training completed. "
                       f"Val Accuracy: {val_metrics['accuracy']:.4f}, "
                       f"Val F1: {val_metrics['f1_score']:.4f}")
            
            return model, results
            
        except Exception as e:
            logger.error(f"Error training XGBoost: {e}")
            raise
    
    def _get_feature_importance(self, model: xgb.Booster, num_features: int) -> Dict:
        """Get feature importance from XGBoost model"""
        try:
            importance = model.get_score(importance_type='gain')
            
            # Create feature names
            feature_names = [f'feature_{i}' for i in range(num_features)]
            
            # Map importance to feature names
            importance_dict = {}
            for i, name in enumerate(feature_names):
                importance_dict[name] = importance.get(f'f{i}', 0.0)
            
            # Sort by importance
            sorted_importance = dict(sorted(
                importance_dict.items(),
                key=lambda x: x[1],
                reverse=True
            ))
            
            return sorted_importance
            
        except Exception as e:
            logger.error(f"Error getting feature importance: {e}")
            return {}
    
    def _save_models(self, xgb_model: xgb.Booster, feature_names: List[str]):
        """Save trained models to disk"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            model_dir = f"/app/models/{timestamp}"
            
            # Create directory
            import os
            os.makedirs(model_dir, exist_ok=True)
            
            # Save PyTorch models
            torch.save(self.model.cnn.state_dict(), f"{model_dir}/cnn_model.pth")
            torch.save(self.model.lstm.state_dict(), f"{model_dir}/lstm_model.pth")
            
            # Save XGBoost model
            xgb_model.save_model(f"{model_dir}/xgboost_model.json")
            
            # Save scaler and encoder
            joblib.dump(self.scaler, f"{model_dir}/scaler.pkl")
            joblib.dump(self.label_encoder, f"{model_dir}/label_encoder.pkl")
            
            # Save configuration
            config = {
                'model_config': self.config,
                'feature_names': feature_names,
                'class_names': self.label_encoder.classes_.tolist(),
                'training_history': self.history,
                'timestamp': timestamp
            }
            
            with open(f"{model_dir}/config.json", 'w') as f:
                json.dump(config, f, indent=2)
            
            # Update current model pointer
            with open('/app/models/current_model.txt', 'w') as f:
                f.write(model_dir)
            
            logger.info(f"Models saved to {model_dir}")
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
            raise
    
    def _evaluate_final_model(self, X_val, y_val, xgb_model) -> Dict:
        """Evaluate final model performance"""
        try:
            # Scale features
            X_val_scaled = self.scaler.transform(X_val)
            
            # Make predictions
            dval = xgb.DMatrix(X_val_scaled)
            y_pred_proba = xgb_model.predict(dval)
            y_pred = np.argmax(y_pred_proba, axis=1)
            
            # Calculate metrics
            metrics = self.evaluator.calculate_metrics(y_val, y_pred, y_pred_proba)
            
            # Add confusion matrix
            metrics['confusion_matrix'] = self.evaluator.get_confusion_matrix(y_val, y_pred)
            
            # Calculate per-class metrics
            metrics['per_class'] = self.evaluator.get_per_class_metrics(y_val, y_pred)
            
            # Expected performance based on research paper
            expected_metrics = {
                'precision': 0.89,
                'recall': 0.86,
                'f1_score': 0.87,
                'roc_auc': 0.93,
                'accuracy': 0.88
            }
            
            metrics['expected'] = expected_metrics
            metrics['performance_gap'] = {
                key: metrics[key] - expected_metrics[key] 
                for key in ['precision', 'recall', 'f1_score', 'roc_auc', 'accuracy']
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error evaluating final model: {e}")
            raise
    
    def _store_training_results(self, metrics: Dict):
        """Store training results in Redis"""
        try:
            results_key = f"model:training:results:{datetime.now().strftime('%Y%m%d')}"
            
            results = {
                'metrics': metrics,
                'history': self.history,
                'timestamp': datetime.now().isoformat(),
                'model_version': self._get_current_model_version()
            }
            
            self.redis_client.set(results_key, json.dumps(results))
            self.redis_client.expire(results_key, 604800)  # Keep for 7 days
            
            # Publish notification
            self.redis_client.publish('model:training:complete', json.dumps({
                'status': 'success',
                'message': f'Model training completed with F1: {metrics["f1_score"]:.4f}',
                'timestamp': datetime.now().isoformat()
            }))
            
            logger.info("Training results stored in Redis")
            
        except Exception as e:
            logger.error(f"Error storing training results: {e}")
    
    def _get_current_model_version(self) -> str:
        """Get current model version"""
        try:
            with open('/app/models/current_model.txt', 'r') as f:
                return f.read().strip()
        except:
            return 'unknown'

async def main():
    """Main training function"""
    trainer = ModelTrainer()
    
    try:
        # Start training
        results = await trainer.train_from_redis_data()
        
        # Log final results
        if results:
            logger.info("=" * 50)
            logger.info("MODEL TRAINING COMPLETE")
            logger.info("=" * 50)
            logger.info(f"Final F1 Score: {results['f1_score']:.4f}")
            logger.info(f"ROC AUC: {results['roc_auc']:.4f}")
            logger.info(f"Precision: {results['precision']:.4f}")
            logger.info(f"Recall: {results['recall']:.4f}")
            logger.info(f"Accuracy: {results['accuracy']:.4f}")
            
            # Check if expected performance is met
            if results['f1_score'] >= 0.87 and results['roc_auc'] >= 0.93:
                logger.info("✅ Expected performance targets MET")
            else:
                logger.warning("⚠️  Expected performance targets NOT met")
                
    except Exception as e:
        logger.error(f"Training failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())