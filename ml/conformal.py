"""
Conformal Intervals Module for TRUE Revenue Pipeline

Implements conformal prediction intervals for uncertainty quantification
in revenue estimation.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from sklearn.model_selection import KFold
import logging

logger = logging.getLogger(__name__)

class ConformalPredictor:
    """Conformal prediction for uncertainty quantification."""
    
    def __init__(self, confidence_level: float = 0.9):
        self.confidence_level = confidence_level
        self.model = None
        self.residuals = None
        self.quantile = None
    
    def fit(self, X: pd.DataFrame, y: pd.Series, model):
        """Fit the conformal predictor."""
        self.model = model
        
        # Get predictions on training data
        predictions = model.predict(X)
        
        # Calculate residuals
        self.residuals = np.abs(y - predictions)
        
        # Calculate quantile for confidence level
        self.quantile = np.quantile(self.residuals, self.confidence_level)
        
        logger.info(f"Conformal predictor fitted with quantile {self.quantile:.3f}")
    
    def predict_intervals(self, X: pd.DataFrame, confidence_level: float = None) -> Dict[str, np.ndarray]:
        """Predict conformal intervals."""
        if self.model is None:
            raise ValueError("Conformal predictor not fitted")
        
        if confidence_level is None:
            confidence_level = self.confidence_level
        
        # Get point predictions
        predictions = self.model.predict(X)
        
        # Calculate intervals
        quantile = np.quantile(self.residuals, confidence_level)
        lower = predictions - quantile
        upper = predictions + quantile
        
        return {
            'predictions': predictions,
            'lower': lower,
            'upper': upper,
            'width': upper - lower,
            'confidence_level': confidence_level
        }

@dataclass
class ConformalInterval:
    """Conformal prediction interval."""
    
    lower: float
    upper: float
    confidence_level: float
    width: float
    center: float
    coverage: Optional[float] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        self.width = self.upper - self.lower
        self.center = (self.upper + self.lower) / 2

class ConformalIntervals:
    """Conformal prediction intervals for uncertainty quantification."""
    
    def __init__(self, confidence_levels: List[float] = [0.8, 0.9, 0.95]):
        self.confidence_levels = confidence_levels
        self.calibration_scores = {}
        self.quantiles = {}
        self.is_calibrated = False
    
    def calibrate(self,
                  X_cal: np.ndarray,
                  y_cal: np.ndarray,
                  model,
                  method: str = "residual") -> None:
        """
        Calibrate conformal intervals using calibration data.
        
        Args:
            X_cal: Calibration features
            y_cal: Calibration targets
            model: Trained model for prediction
            method: Calibration method (residual, quantile, or conformal)
        """
        if method == "residual":
            self._calibrate_residual_method(X_cal, y_cal, model)
        elif method == "quantile":
            self._calibrate_quantile_method(X_cal, y_cal, model)
        elif method == "conformal":
            self._calibrate_conformal_method(X_cal, y_cal, model)
        else:
            raise ValueError(f"Unknown calibration method: {method}")
        
        self.is_calibrated = True
        logger.info(f"Calibrated conformal intervals using {method} method")
    
    def _calibrate_residual_method(self,
                                  X_cal: np.ndarray,
                                  y_cal: np.ndarray,
                                  model) -> None:
        """Calibrate using residual-based method."""
        # Get predictions
        y_pred = model.predict(X_cal)
        
        # Calculate residuals
        residuals = np.abs(y_cal - y_pred)
        
        # Calculate quantiles for each confidence level
        for alpha in self.confidence_levels:
            quantile = np.quantile(residuals, alpha)
            self.quantiles[alpha] = quantile
            self.calibration_scores[alpha] = residuals
    
    def _calibrate_quantile_method(self,
                                  X_cal: np.ndarray,
                                  y_cal: np.ndarray,
                                  model) -> None:
        """Calibrate using quantile regression method."""
        # This would require a quantile regression model
        # For now, fall back to residual method
        logger.warning("Quantile method not implemented, using residual method")
        self._calibrate_residual_method(X_cal, y_cal, model)
    
    def _calibrate_conformal_method(self,
                                   X_cal: np.ndarray,
                                   y_cal: np.ndarray,
                                   model) -> None:
        """Calibrate using conformal prediction method."""
        # Get predictions
        y_pred = model.predict(X_cal)
        
        # Calculate conformity scores (absolute residuals)
        conformity_scores = np.abs(y_cal - y_pred)
        
        # Calculate quantiles for each confidence level
        for alpha in self.confidence_levels:
            # Conformal quantile is (1 + alpha) / (n + 1)
            n = len(conformity_scores)
            conformal_quantile = (1 + alpha) * n / (n + 1)
            quantile_idx = min(int(conformal_quantile), n - 1)
            
            # Sort scores and get quantile
            sorted_scores = np.sort(conformity_scores)
            quantile = sorted_scores[quantile_idx]
            
            self.quantiles[alpha] = quantile
            self.calibration_scores[alpha] = conformity_scores
    
    def predict_interval(self,
                        X: np.ndarray,
                        model,
                        confidence_level: float = 0.9) -> List[ConformalInterval]:
        """
        Predict conformal intervals for new data.
        
        Args:
            X: Features for prediction
            model: Trained model
            confidence_level: Desired confidence level
            
        Returns:
            List of ConformalInterval objects
        """
        if not self.is_calibrated:
            raise ValueError("Conformal intervals not calibrated. Call calibrate() first.")
        
        if confidence_level not in self.quantiles:
            raise ValueError(f"Confidence level {confidence_level} not calibrated")
        
        # Get point predictions
        y_pred = model.predict(X)
        
        # Get quantile for confidence level
        quantile = self.quantiles[confidence_level]
        
        # Create intervals
        intervals = []
        for i, pred in enumerate(y_pred):
            interval = ConformalInterval(
                lower=pred - quantile,
                upper=pred + quantile,
                confidence_level=confidence_level,
                coverage=None,
                metadata={"quantile": quantile, "prediction": pred}
            )
            intervals.append(interval)
        
        return intervals
    
    def predict_intervals(self,
                         X: np.ndarray,
                         model,
                         confidence_levels: Optional[List[float]] = None) -> Dict[float, List[ConformalInterval]]:
        """
        Predict intervals for multiple confidence levels.
        
        Args:
            X: Features for prediction
            model: Trained model
            confidence_levels: List of confidence levels
            
        Returns:
            Dictionary mapping confidence levels to intervals
        """
        if confidence_levels is None:
            confidence_levels = self.confidence_levels
        
        intervals = {}
        for alpha in confidence_levels:
            intervals[alpha] = self.predict_interval(X, model, alpha)
        
        return intervals
    
    def evaluate_coverage(self,
                         X_test: np.ndarray,
                         y_test: np.ndarray,
                         model,
                         confidence_level: float = 0.9) -> float:
        """
        Evaluate coverage of conformal intervals on test data.
        
        Args:
            X_test: Test features
            y_test: Test targets
            model: Trained model
            confidence_level: Confidence level to evaluate
            
        Returns:
            Coverage rate (fraction of test points within interval)
        """
        intervals = self.predict_interval(X_test, model, confidence_level)
        
        coverage_count = 0
        for i, (y_true, interval) in enumerate(zip(y_test, intervals)):
            if interval.lower <= y_true <= interval.upper:
                coverage_count += 1
        
        coverage_rate = coverage_count / len(y_test)
        
        # Update coverage in intervals
        for interval in intervals:
            interval.coverage = coverage_rate
        
        logger.info(f"Coverage rate for {confidence_level:.1%} intervals: {coverage_rate:.3f}")
        return coverage_rate
    
    def evaluate_all_coverage(self,
                             X_test: np.ndarray,
                             y_test: np.ndarray,
                             model) -> Dict[float, float]:
        """Evaluate coverage for all calibrated confidence levels."""
        coverage_rates = {}
        
        for alpha in self.confidence_levels:
            coverage_rate = self.evaluate_coverage(X_test, y_test, model, alpha)
            coverage_rates[alpha] = coverage_rate
        
        return coverage_rates
    
    def get_interval_statistics(self,
                               intervals: List[ConformalInterval]) -> Dict[str, float]:
        """Get statistics for a set of intervals."""
        if not intervals:
            return {}
        
        widths = [interval.width for interval in intervals]
        centers = [interval.center for interval in intervals]
        
        return {
            "mean_width": np.mean(widths),
            "std_width": np.std(widths),
            "min_width": np.min(widths),
            "max_width": np.max(widths),
            "mean_center": np.mean(centers),
            "std_center": np.std(centers),
            "coverage": intervals[0].coverage if intervals[0].coverage is not None else None
        }
    
    def plot_intervals(self,
                      X: np.ndarray,
                      y: np.ndarray,
                      intervals: List[ConformalInterval],
                      title: str = "Conformal Prediction Intervals") -> None:
        """Plot conformal intervals (requires matplotlib)."""
        try:
            import matplotlib.pyplot as plt
            
            # Sort by prediction value for plotting
            sorted_indices = np.argsort([interval.center for interval in intervals])
            
            x_plot = np.arange(len(intervals))
            y_centers = [intervals[i].center for i in sorted_indices]
            y_lowers = [intervals[i].lower for i in sorted_indices]
            y_uppers = [intervals[i].upper for i in sorted_indices]
            y_true = [y[i] for i in sorted_indices]
            
            plt.figure(figsize=(12, 6))
            plt.fill_between(x_plot, y_lowers, y_uppers, alpha=0.3, label='Prediction Interval')
            plt.plot(x_plot, y_centers, 'b-', label='Prediction')
            plt.plot(x_plot, y_true, 'ro', label='True Values')
            plt.xlabel('Sample Index')
            plt.ylabel('Revenue')
            plt.title(title)
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.show()
        
        except ImportError:
            logger.warning("Matplotlib not available for plotting")
    
    def get_calibration_summary(self) -> Dict[str, Any]:
        """Get summary of calibration results."""
        if not self.is_calibrated:
            return {"calibrated": False}
        
        summary = {
            "calibrated": True,
            "confidence_levels": self.confidence_levels,
            "quantiles": self.quantiles,
            "calibration_scores": {}
        }
        
        for alpha, scores in self.calibration_scores.items():
            summary["calibration_scores"][alpha] = {
                "mean": np.mean(scores),
                "std": np.std(scores),
                "min": np.min(scores),
                "max": np.max(scores),
                "count": len(scores)
            }
        
        return summary
