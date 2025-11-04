"""
ML Models for TRUE Revenue Pipeline

Implements the ML stack with LightGBM, XGBoost, and ElasticNet models.
"""

import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import logging

try:
    import lightgbm as lgb
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    lgb = None

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    xgb = None

try:
    from sklearn.linear_model import ElasticNet
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.metrics import mean_squared_error, r2_score
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    ElasticNet = None
    RandomForestRegressor = None
    mean_squared_error = None
    r2_score = None

logger = logging.getLogger(__name__)

@dataclass
class ModelMetrics:
    """Metrics for model evaluation."""
    mse: float
    rmse: float
    r2: float
    mae: float
    mape: float

class BaseModel(ABC):
    """Base class for all ML models."""
    
    def __init__(self, name: str, **kwargs):
        self.name = name
        self.model = None
        self.is_trained = False
        self.feature_importance = None
        self.metrics = None
        self.config = kwargs
    
    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'BaseModel':
        """Train the model."""
        pass
    
    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions."""
        pass
    
    @abstractmethod
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance scores."""
        pass
    
    def evaluate(self, X: pd.DataFrame, y: pd.Series) -> ModelMetrics:
        """Evaluate the model."""
        if not self.is_trained:
            raise ValueError("Model must be trained before evaluation")
        
        predictions = self.predict(X)
        
        mse = float(np.mean((y - predictions) ** 2))
        rmse = float(np.sqrt(mse))
        r2 = float(1 - (np.sum((y - predictions) ** 2) / np.sum((y - np.mean(y)) ** 2)))
        mae = float(np.mean(np.abs(y - predictions)))
        mape = float(np.mean(np.abs((y - predictions) / y)) * 100)
        
        self.metrics = ModelMetrics(mse=mse, rmse=rmse, r2=r2, mae=mae, mape=mape)
        return self.metrics

class LightGBMModel(BaseModel):
    """LightGBM model implementation."""
    
    def __init__(self, **kwargs):
        if not LIGHTGBM_AVAILABLE:
            raise ImportError("LightGBM is not available. Install with: pip install lightgbm")
        
        default_params = {
            'objective': 'regression',
            'metric': 'rmse',
            'boosting_type': 'gbdt',
            'num_leaves': 31,
            'learning_rate': 0.05,
            'feature_fraction': 0.9,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'verbose': -1,
            'random_state': 42
        }
        default_params.update(kwargs)
        
        super().__init__("LightGBM", **default_params)
        self.model = lgb.LGBMRegressor(**self.config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'LightGBMModel':
        """Train the LightGBM model."""
        self.model.fit(X, y, **kwargs)
        self.is_trained = True
        self.feature_importance = dict(zip(X.columns, self.model.feature_importances_))
        logger.info(f"LightGBM model trained with {len(X.columns)} features")
        return self
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with LightGBM."""
        if not self.is_trained:
            raise ValueError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get LightGBM feature importance."""
        if not self.is_trained:
            raise ValueError("Model must be trained before getting feature importance")
        return self.feature_importance or {}

class XGBoostModel(BaseModel):
    """XGBoost model implementation."""
    
    def __init__(self, **kwargs):
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost is not available. Install with: pip install xgboost")
        
        default_params = {
            'objective': 'reg:squarederror',
            'eval_metric': 'rmse',
            'max_depth': 6,
            'learning_rate': 0.1,
            'n_estimators': 100,
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'random_state': 42,
            'verbosity': 0
        }
        default_params.update(kwargs)
        
        super().__init__("XGBoost", **default_params)
        self.model = xgb.XGBRegressor(**self.config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'XGBoostModel':
        """Train the XGBoost model."""
        self.model.fit(X, y, **kwargs)
        self.is_trained = True
        self.feature_importance = dict(zip(X.columns, self.model.feature_importances_))
        logger.info(f"XGBoost model trained with {len(X.columns)} features")
        return self
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with XGBoost."""
        if not self.is_trained:
            raise ValueError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get XGBoost feature importance."""
        if not self.is_trained:
            raise ValueError("Model must be trained before getting feature importance")
        return self.feature_importance or {}

class ElasticNetModel(BaseModel):
    """ElasticNet model implementation."""
    
    def __init__(self, **kwargs):
        if not SKLEARN_AVAILABLE:
            raise ImportError("Scikit-learn is not available. Install with: pip install scikit-learn")
        
        default_params = {
            'alpha': 1.0,
            'l1_ratio': 0.5,
            'max_iter': 1000,
            'random_state': 42
        }
        default_params.update(kwargs)
        
        super().__init__("ElasticNet", **default_params)
        self.model = ElasticNet(**self.config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'ElasticNetModel':
        """Train the ElasticNet model."""
        self.model.fit(X, y, **kwargs)
        self.is_trained = True
        self.feature_importance = dict(zip(X.columns, np.abs(self.model.coef_)))
        logger.info(f"ElasticNet model trained with {len(X.columns)} features")
        return self
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with ElasticNet."""
        if not self.is_trained:
            raise ValueError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get ElasticNet feature importance."""
        if not self.is_trained:
            raise ValueError("Model must be trained before getting feature importance")
        return self.feature_importance or {}

class RandomForestModel(BaseModel):
    """Random Forest model implementation."""
    
    def __init__(self, **kwargs):
        if not SKLEARN_AVAILABLE:
            raise ImportError("Scikit-learn is not available. Install with: pip install scikit-learn")
        
        default_params = {
            'n_estimators': 100,
            'max_depth': 10,
            'min_samples_split': 5,
            'min_samples_leaf': 2,
            'random_state': 42
        }
        default_params.update(kwargs)
        
        super().__init__("RandomForest", **default_params)
        self.model = RandomForestRegressor(**self.config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'RandomForestModel':
        """Train the Random Forest model."""
        self.model.fit(X, y, **kwargs)
        self.is_trained = True
        self.feature_importance = dict(zip(X.columns, self.model.feature_importances_))
        logger.info(f"Random Forest model trained with {len(X.columns)} features")
        return self
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions with Random Forest."""
        if not self.is_trained:
            raise ValueError("Model must be trained before prediction")
        return self.model.predict(X)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get Random Forest feature importance."""
        if not self.is_trained:
            raise ValueError("Model must be trained before getting feature importance")
        return self.feature_importance or {}

class MLStack:
    """Stacked ensemble of ML models."""
    
    def __init__(self, models: List[BaseModel], meta_learner: Optional[BaseModel] = None):
        self.models = models
        self.meta_learner = meta_learner or ElasticNetModel(alpha=0.1)
        self.is_trained = False
        self.meta_features = None
    
    def fit(self, X: pd.DataFrame, y: pd.Series, **kwargs) -> 'MLStack':
        """Train all models and the meta-learner."""
        # Train base models
        for model in self.models:
            logger.info(f"Training {model.name}...")
            model.fit(X, y, **kwargs)
        
        # Generate meta-features
        meta_features = np.column_stack([
            model.predict(X) for model in self.models
        ])
        self.meta_features = pd.DataFrame(
            meta_features, 
            columns=[f"{model.name}_pred" for model in self.models]
        )
        
        # Train meta-learner
        logger.info(f"Training meta-learner {self.meta_learner.name}...")
        self.meta_learner.fit(self.meta_features, y, **kwargs)
        
        self.is_trained = True
        logger.info("ML Stack training completed")
        return self
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions using the stacked ensemble."""
        if not self.is_trained:
            raise ValueError("ML Stack must be trained before prediction")
        
        # Generate meta-features
        meta_features = np.column_stack([
            model.predict(X) for model in self.models
        ])
        meta_df = pd.DataFrame(
            meta_features,
            columns=[f"{model.name}_pred" for model in self.models]
        )
        
        # Predict using meta-learner
        return self.meta_learner.predict(meta_df)
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get combined feature importance from all models."""
        if not self.is_trained:
            raise ValueError("ML Stack must be trained before getting feature importance")
        
        # Combine feature importance from all models
        combined_importance = {}
        for model in self.models:
            model_importance = model.get_feature_importance()
            for feature, importance in model_importance.items():
                if feature not in combined_importance:
                    combined_importance[feature] = 0
                combined_importance[feature] += importance
        
        # Normalize
        total_importance = sum(combined_importance.values())
        if total_importance > 0:
            combined_importance = {
                feature: importance / total_importance
                for feature, importance in combined_importance.items()
            }
        
        return combined_importance
    
    def evaluate(self, X: pd.DataFrame, y: pd.Series) -> ModelMetrics:
        """Evaluate the ML Stack."""
        if not self.is_trained:
            raise ValueError("ML Stack must be trained before evaluation")
        
        predictions = self.predict(X)
        
        mse = float(np.mean((y - predictions) ** 2))
        rmse = float(np.sqrt(mse))
        r2 = float(1 - (np.sum((y - predictions) ** 2) / np.sum((y - np.mean(y)) ** 2)))
        mae = float(np.mean(np.abs(y - predictions)))
        mape = float(np.mean(np.abs((y - predictions) / y)) * 100)
        
        return ModelMetrics(mse=mse, rmse=rmse, r2=r2, mae=mae, mape=mae)

def create_default_ml_stack() -> MLStack:
    """Create a default ML stack with available models."""
    models = []
    
    if LIGHTGBM_AVAILABLE:
        models.append(LightGBMModel())
    
    if XGBOOST_AVAILABLE:
        models.append(XGBoostModel())
    
    if SKLEARN_AVAILABLE:
        models.append(ElasticNetModel())
        models.append(RandomForestModel())
    
    if not models:
        raise ImportError("No ML libraries available. Install at least one of: lightgbm, xgboost, scikit-learn")
    
    return MLStack(models)


