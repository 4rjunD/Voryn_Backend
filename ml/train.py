"""
Training Pipeline for TRUE Revenue Pipeline

Implements the ML training pipeline with temporal cross-validation.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, date
import logging
import asyncio

from .models import MLStack, create_default_ml_stack, ModelMetrics
from .datasets import DatasetBuilder, TemporalSplitter, create_sample_dataset
from .prior import PhysicsPrior
from .conformal import ConformalPredictor

logger = logging.getLogger(__name__)

@dataclass
class TrainingResult:
    """Result of training pipeline."""
    model: MLStack
    metrics: Dict[str, ModelMetrics]
    feature_importance: Dict[str, float]
    training_time: float
    n_splits: int
    best_split: int
    best_metrics: ModelMetrics

class TrainingPipeline:
    """ML training pipeline with temporal cross-validation."""
    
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
        self.temporal_splitter = TemporalSplitter(
            train_months=24,
            test_months=6,
            gap_months=1
        )
        self.physics_prior = PhysicsPrior()
        self.conformal_predictor = None
    
    async def start_training(self, 
                           start_date: date,
                           end_date: date,
                           features_df: Optional[pd.DataFrame] = None,
                           labels_df: Optional[pd.DataFrame] = None,
                           constraints_df: Optional[pd.DataFrame] = None) -> str:
        """Start training pipeline asynchronously."""
        run_id = f"training_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        try:
            logger.info(f"Starting training run {run_id}")
            
            # Use sample data if not provided
            if features_df is None or labels_df is None:
                logger.info("Using sample data for training")
                features_df, labels_df = create_sample_dataset(
                    n_samples=1000,
                    start_date=start_date.strftime('%Y-%m-%d')
                )
            
            # Build dataset
            X, y = self.dataset_builder.build_training_dataset(
                features_df, labels_df, constraints_df
            )
            
            # Validate dataset
            validation = self.dataset_builder.validate_dataset(X, y)
            if not validation['valid']:
                raise ValueError(f"Dataset validation failed: {validation['issues']}")
            
            logger.info(f"Dataset validation passed: {validation['n_samples']} samples, {validation['n_features']} features")
            
            # Create temporal splits
            splits = self.temporal_splitter.split(X, y, self.date_column)
            if not splits:
                raise ValueError("No valid temporal splits created")
            
            logger.info(f"Created {len(splits)} temporal splits")
            
            # Train models on each split
            all_metrics = {}
            best_score = -np.inf
            best_split = 0
            
            for i, split in enumerate(splits):
                logger.info(f"Training on split {i+1}/{len(splits)}")
                
                # Create and train model
                model = create_default_ml_stack()
                model.fit(split.train_X, split.train_y)
                
                # Evaluate on test set
                metrics = model.evaluate(split.test_X, split.test_y)
                all_metrics[f"split_{i}"] = metrics
                
                # Track best model
                if metrics.r2 > best_score:
                    best_score = metrics.r2
                    best_split = i
                    best_model = model
                
                logger.info(f"Split {i+1} metrics: R²={metrics.r2:.3f}, RMSE={metrics.rmse:.2f}")
            
            # Train final model on all data
            logger.info("Training final model on all data")
            final_model = create_default_ml_stack()
            final_model.fit(X, y)
            
            # Calculate average metrics
            avg_metrics = self._calculate_average_metrics(all_metrics)
            
            # Create training result
            result = TrainingResult(
                model=final_model,
                metrics=all_metrics,
                feature_importance=final_model.get_feature_importance(),
                training_time=0.0,  # Would be calculated in real implementation
                n_splits=len(splits),
                best_split=best_split,
                best_metrics=avg_metrics
            )
            
            # Train conformal predictor
            logger.info("Training conformal predictor")
            self.conformal_predictor = ConformalPredictor()
            self.conformal_predictor.fit(X, y, final_model)
            
            logger.info(f"Training completed successfully: {run_id}")
            return run_id
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            raise
    
    def _calculate_average_metrics(self, all_metrics: Dict[str, ModelMetrics]) -> ModelMetrics:
        """Calculate average metrics across all splits."""
        if not all_metrics:
            return ModelMetrics(0, 0, 0, 0, 0)
        
        avg_mse = np.mean([m.mse for m in all_metrics.values()])
        avg_rmse = np.mean([m.rmse for m in all_metrics.values()])
        avg_r2 = np.mean([m.r2 for m in all_metrics.values()])
        avg_mae = np.mean([m.mae for m in all_metrics.values()])
        avg_mape = np.mean([m.mape for m in all_metrics.values()])
        
        return ModelMetrics(
            mse=avg_mse,
            rmse=avg_rmse,
            r2=avg_r2,
            mae=avg_mae,
            mape=avg_mape
        )
    
    def predict_with_uncertainty(self, 
                                X: pd.DataFrame,
                                confidence_level: float = 0.9) -> Dict[str, Any]:
        """Make predictions with uncertainty quantification."""
        if not self.conformal_predictor:
            raise ValueError("Conformal predictor not trained. Run training first.")
        
        # Get point predictions
        predictions = self.conformal_predictor.model.predict(X)
        
        # Get prediction intervals
        intervals = self.conformal_predictor.predict_intervals(
            X, confidence_level=confidence_level
        )
        
        return {
            'predictions': predictions,
            'intervals': intervals,
            'confidence_level': confidence_level,
            'n_samples': len(X)
        }
    
    def get_feature_importance(self, top_n: int = 20) -> Dict[str, float]:
        """Get top N most important features."""
        if not hasattr(self, 'model'):
            raise ValueError("Model not trained. Run training first.")
        
        importance = self.model.get_feature_importance()
        sorted_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_features[:top_n])
    
    def explain_prediction(self, 
                          X: pd.DataFrame, 
                          sample_idx: int = 0) -> Dict[str, Any]:
        """Explain a single prediction."""
        if not hasattr(self, 'model'):
            raise ValueError("Model not trained. Run training first.")
        
        # Get prediction
        prediction = self.model.predict(X.iloc[[sample_idx]])[0]
        
        # Get feature importance
        importance = self.model.get_feature_importance()
        
        # Get feature values for this sample
        feature_values = X.iloc[sample_idx].to_dict()
        
        # Calculate feature contributions (simplified)
        contributions = {}
        for feature, value in feature_values.items():
            if feature in importance:
                # Simple linear contribution (would be more sophisticated in practice)
                contributions[feature] = value * importance[feature]
        
        return {
            'prediction': prediction,
            'feature_values': feature_values,
            'feature_contributions': contributions,
            'top_features': sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True)[:10]
        }

def create_training_pipeline() -> TrainingPipeline:
    """Create a default training pipeline."""
    return TrainingPipeline()

# Example usage
async def main():
    """Example usage of the training pipeline."""
    pipeline = create_training_pipeline()
    
    # Start training
    run_id = await pipeline.start_training(
        start_date=date(2020, 1, 1),
        end_date=date(2023, 12, 31)
    )
    
    print(f"Training completed: {run_id}")
    
    # Make predictions
    X_test, _ = create_sample_dataset(n_samples=100, start_date='2024-01-01')
    predictions = pipeline.predict_with_uncertainty(X_test)
    
    print(f"Predictions made for {predictions['n_samples']} samples")

if __name__ == "__main__":
    asyncio.run(main())


