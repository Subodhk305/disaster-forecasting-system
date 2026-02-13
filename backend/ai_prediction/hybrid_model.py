import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision.models import resnet50
import numpy as np
from typing import Tuple, Dict, List, Any
import logging

logger = logging.getLogger(__name__)

class CNNModule(nn.Module):
    """CNN for processing satellite imagery with ResNet-50 backbone"""
    def __init__(self, config: Dict):
        super(CNNModule, self).__init__()
        
        self.config = config['cnn']
        
        # Load pre-trained ResNet-50
        self.resnet = resnet50(pretrained=self.config['pretrained'])
        
        # Remove the final fully connected layer
        num_features = self.resnet.fc.in_features
        self.resnet.fc = nn.Identity()
        
        # Add custom layers for feature extraction
        self.custom_layers = nn.Sequential(
            nn.Linear(num_features, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(inplace=True),
            nn.Dropout(self.config['dropout']),
            nn.Linear(512, self.config['feature_dim']),
            nn.BatchNorm1d(self.config['feature_dim']),
            nn.ReLU(inplace=True),
            nn.Dropout(self.config['dropout'] / 2)
        )
        
        # Initialize weights for custom layers
        self._initialize_weights()
        
    def _initialize_weights(self):
        """Initialize custom layer weights"""
        for m in self.custom_layers.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass for CNN module
        
        Args:
            x: Input tensor of shape (batch_size, channels, height, width)
               Expected: (batch_size, 3, 224, 224) for ResNet
        
        Returns:
            Features tensor of shape (batch_size, feature_dim)
        """
        # ResNet feature extraction
        features = self.resnet(x)
        
        # Custom layers for disaster-specific features
        features = self.custom_layers(features)
        
        return features
    
    def freeze_backbone(self):
        """Freeze ResNet backbone for transfer learning"""
        for param in self.resnet.parameters():
            param.requires_grad = False
        logger.info("ResNet backbone frozen")
    
    def unfreeze_backbone(self):
        """Unfreeze ResNet backbone for fine-tuning"""
        for param in self.resnet.parameters():
            param.requires_grad = True
        logger.info("ResNet backbone unfrozen")


class LSTMModule(nn.Module):
    """LSTM for processing time-series seismic and meteorological data"""
    def __init__(self, config: Dict):
        super(LSTMModule, self).__init__()
        
        self.config = config['lstm']
        
        # Bidirectional LSTM
        self.lstm = nn.LSTM(
            input_size=self.config['input_dim'],
            hidden_size=self.config['hidden_dim'],
            num_layers=self.config['num_layers'],
            batch_first=True,
            dropout=self.config['dropout'] if self.config['num_layers'] > 1 else 0,
            bidirectional=True
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=self.config['hidden_dim'] * 2,  # Bidirectional
            num_heads=4,
            dropout=self.config['dropout'],
            batch_first=True
        )
        
        # Output layers
        self.fc_layers = nn.Sequential(
            nn.Linear(self.config['hidden_dim'] * 2, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(inplace=True),
            nn.Dropout(self.config['dropout']),
            nn.Linear(256, self.config['feature_dim']),
            nn.BatchNorm1d(self.config['feature_dim']),
            nn.Tanh()  # Using tanh for bounded output
        )
        
        # Initialize weights
        self._initialize_weights()
        
    def _initialize_weights(self):
        """Initialize LSTM and attention weights"""
        for name, param in self.lstm.named_parameters():
            if 'weight_ih' in name:
                nn.init.xavier_normal_(param)
            elif 'weight_hh' in name:
                nn.init.orthogonal_(param)
            elif 'bias' in name:
                nn.init.constant_(param, 0)
        
        for m in self.fc_layers.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass for LSTM module
        
        Args:
            x: Input tensor of shape (batch_size, sequence_length, input_dim)
        
        Returns:
            Features tensor of shape (batch_size, feature_dim)
        """
        batch_size = x.size(0)
        
        # LSTM processing
        lstm_out, (hidden, cell) = self.lstm(x)
        
        # Apply attention
        attn_output, attn_weights = self.attention(
            lstm_out, lstm_out, lstm_out
        )
        
        # Use the last hidden state from attention output
        # Or use mean pooling
        if self.training:
            # During training, use mean pooling for stability
            pooled = torch.mean(attn_output, dim=1)
        else:
            # During inference, use last timestep
            pooled = attn_output[:, -1, :]
        
        # Fully connected layers
        features = self.fc_layers(pooled)
        
        return features


class AttentionFusion(nn.Module):
    """Attention-based fusion of CNN and LSTM features"""
    def __init__(self, cnn_feature_dim: int, lstm_feature_dim: int, hidden_dim: int = 128):
        super(AttentionFusion, self).__init__()
        
        # Projection layers
        self.cnn_projection = nn.Linear(cnn_feature_dim, hidden_dim)
        self.lstm_projection = nn.Linear(lstm_feature_dim, hidden_dim)
        
        # Attention weights
        self.attention_weights = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 2),
            nn.Softmax(dim=-1)
        )
        
        # Output projection
        self.output_projection = nn.Linear(hidden_dim * 2, hidden_dim)
        
        # Initialize weights
        self._initialize_weights()
    
    def _initialize_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
    
    def forward(self, cnn_features: torch.Tensor, lstm_features: torch.Tensor) -> torch.Tensor:
        """
        Fuse CNN and LSTM features using attention
        
        Args:
            cnn_features: CNN features tensor (batch_size, cnn_feature_dim)
            lstm_features: LSTM features tensor (batch_size, lstm_feature_dim)
        
        Returns:
            Fused features tensor (batch_size, hidden_dim)
        """
        # Project features to common space
        cnn_proj = self.cnn_projection(cnn_features)
        lstm_proj = self.lstm_projection(lstm_features)
        
        # Concatenate for attention
        combined = torch.cat([cnn_proj, lstm_proj], dim=-1)
        
        # Calculate attention weights
        weights = self.attention_weights(combined)
        
        # Apply attention weights
        cnn_weighted = cnn_proj * weights[:, 0].unsqueeze(-1)
        lstm_weighted = lstm_proj * weights[:, 1].unsqueeze(-1)
        
        # Fuse weighted features
        fused = torch.cat([cnn_weighted, lstm_weighted], dim=-1)
        
        # Final projection
        output = self.output_projection(fused)
        
        return output


class HybridDisasterModel(nn.Module):
    """Hybrid CNN-LSTM model for disaster prediction"""
    def __init__(self, config: Dict):
        super(HybridDisasterModel, self).__init__()
        
        self.config = config
        
        # CNN module for satellite imagery
        self.cnn = CNNModule(config)
        
        # LSTM module for time-series data
        self.lstm = LSTMModule(config)
        
        # Feature fusion with attention
        self.fusion = AttentionFusion(
            cnn_feature_dim=config['cnn']['feature_dim'],
            lstm_feature_dim=config['lstm']['feature_dim'],
            hidden_dim=256
        )
        
        # Classification head
        self.classifier = nn.Sequential(
            nn.Linear(256, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.3),
            nn.Linear(128, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(64, config['xgboost']['num_class'])
        )
        
        # Regression head for severity prediction
        self.severity_regressor = nn.Sequential(
            nn.Linear(256, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(inplace=True),
            nn.Linear(32, 1),
            nn.Sigmoid()  # Output severity between 0 and 1
        )
        
        # Location regression head (latitude, longitude)
        self.location_regressor = nn.Sequential(
            nn.Linear(256, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(inplace=True),
            nn.Dropout(0.2),
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(inplace=True),
            nn.Linear(32, 2),  # lat, lon
            nn.Tanh()  # Output between -1 and 1
        )
        
        # Initialize weights
        self._initialize_weights()
        
        # Apply transfer learning strategy
        if config['cnn']['fine_tune']:
            self._setup_transfer_learning()
    
    def _initialize_weights(self):
        """Initialize all weights in the model"""
        for m in self.classifier.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
        
        for m in self.severity_regressor.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
        
        for m in self.location_regressor.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_normal_(m.weight)
                if m.bias is not None:
                    nn.init.constant_(m.bias, 0)
    
    def _setup_transfer_learning(self):
        """Setup transfer learning strategy"""
        # Freeze CNN backbone initially
        self.cnn.freeze_backbone()
        
        # Unfreeze last few layers for fine-tuning
        # Unfreeze layer4 and fc layers
        for name, param in self.cnn.resnet.named_parameters():
            if 'layer4' in name or 'fc' in name:
                param.requires_grad = True
        
        logger.info("Transfer learning setup complete")
    
    def forward(self, satellite_images: torch.Tensor, time_series: torch.Tensor) -> Dict[str, torch.Tensor]:
        """
        Forward pass of the hybrid model
        
        Args:
            satellite_images: Tensor of shape (batch_size, 3, 224, 224)
            time_series: Tensor of shape (batch_size, sequence_length, input_dim)
        
        Returns:
            Dictionary with predictions
        """
        # Extract features from CNN and LSTM
        cnn_features = self.cnn(satellite_images)
        lstm_features = self.lstm(time_series)
        
        # Fuse features
        fused_features = self.fusion(cnn_features, lstm_features)
        
        # Make predictions
        class_logits = self.classifier(fused_features)
        severity = self.severity_regressor(fused_features)
        location = self.location_regressor(fused_features)
        
        # Scale location from [-1, 1] to actual coordinates
        # Assuming latitude in [-90, 90], longitude in [-180, 180]
        location_scaled = torch.stack([
            location[:, 0] * 90,  # Latitude
            location[:, 1] * 180  # Longitude
        ], dim=1)
        
        return {
            'class_logits': class_logits,
            'severity': severity.squeeze(),
            'location': location_scaled,
            'cnn_features': cnn_features,
            'lstm_features': lstm_features,
            'fused_features': fused_features
        }
    
    def predict(self, satellite_images: torch.Tensor, time_series: torch.Tensor) -> Dict[str, Any]:
        """
        Make predictions with the model
        
        Args:
            satellite_images: Input satellite images
            time_series: Input time series data
        
        Returns:
            Dictionary with predictions and probabilities
        """
        self.eval()
        
        with torch.no_grad():
            outputs = self.forward(satellite_images, time_series)
            
            # Convert logits to probabilities
            class_probs = F.softmax(outputs['class_logits'], dim=-1)
            predicted_class = torch.argmax(class_probs, dim=-1)
            
            # Get confidence scores
            confidence = torch.max(class_probs, dim=-1)[0]
            
            return {
                'event_type': predicted_class.cpu().numpy(),
                'probability': confidence.cpu().numpy(),
                'severity': outputs['severity'].cpu().numpy(),
                'location': outputs['location'].cpu().numpy(),
                'class_probabilities': class_probs.cpu().numpy()
            }
    
    def extract_features(self, satellite_images: torch.Tensor, time_series: torch.Tensor) -> Dict[str, np.ndarray]:
        """
        Extract features from CNN and LSTM for XGBoost
        
        Args:
            satellite_images: Input satellite images
            time_series: Input time series data
        
        Returns:
            Dictionary with extracted features
        """
        self.eval()
        
        with torch.no_grad():
            outputs = self.forward(satellite_images, time_series)
            
            return {
                'cnn_features': outputs['cnn_features'].cpu().numpy(),
                'lstm_features': outputs['lstm_features'].cpu().numpy(),
                'fused_features': outputs['fused_features'].cpu().numpy()
            }
    
    def get_model_summary(self) -> Dict:
        """Get model summary including parameter counts"""
        total_params = sum(p.numel() for p in self.parameters())
        trainable_params = sum(p.numel() for p in self.parameters() if p.requires_grad)
        
        return {
            'total_parameters': total_params,
            'trainable_parameters': trainable_params,
            'cnn_parameters': sum(p.numel() for p in self.cnn.parameters()),
            'lstm_parameters': sum(p.numel() for p in self.lstm.parameters()),
            'fusion_parameters': sum(p.numel() for p in self.fusion.parameters()),
            'classifier_parameters': sum(p.numel() for p in self.classifier.parameters()),
            'non_trainable_percentage': 100 * (1 - trainable_params / total_params)
        }


class MonteCarloDropoutModel(HybridDisasterModel):
    """Hybrid model with Monte Carlo dropout for uncertainty estimation"""
    def __init__(self, config: Dict, mc_dropout_rate: float = 0.3, num_samples: int = 10):
        super().__init__(config)
        
        self.mc_dropout_rate = mc_dropout_rate
        self.num_samples = num_samples
        
        # Enable dropout during inference
        self.train()
        
    def mc_predict(self, satellite_images: torch.Tensor, time_series: torch.Tensor) -> Dict[str, Any]:
        """
        Make predictions with Monte Carlo dropout for uncertainty estimation
        
        Args:
            satellite_images: Input satellite images
            time_series: Input time series data
        
        Returns:
            Dictionary with predictions and uncertainty estimates
        """
        # Enable dropout for MC sampling
        self.train()
        
        predictions = []
        severities = []
        locations = []
        
        with torch.no_grad():
            for _ in range(self.num_samples):
                outputs = self.forward(satellite_images, time_series)
                
                # Get probabilities
                probs = F.softmax(outputs['class_logits'], dim=-1)
                
                predictions.append(probs.cpu().numpy())
                severities.append(outputs['severity'].cpu().numpy())
                locations.append(outputs['location'].cpu().numpy())
        
        # Convert to arrays
        predictions = np.stack(predictions, axis=0)  # (num_samples, batch_size, num_classes)
        severities = np.stack(severities, axis=0)    # (num_samples, batch_size)
        locations = np.stack(locations, axis=0)      # (num_samples, batch_size, 2)
        
        # Calculate statistics
        mean_predictions = np.mean(predictions, axis=0)
        std_predictions = np.std(predictions, axis=0)
        
        mean_severity = np.mean(severities, axis=0)
        std_severity = np.std(severities, axis=0)
        
        mean_location = np.mean(locations, axis=0)
        std_location = np.std(locations, axis=0)
        
        # Predicted class
        predicted_class = np.argmax(mean_predictions, axis=-1)
        
        # Confidence and uncertainty
        confidence = np.max(mean_predictions, axis=-1)
        uncertainty = np.mean(std_predictions, axis=-1)
        
        return {
            'event_type': predicted_class,
            'probability': confidence,
            'uncertainty': uncertainty,
            'severity': mean_severity,
            'severity_uncertainty': std_severity,
            'location': mean_location,
            'location_uncertainty': std_location,
            'mean_predictions': mean_predictions,
            'std_predictions': std_predictions,
            'mc_samples': predictions
        }