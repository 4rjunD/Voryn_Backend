"""
Machine Learning Module for TRUE Revenue Pipeline

Implements ML models, physics priors, conformal intervals, and training/prediction
pipelines for revenue estimation with strict anti-leakage controls.
"""

from .models import MLStack, BaseModel, LightGBMModel, XGBoostModel, ElasticNetModel
from .prior import PhysicsPrior
from .conformal import ConformalIntervals
from .datasets import DatasetBuilder, TemporalSplitter
from .train import TrainingPipeline
from .predict import PredictionPipeline

__all__ = [
    "MLStack",
    "BaseModel", 
    "LightGBMModel",
    "XGBoostModel",
    "ElasticNetModel",
    "PhysicsPrior",
    "ConformalIntervals",
    "DatasetBuilder",
    "TemporalSplitter",
    "TrainingPipeline",
    "PredictionPipeline"
]


