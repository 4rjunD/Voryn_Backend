"""
Prediction Pipeline for TRUE Revenue Pipeline

Implements the ML prediction pipeline with uncertainty quantification.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, date
import logging

from .models import MLStack
from .prior import PhysicsPrior, PhysicsPriorResult
from .conformal import ConformalPredictor
from .datasets import DatasetBuilder

logger = logging.getLogger(__name__)

@dataclass
class PredictionResult:
    """Result of prediction pipeline."""
    predictions: np.ndarray
    confidence_intervals: Dict[str, np.ndarray]
    physics_prior: PhysicsPriorResult
    feature_importance: Dict[str, float]
    uncertainty_metrics: Dict[str, float]

class PredictionPipeline:
    """ML prediction pipeline with uncertainty quantification."""
    
    def __init__(self, 
                 target_column: str = 'revenue_usd',
                 date_column: str = 'date',
                 company_column: str = 'company_id'):
        self.target_column = target_column
        self.date_column = date_column
        self.company_column = company_column
        self.dataset_builder = DatasetBuilder(
            target_column=target_column,
            date_column=date_column,
            company_column=company_column
        )
        self.physics_prior = PhysicsPrior()
        self.ml_model = None
        self.conformal_predictor = None
    
    def load_model(self, model: MLStack, conformal_predictor: ConformalPredictor):
        """Load trained model and conformal predictor."""
        self.ml_model = model
        self.conformal_predictor = conformal_predictor
        logger.info("Model and conformal predictor loaded")
    
    def predict(self, 
                features_df: pd.DataFrame,
                constraints_df: Optional[pd.DataFrame] = None,
                confidence_level: float = 0.9) -> PredictionResult:
        """Make predictions with uncertainty quantification."""
        
        if self.ml_model is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        # Build prediction dataset
        X = self.dataset_builder.build_prediction_dataset(features_df, constraints_df)
        
        # Validate dataset
        validation = self.dataset_builder.validate_dataset(X)
        if not validation['valid']:
            raise ValueError(f"Dataset validation failed: {validation['issues']}")
        
        # Get ML predictions
        ml_predictions = self.ml_model.predict(X)
        
        # Get conformal intervals
        if self.conformal_predictor:
            intervals = self.conformal_predictor.predict_intervals(X, confidence_level)
        else:
            # Fallback to simple uncertainty estimation
            intervals = self._estimate_uncertainty(ml_predictions)
        
        # Get physics prior estimates
        physics_results = []
        for i, row in X.iterrows():
            # Extract relevant features for physics prior
            volume = row.get('volume_bbl', 1000000)  # Default volume
            price = row.get('price_usd_bbl', 80.0)   # Default price
            product_type = row.get('product_type', 'crude')
            country = row.get('country', 'Nigeria')
            company_type = row.get('company_type', 'international')
            
            physics_result = self.physics_prior.estimate_revenue(
                volume_bbl=volume,
                price_usd_bbl=price,
                product_type=product_type,
                country=country,
                company_type=company_type
            )
            physics_results.append(physics_result)
        
        # Blend ML and physics predictions
        blended_predictions = self._blend_predictions(ml_predictions, physics_results)
        
        # Calculate uncertainty metrics
        uncertainty_metrics = self._calculate_uncertainty_metrics(
            blended_predictions, intervals, physics_results
        )
        
        # Get feature importance
        feature_importance = self.ml_model.get_feature_importance()
        
        return PredictionResult(
            predictions=blended_predictions,
            confidence_intervals=intervals,
            physics_prior=physics_results[0] if physics_results else None,
            feature_importance=feature_importance,
            uncertainty_metrics=uncertainty_metrics
        )
    
    def _estimate_uncertainty(self, predictions: np.ndarray) -> Dict[str, np.ndarray]:
        """Estimate uncertainty when conformal predictor is not available."""
        # Simple uncertainty estimation based on prediction variance
        std_dev = np.std(predictions) * 0.1  # 10% of standard deviation
        lower = predictions - 1.96 * std_dev  # 95% confidence
        upper = predictions + 1.96 * std_dev
        
        return {
            'predictions': predictions,
            'lower': lower,
            'upper': upper,
            'width': upper - lower,
            'confidence_level': 0.95
        }
    
    def _blend_predictions(self, 
                          ml_predictions: np.ndarray, 
                          physics_results: List[PhysicsPriorResult]) -> np.ndarray:
        """Blend ML and physics predictions."""
        if not physics_results:
            return ml_predictions
        
        physics_predictions = np.array([r.estimated_revenue for r in physics_results])
        physics_confidence = np.array([r.confidence for r in physics_results])
        
        # Weight by confidence (higher confidence = more weight)
        ml_weight = 0.7  # Base weight for ML
        physics_weight = 0.3  # Base weight for physics
        
        # Adjust weights based on confidence
        ml_confidence = 0.8  # Assume ML confidence
        avg_physics_confidence = np.mean(physics_confidence)
        
        if avg_physics_confidence > ml_confidence:
            physics_weight = 0.4
            ml_weight = 0.6
        elif avg_physics_confidence < 0.5:
            physics_weight = 0.1
            ml_weight = 0.9
        
        # Blend predictions
        blended = ml_weight * ml_predictions + physics_weight * physics_predictions
        
        logger.info(f"Blended predictions: ML weight={ml_weight:.2f}, Physics weight={physics_weight:.2f}")
        
        return blended
    
    def _calculate_uncertainty_metrics(self, 
                                     predictions: np.ndarray,
                                     intervals: Dict[str, np.ndarray],
                                     physics_results: List[PhysicsPriorResult]) -> Dict[str, float]:
        """Calculate uncertainty metrics."""
        metrics = {
            'prediction_std': float(np.std(predictions)),
            'prediction_range': float(np.max(predictions) - np.min(predictions)),
            'avg_interval_width': float(np.mean(intervals['width'])),
            'interval_coverage': 0.95,  # Would be calculated from validation
        }
        
        if physics_results:
            physics_uncertainty = [r.uncertainty for r in physics_results]
            metrics['avg_physics_uncertainty'] = float(np.mean(physics_uncertainty))
            metrics['physics_confidence'] = float(np.mean([r.confidence for r in physics_results]))
        
        return metrics
    
    def explain_prediction(self, 
                          features_df: pd.DataFrame,
                          sample_idx: int = 0) -> Dict[str, Any]:
        """Explain a single prediction."""
        if self.ml_model is None:
            raise ValueError("Model not loaded. Call load_model() first.")
        
        # Build dataset
        X = self.dataset_builder.build_prediction_dataset(features_df)
        
        # Get prediction
        prediction = self.ml_model.predict(X.iloc[[sample_idx]])[0]
        
        # Get feature importance
        importance = self.ml_model.get_feature_importance()
        
        # Get feature values
        feature_values = X.iloc[sample_idx].to_dict()
        
        # Calculate contributions
        contributions = {}
        for feature, value in feature_values.items():
            if feature in importance:
                contributions[feature] = value * importance[feature]
        
        # Get physics prior explanation
        physics_explanation = None
        if hasattr(self, 'physics_prior'):
            volume = feature_values.get('volume_bbl', 1000000)
            price = feature_values.get('price_usd_bbl', 80.0)
            product_type = feature_values.get('product_type', 'crude')
            country = feature_values.get('country', 'Nigeria')
            company_type = feature_values.get('company_type', 'international')
            
            physics_result = self.physics_prior.estimate_revenue(
                volume_bbl=volume,
                price_usd_bbl=price,
                product_type=product_type,
                country=country,
                company_type=company_type
            )
            
            physics_explanation = {
                'estimated_revenue': physics_result.estimated_revenue,
                'confidence': physics_result.confidence,
                'netback_factor': physics_result.netback_factor,
                'components': physics_result.components
            }
        
        return {
            'prediction': prediction,
            'feature_values': feature_values,
            'feature_contributions': contributions,
            'top_features': sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True)[:10],
            'physics_explanation': physics_explanation
        }
    
    def batch_predict(self, 
                     features_df: pd.DataFrame,
                     constraints_df: Optional[pd.DataFrame] = None,
                     confidence_level: float = 0.9) -> List[PredictionResult]:
        """Make batch predictions."""
        # For now, just return single prediction wrapped in list
        # In practice, this would handle batching efficiently
        result = self.predict(features_df, constraints_df, confidence_level)
        return [result]

def create_prediction_pipeline() -> PredictionPipeline:
    """Create a default prediction pipeline."""
    return PredictionPipeline()


