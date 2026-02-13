import numpy as np
from imblearn.over_sampling import SMOTE
from imblearn.combine import SMOTETomek
import pandas as pd
import logging
from typing import Tuple, List, Dict, Any

logger = logging.getLogger(__name__)

class SMOTEHandler:
    def __init__(self):
        self.smote = SMOTE(random_state=42, k_neighbors=5)
        self.smote_tomek = SMOTETomek(random_state=42)
        
        # Class imbalance thresholds
        self.minority_threshold = 0.1  # 10% minority class threshold
        self.min_samples = 50  # Minimum samples to apply SMOTE
        
    def apply_smote_if_needed(self, data: List[Dict], source: str) -> List[Dict]:
        """
        Apply SMOTE if class imbalance is detected
        Only applies to training data (historical data)
        """
        try:
            if source not in ['usgs', 'emdat']:
                return data  # Only apply to disaster data
            
            if len(data) < self.min_samples:
                logger.info(f"Not enough samples ({len(data)}) for SMOTE")
                return data
            
            # Convert to DataFrame for easier manipulation
            df = pd.DataFrame(data)
            
            # Check if we have labels for classification
            if 'disaster_type' in df.columns or 'magnitude_category' in df.columns:
                # Determine target column
                if 'disaster_type' in df.columns:
                    target_col = 'disaster_type'
                else:
                    target_col = 'magnitude_category'
                
                # Check class distribution
                class_counts = df[target_col].value_counts()
                total_samples = len(df)
                
                # Identify minority classes
                minority_classes = []
                for cls, count in class_counts.items():
                    proportion = count / total_samples
                    if proportion < self.minority_threshold:
                        minority_classes.append(cls)
                        logger.info(f"Minority class detected: {cls} ({count}/{total_samples} = {proportion:.2%})")
                
                if not minority_classes:
                    logger.info("No significant class imbalance detected")
                    return data
                
                # Prepare features and labels
                feature_cols = self._get_feature_columns(df, source)
                if not feature_cols:
                    logger.warning("No suitable feature columns found for SMOTE")
                    return data
                
                # Handle missing values
                df_features = df[feature_cols].fillna(0)
                
                # Encode labels
                from sklearn.preprocessing import LabelEncoder
                le = LabelEncoder()
                y_encoded = le.fit_transform(df[target_col])
                
                # Apply SMOTE
                logger.info(f"Applying SMOTE to balance {len(minority_classes)} minority classes")
                
                try:
                    X_resampled, y_resampled = self.smote_tomek.fit_resample(df_features, y_encoded)
                    
                    # Decode labels back
                    y_decoded = le.inverse_transform(y_resampled)
                    
                    # Create resampled data
                    resampled_data = []
                    
                    # Original data
                    for idx, row in df.iterrows():
                        if idx < len(X_resampled):
                            new_row = row.to_dict()
                            
                            # Update features (for original rows, keep mostly same)
                            for i, col in enumerate(feature_cols):
                                if col in new_row:
                                    new_row[col] = float(X_resampled[idx, i])
                            
                            new_row[target_col] = y_decoded[idx]
                            resampled_data.append(new_row)
                    
                    # Synthetic samples (beyond original count)
                    for idx in range(len(df), len(X_resampled)):
                        synthetic_row = {}
                        
                        # Add synthetic features
                        for i, col in enumerate(feature_cols):
                            synthetic_row[col] = float(X_resampled[idx, i])
                        
                        # Add label
                        synthetic_row[target_col] = y_decoded[idx]
                        
                        # Add metadata
                        synthetic_row['source'] = f"{source}_synthetic"
                        synthetic_row['is_synthetic'] = True
                        synthetic_row['synthetic_id'] = f"syn_{source}_{idx}"
                        
                        # Copy other fields from nearest real sample
                        nearest_idx = idx % len(df)
                        for col in df.columns:
                            if col not in feature_cols + [target_col, 'source']:
                                synthetic_row[col] = df.iloc[nearest_idx][col]
                        
                        resampled_data.append(synthetic_row)
                    
                    logger.info(f"SMOTE applied: {len(df)} -> {len(resampled_data)} samples")
                    return resampled_data
                    
                except Exception as smote_error:
                    logger.error(f"SMOTE application failed: {smote_error}")
                    return data
                
            else:
                logger.info("No classification labels found, skipping SMOTE")
                return data
                
        except Exception as e:
            logger.error(f"Error in SMOTE handling: {e}")
            return data
    
    def _get_feature_columns(self, df: pd.DataFrame, source: str) -> List[str]:
        """Get suitable feature columns for SMOTE based on data source"""
        common_features = [
            'latitude', 'longitude', 'severity_score', 
            'impact_level', 'economic_impact_score', 'human_impact_score'
        ]
        
        source_specific = {
            'usgs': ['magnitude', 'depth_km', 'seismic_energy', 'significance'],
            'emdat': ['total_deaths', 'total_affected', 'total_damage_usd', 'duration_days'],
            'noaa': ['precipitation_mm', 'max_temp_c', 'min_temp_c', 'avg_wind_ms'],
            'nasa': ['fire_risk_score', 'drought_risk_score', 'flood_risk_score']
        }
        
        features = []
        
        # Add common features that exist
        for feat in common_features:
            if feat in df.columns:
                features.append(feat)
        
        # Add source-specific features
        if source in source_specific:
            for feat in source_specific[source]:
                if feat in df.columns:
                    features.append(feat)
        
        # Ensure all features are numeric
        numeric_features = []
        for feat in features:
            if pd.api.types.is_numeric_dtype(df[feat]):
                numeric_features.append(feat)
            else:
                logger.debug(f"Skipping non-numeric feature: {feat}")
        
        return numeric_features
    
    def calculate_class_imbalance(self, labels: List) -> Dict:
        """Calculate class imbalance metrics"""
        from collections import Counter
        
        counter = Counter(labels)
        total = len(labels)
        
        metrics = {
            'total_samples': total,
            'class_distribution': dict(counter),
            'class_proportions': {cls: count/total for cls, count in counter.items()},
            'num_classes': len(counter),
            'imbalance_ratio': max(counter.values()) / min(counter.values()) if len(counter) > 1 else 1.0
        }
        
        # Identify minority/majority classes
        if len(counter) > 1:
            sorted_classes = sorted(counter.items(), key=lambda x: x[1])
            metrics['minority_classes'] = [cls for cls, count in sorted_classes[:len(sorted_classes)//3]]
            metrics['majority_classes'] = [cls for cls, count in sorted_classes[-len(sorted_classes)//3:]]
        
        return metrics
    
    def validate_synthetic_samples(self, original_data: List[Dict], synthetic_data: List[Dict]) -> Dict:
        """Validate quality of synthetic samples"""
        if not synthetic_data:
            return {'valid': False, 'message': 'No synthetic data'}
        
        try:
            orig_df = pd.DataFrame(original_data)
            synth_df = pd.DataFrame(synthetic_data)
            
            # Only compare numeric columns
            numeric_cols = orig_df.select_dtypes(include=[np.number]).columns
            
            validation_results = {
                'valid': True,
                'original_count': len(orig_df),
                'synthetic_count': len(synth_df),
                'statistics': {}
            }
            
            # Compare statistics for each numeric column
            for col in numeric_cols:
                if col in synth_df.columns:
                    orig_mean = orig_df[col].mean()
                    synth_mean = synth_df[col].mean()
                    orig_std = orig_df[col].std()
                    synth_std = synth_df[col].std()
                    
                    validation_results['statistics'][col] = {
                        'original_mean': float(orig_mean),
                        'synthetic_mean': float(synth_mean),
                        'original_std': float(orig_std),
                        'synthetic_std': float(synth_std),
                        'mean_difference': float(abs(orig_mean - synth_mean)),
                        'std_difference': float(abs(orig_std - synth_std)),
                        'within_1_std': abs(orig_mean - synth_mean) < orig_std,
                        'within_2_std': abs(orig_mean - synth_mean) < 2 * orig_std
                    }
                    
                    # Flag if synthetic data is too different
                    if abs(orig_mean - synth_mean) > 2 * orig_std:
                        validation_results['valid'] = False
                        validation_results['message'] = f'Synthetic data too different in column {col}'
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating synthetic samples: {e}")
            return {'valid': False, 'message': str(e)}