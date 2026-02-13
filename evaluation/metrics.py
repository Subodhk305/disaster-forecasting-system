"""
Comprehensive metrics calculation for model evaluation
"""

import numpy as np
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report,
    mean_absolute_error, mean_squared_error, r2_score,
    log_loss, brier_score_loss, cohen_kappa_score,
    matthews_corrcoef
)
import pandas as pd
from typing import Dict, List, Tuple, Any

class DisasterMetricsCalculator:
    """Calculate all metrics for disaster forecasting evaluation"""
    
    @staticmethod
    def classification_metrics(y_true, y_pred, y_proba=None, average='weighted'):
        """Calculate all classification metrics"""
        
        metrics = {
            'accuracy': accuracy_score(y_true, y_pred),
            'precision': precision_score(y_true, y_pred, average=average),
            'recall': recall_score(y_true, y_pred, average=average),
            'f1_score': f1_score(y_true, y_pred, average=average),
            'kappa': cohen_kappa_score(y_true, y_pred),
            'mcc': matthews_corrcoef(y_true, y_pred)
        }
        
        if y_proba is not None:
            try:
                metrics['roc_auc'] = roc_auc_score(y_true, y_proba, multi_class='ovr')
                metrics['log_loss'] = log_loss(y_true, y_proba)
            except:
                metrics['roc_auc'] = 0.0
                metrics['log_loss'] = 0.0
        
        # Round to 3 decimal places
        return {k: round(float(v), 3) for k, v in metrics.items()}
    
    @staticmethod
    def regression_metrics(y_true, y_pred):
        """Calculate regression metrics for severity prediction"""
        
        return {
            'mae': mean_absolute_error(y_true, y_pred),
            'mse': mean_squared_error(y_true, y_pred),
            'rmse': np.sqrt(mean_squared_error(y_true, y_pred)),
            'r2': r2_score(y_true, y_pred)
        }
    
    @staticmethod
    def per_class_metrics(y_true, y_pred, class_names):
        """Calculate metrics per disaster type"""
        
        report = classification_report(y_true, y_pred, 
                                     target_names=class_names, 
                                     output_dict=True)
        return report
    
    @staticmethod
    def confusion_matrix_data(y_true, y_pred, class_names):
        """Generate confusion matrix with percentages"""
        
        cm = confusion_matrix(y_true, y_pred)
        cm_percentage = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis] * 100
        
        return {
            'counts': cm.tolist(),
            'percentages': cm_percentage.tolist(),
            'class_names': class_names
        }
    
    @staticmethod
    def expected_performance_summary():
        """Return expected performance from research paper"""
        
        return {
            'hybrid_model': {
                'f1_score': 0.87,
                'roc_auc': 0.93,
                'precision': 0.89,
                'recall': 0.86,
                'improvement_vs_cnn': 0.08,
                'improvement_vs_lstm': 0.06
            },
            'major_earthquake': {
                'precision': 0.92,
                'recall': 0.89
            },
            'optimization': {
                'cost_reduction': 0.234,
                'time_improvement': 0.335,
                'demand_satisfaction': 1.0
            }
        }