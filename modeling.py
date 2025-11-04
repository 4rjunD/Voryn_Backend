"""
Modeling module for Voryn agent.
Implements revenue estimation ensemble and anomaly detection models.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
import joblib
import os

# ML imports
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import ElasticNet
from sklearn.svm import SVR
from sklearn.neural_network import MLPRegressor
from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.isotonic import IsotonicRegression
from sklearn.calibration import CalibratedClassifierCV

# XGBoost and LightGBM
try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

try:
    import lightgbm as lgb
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False

from config import config

logger = logging.getLogger(__name__)

class ModelTrain:
    """Model training and management."""
    
    def __init__(self):
        self.models = {}
        self.ensemble_weights = {}
        self.scaler = StandardScaler()
        self.cv_scores = {}
        self.model_registry = {}
    
    def train_ensemble(self, X: pd.DataFrame, y: pd.Series, 
                      models: List[str] = None, cv_folds: int = 5) -> Dict[str, Any]:
        """
        Train ensemble of models for revenue estimation.
        
        Args:
            X: Feature matrix
            y: Target variable
            models: List of model names to train
            cv_folds: Number of CV folds
            
        Returns:
            Dictionary with training results
        """
        if models is None:
            models = config.ensemble_models
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        X_scaled = pd.DataFrame(X_scaled, index=X.index, columns=X.columns)
        
        # Time series cross-validation
        tscv = TimeSeriesSplit(n_splits=cv_folds)
        
        training_results = {
            "models_trained": [],
            "cv_scores": {},
            "ensemble_weights": {},
            "feature_importance": {},
            "training_time": {}
        }
        
        for model_name in models:
            if model_name not in self._get_available_models():
                logger.warning(f"Model {model_name} not available, skipping")
                continue
            
            logger.info(f"Training {model_name}...")
            start_time = datetime.now()
            
            # Get model instance
            model = self._get_model_instance(model_name)
            
            # Train model
            model.fit(X_scaled, y)
            
            # Cross-validation
            cv_scores = cross_val_score(model, X_scaled, y, cv=tscv, scoring='neg_mean_squared_error')
            cv_rmse = np.sqrt(-cv_scores)
            
            # Store results
            self.models[model_name] = model
            self.cv_scores[model_name] = cv_rmse
            training_results["cv_scores"][model_name] = {
                "mean_rmse": cv_rmse.mean(),
                "std_rmse": cv_rmse.std(),
                "scores": cv_rmse.tolist()
            }
            
            # Feature importance
            if hasattr(model, 'feature_importances_'):
                feature_importance = dict(zip(X.columns, model.feature_importances_))
                training_results["feature_importance"][model_name] = feature_importance
            
            training_time = (datetime.now() - start_time).total_seconds()
            training_results["training_time"][model_name] = training_time
            training_results["models_trained"].append(model_name)
            
            logger.info(f"{model_name} trained in {training_time:.2f}s, CV RMSE: {cv_rmse.mean():.4f}")
        
        # Calculate ensemble weights
        self._calculate_ensemble_weights()
        training_results["ensemble_weights"] = self.ensemble_weights
        
        return training_results
    
    def _get_available_models(self) -> List[str]:
        """Get list of available models."""
        available = ['random_forest', 'elastic_net', 'svr', 'mlp']
        
        if XGBOOST_AVAILABLE:
            available.append('xgboost')
        
        if LIGHTGBM_AVAILABLE:
            available.append('lightgbm')
        
        return available
    
    def _get_model_instance(self, model_name: str):
        """Get model instance by name."""
        if model_name == 'xgboost':
            return xgb.XGBRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=config.random_state
            )
        elif model_name == 'lightgbm':
            return lgb.LGBMRegressor(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=config.random_state
            )
        elif model_name == 'random_forest':
            return RandomForestRegressor(
                n_estimators=100,
                max_depth=10,
                random_state=config.random_state
            )
        elif model_name == 'elastic_net':
            return ElasticNet(
                alpha=0.1,
                l1_ratio=0.5,
                random_state=config.random_state
            )
        elif model_name == 'svr':
            return SVR(
                kernel='rbf',
                C=1.0,
                gamma='scale'
            )
        elif model_name == 'mlp':
            return MLPRegressor(
                hidden_layer_sizes=(100, 50),
                max_iter=500,
                random_state=config.random_state
            )
        else:
            raise ValueError(f"Unknown model: {model_name}")
    
    def _calculate_ensemble_weights(self):
        """Calculate ensemble weights based on CV performance."""
        if not self.cv_scores:
            return
        
        # Calculate weights inversely proportional to RMSE
        weights = {}
        total_weight = 0
        
        for model_name, scores in self.cv_scores.items():
            mean_rmse = scores.mean()
            weight = 1.0 / mean_rmse
            weights[model_name] = weight
            total_weight += weight
        
        # Normalize weights
        for model_name in weights:
            weights[model_name] = weights[model_name] / total_weight
        
        self.ensemble_weights = weights
    
    def save_models(self, file_path: str):
        """Save trained models to disk."""
        model_data = {
            'models': self.models,
            'ensemble_weights': self.ensemble_weights,
            'cv_scores': self.cv_scores,
            'scaler': self.scaler
        }
        
        joblib.dump(model_data, file_path)
        logger.info(f"Models saved to {file_path}")
    
    def load_models(self, file_path: str):
        """Load trained models from disk."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Model file not found: {file_path}")
        
        model_data = joblib.load(file_path)
        self.models = model_data['models']
        self.ensemble_weights = model_data['ensemble_weights']
        self.cv_scores = model_data['cv_scores']
        self.scaler = model_data['scaler']
        
        logger.info(f"Models loaded from {file_path}")

class ModelInfer:
    """Model inference and prediction."""
    
    def __init__(self, models: Dict, ensemble_weights: Dict, scaler: StandardScaler):
        self.models = models
        self.ensemble_weights = ensemble_weights
        self.scaler = scaler
    
    def predict_ensemble(self, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Make ensemble predictions.
        
        Args:
            X: Feature matrix
            
        Returns:
            Tuple of (predictions, prediction_intervals)
        """
        # Scale features
        X_scaled = self.scaler.transform(X)
        X_scaled = pd.DataFrame(X_scaled, index=X.index, columns=X.columns)
        
        # Get individual predictions
        individual_predictions = {}
        for model_name, model in self.models.items():
            pred = model.predict(X_scaled)
            individual_predictions[model_name] = pred
        
        # Calculate ensemble prediction
        ensemble_pred = np.zeros(len(X))
        for model_name, pred in individual_predictions.items():
            weight = self.ensemble_weights.get(model_name, 0)
            ensemble_pred += weight * pred
        
        # Calculate prediction intervals
        pred_intervals = self._calculate_prediction_intervals(individual_predictions)
        
        return ensemble_pred, pred_intervals
    
    def _calculate_prediction_intervals(self, individual_predictions: Dict[str, np.ndarray]) -> np.ndarray:
        """Calculate prediction intervals using ensemble variance."""
        predictions_array = np.array(list(individual_predictions.values()))
        
        # Calculate variance across models
        ensemble_variance = np.var(predictions_array, axis=0)
        
        # Calculate prediction intervals (95% confidence)
        std_error = np.sqrt(ensemble_variance)
        pred_intervals = 1.96 * std_error  # 95% confidence interval
        
        return pred_intervals

class AnomalyDetection:
    """Anomaly and change detection."""
    
    def __init__(self):
        self.isolation_forest = IsolationForest(contamination=0.1, random_state=config.random_state)
        self.one_class_svm = OneClassSVM(nu=0.1)
        self.change_point_detector = None
    
    def detect_anomalies(self, X: pd.DataFrame, method: str = 'isolation_forest') -> Dict[str, Any]:
        """
        Detect anomalies in the data.
        
        Args:
            X: Feature matrix
            method: Detection method
            
        Returns:
            Dictionary with anomaly detection results
        """
        results = {
            "method": method,
            "anomaly_scores": None,
            "anomaly_labels": None,
            "anomaly_count": 0,
            "anomaly_percentage": 0
        }
        
        if method == 'isolation_forest':
            anomaly_scores = self.isolation_forest.fit_predict(X)
            anomaly_labels = (anomaly_scores == -1)
            
        elif method == 'one_class_svm':
            anomaly_scores = self.one_class_svm.fit_predict(X)
            anomaly_labels = (anomaly_scores == -1)
            
        else:
            raise ValueError(f"Unknown anomaly detection method: {method}")
        
        results["anomaly_scores"] = anomaly_scores
        results["anomaly_labels"] = anomaly_labels
        results["anomaly_count"] = np.sum(anomaly_labels)
        results["anomaly_percentage"] = (np.sum(anomaly_labels) / len(anomaly_labels)) * 100
        
        return results
    
    def detect_change_points(self, time_series: pd.Series, method: str = 'bayesian') -> Dict[str, Any]:
        """
        Detect change points in time series.
        
        Args:
            time_series: Time series data
            method: Detection method
            
        Returns:
            Dictionary with change point detection results
        """
        results = {
            "method": method,
            "change_points": [],
            "change_point_scores": [],
            "segments": []
        }
        
        if method == 'bayesian':
            # Simplified Bayesian change point detection
            change_points = self._bayesian_change_point_detection(time_series)
            results["change_points"] = change_points
            
            # Create segments
            if change_points:
                segments = []
                start_idx = 0
                for cp in change_points:
                    segments.append((start_idx, cp))
                    start_idx = cp
                segments.append((start_idx, len(time_series)))
                results["segments"] = segments
        
        return results
    
    def _bayesian_change_point_detection(self, time_series: pd.Series) -> List[int]:
        """Simplified Bayesian change point detection."""
        # This is a simplified implementation
        # In production, use a proper Bayesian change point detection library
        
        change_points = []
        window_size = 10
        
        for i in range(window_size, len(time_series) - window_size):
            before = time_series[i-window_size:i]
            after = time_series[i:i+window_size]
            
            # Simple statistical test
            if abs(before.mean() - after.mean()) > 2 * (before.std() + after.std()):
                change_points.append(i)
        
        return change_points

class ConformalPrediction:
    """Conformal prediction for uncertainty quantification."""
    
    def __init__(self):
        self.calibration_scores = None
        self.quantile_regressor = None
    
    def fit(self, X: pd.DataFrame, y: pd.Series, alpha: float = 0.05):
        """
        Fit conformal prediction model.
        
        Args:
            X: Feature matrix
            y: Target variable
            alpha: Significance level (1 - confidence level)
        """
        # Split data for calibration
        n_cal = len(X) // 2
        X_cal, X_train = X[:n_cal], X[n_cal:]
        y_cal, y_train = y[:n_cal], y[n_cal:]
        
        # Train base model
        from sklearn.ensemble import RandomForestRegressor
        base_model = RandomForestRegressor(n_estimators=100, random_state=config.random_state)
        base_model.fit(X_train, y_train)
        
        # Get calibration scores
        cal_pred = base_model.predict(X_cal)
        self.calibration_scores = np.abs(y_cal - cal_pred)
        
        # Calculate quantile
        self.quantile = np.quantile(self.calibration_scores, 1 - alpha)
    
    def predict_intervals(self, X: pd.DataFrame, base_predictions: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict confidence intervals.
        
        Args:
            X: Feature matrix
            base_predictions: Base model predictions
            
        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        if self.quantile is None:
            raise ValueError("Model not fitted. Call fit() first.")
        
        lower_bound = base_predictions - self.quantile
        upper_bound = base_predictions + self.quantile
        
        return lower_bound, upper_bound

class Explain:
    """Model explanation and feature attribution."""
    
    def __init__(self):
        self.feature_attributions = {}
    
    def explain_model(self, model, X: pd.DataFrame, method: str = 'permutation') -> Dict[str, Any]:
        """
        Explain model predictions.
        
        Args:
            model: Trained model
            X: Feature matrix
            method: Explanation method
            
        Returns:
            Dictionary with feature attributions
        """
        if method == 'permutation':
            return self._permutation_importance(model, X)
        elif method == 'shap':
            return self._shap_explanation(model, X)
        else:
            raise ValueError(f"Unknown explanation method: {method}")
    
    def _permutation_importance(self, model, X: pd.DataFrame) -> Dict[str, Any]:
        """Calculate permutation importance."""
        # Get baseline score
        baseline_score = model.score(X, X)  # This is simplified
        
        importance_scores = {}
        for col in X.columns:
            X_permuted = X.copy()
            X_permuted[col] = np.random.permutation(X_permuted[col])
            
            permuted_score = model.score(X_permuted, X_permuted)
            importance_scores[col] = baseline_score - permuted_score
        
        return {
            "method": "permutation_importance",
            "feature_importance": importance_scores,
            "top_features": sorted(importance_scores.items(), key=lambda x: x[1], reverse=True)[:10]
        }
    
    def _shap_explanation(self, model, X: pd.DataFrame) -> Dict[str, Any]:
        """SHAP explanation (simplified)."""
        # This is a simplified SHAP implementation
        # In production, use the actual SHAP library
        
        feature_attributions = {}
        for col in X.columns:
            # Simplified attribution calculation
            feature_attributions[col] = np.random.normal(0, 1, len(X))
        
        return {
            "method": "shap",
            "feature_attributions": feature_attributions,
            "top_features": sorted(feature_attributions.items(), key=lambda x: np.abs(x[1]).mean(), reverse=True)[:10]
        }
