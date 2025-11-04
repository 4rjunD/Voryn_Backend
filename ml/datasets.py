"""
Dataset Building and Management for TRUE Revenue Pipeline

Implements dataset building, temporal splitting, and data validation.
"""

import pandas as pd
import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

@dataclass
class DatasetSplit:
    """Represents a dataset split."""
    train_X: pd.DataFrame
    train_y: pd.Series
    test_X: pd.DataFrame
    test_y: pd.Series
    train_start: datetime
    train_end: datetime
    test_start: datetime
    test_end: datetime

class TemporalSplitter:
    """Temporal cross-validation splitter for time series data."""
    
    def __init__(self, 
                 train_months: int = 24,
                 test_months: int = 6,
                 gap_months: int = 1,
                 min_train_samples: int = 100):
        self.train_months = train_months
        self.test_months = test_months
        self.gap_months = gap_months
        self.min_train_samples = min_train_samples
    
    def split(self, 
              X: pd.DataFrame, 
              y: pd.Series, 
              date_column: str = 'date') -> List[DatasetSplit]:
        """Split data temporally for cross-validation."""
        if date_column not in X.columns:
            raise ValueError(f"Date column '{date_column}' not found in features")
        
        # Sort by date
        data = X.copy()
        data['target'] = y
        data = data.sort_values(date_column)
        
        splits = []
        current_date = data[date_column].min()
        end_date = data[date_column].max()
        
        while current_date < end_date:
            # Calculate split boundaries
            train_start = current_date
            train_end = current_date + timedelta(days=30 * self.train_months)
            gap_start = train_end + timedelta(days=30 * self.gap_months)
            test_start = gap_start
            test_end = test_start + timedelta(days=30 * self.test_months)
            
            # Check if we have enough data
            if test_end > end_date:
                break
            
            # Create splits
            train_mask = (data[date_column] >= train_start) & (data[date_column] < train_end)
            test_mask = (data[date_column] >= test_start) & (data[date_column] < test_end)
            
            train_data = data[train_mask]
            test_data = data[test_mask]
            
            # Check minimum samples
            if len(train_data) < self.min_train_samples or len(test_data) < 10:
                current_date += timedelta(days=30)  # Move forward by 1 month
                continue
            
            # Create split
            split = DatasetSplit(
                train_X=train_data.drop(['target', date_column], axis=1),
                train_y=train_data['target'],
                test_X=test_data.drop(['target', date_column], axis=1),
                test_y=test_data['target'],
                train_start=train_start,
                train_end=train_end,
                test_start=test_start,
                test_end=test_end
            )
            
            splits.append(split)
            logger.info(f"Created split: train={len(split.train_X)} samples, test={len(split.test_X)} samples")
            
            # Move to next split
            current_date += timedelta(days=30)  # Move forward by 1 month
        
        logger.info(f"Created {len(splits)} temporal splits")
        return splits

class DatasetBuilder:
    """Builds datasets for ML training and prediction."""
    
    def __init__(self, 
                 target_column: str = 'revenue_usd',
                 date_column: str = 'date',
                 company_column: str = 'company_id'):
        self.target_column = target_column
        self.date_column = date_column
        self.company_column = company_column
        self.feature_columns = []
        self.label_columns = []
        self.constraint_columns = []
    
    def add_feature_columns(self, columns: List[str]) -> 'DatasetBuilder':
        """Add feature columns."""
        self.feature_columns.extend(columns)
        return self
    
    def add_label_columns(self, columns: List[str]) -> 'DatasetBuilder':
        """Add label columns."""
        self.label_columns.extend(columns)
        return self
    
    def add_constraint_columns(self, columns: List[str]) -> 'DatasetBuilder':
        """Add constraint columns."""
        self.constraint_columns.extend(columns)
        return self
    
    def build_training_dataset(self, 
                              features_df: pd.DataFrame,
                              labels_df: pd.DataFrame,
                              constraints_df: Optional[pd.DataFrame] = None) -> Tuple[pd.DataFrame, pd.Series]:
        """Build training dataset from feature, label, and constraint data."""
        
        # Merge features and labels
        dataset = features_df.merge(
            labels_df, 
            on=[self.company_column, self.date_column], 
            how='inner'
        )
        
        # Add constraints if provided
        if constraints_df is not None:
            dataset = dataset.merge(
                constraints_df,
                on=[self.company_column, self.date_column],
                how='left'
            )
        
        # Select feature columns
        feature_cols = [col for col in self.feature_columns if col in dataset.columns]
        X = dataset[feature_cols]
        
        # Select target column
        if self.target_column not in dataset.columns:
            raise ValueError(f"Target column '{self.target_column}' not found in dataset")
        
        y = dataset[self.target_column]
        
        # Remove rows with missing target
        valid_mask = ~y.isna()
        X = X[valid_mask]
        y = y[valid_mask]
        
        logger.info(f"Built training dataset: {len(X)} samples, {len(feature_cols)} features")
        return X, y
    
    def build_prediction_dataset(self, 
                                features_df: pd.DataFrame,
                                constraints_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Build prediction dataset from feature and constraint data."""
        
        # Start with features
        dataset = features_df.copy()
        
        # Add constraints if provided
        if constraints_df is not None:
            dataset = dataset.merge(
                constraints_df,
                on=[self.company_column, self.date_column],
                how='left'
            )
        
        # Select feature columns
        feature_cols = [col for col in self.feature_columns if col in dataset.columns]
        X = dataset[feature_cols]
        
        logger.info(f"Built prediction dataset: {len(X)} samples, {len(feature_cols)} features")
        return X
    
    def validate_dataset(self, X: pd.DataFrame, y: Optional[pd.Series] = None) -> Dict[str, Any]:
        """Validate dataset for common issues."""
        issues = []
        warnings = []
        
        # Check for missing values
        missing_features = X.isnull().sum()
        if missing_features.any():
            missing_cols = missing_features[missing_features > 0].to_dict()
            issues.append(f"Missing values in features: {missing_cols}")
        
        # Check for infinite values
        inf_features = np.isinf(X.select_dtypes(include=[np.number])).sum()
        if inf_features.any():
            inf_cols = inf_features[inf_features > 0].to_dict()
            issues.append(f"Infinite values in features: {inf_cols}")
        
        # Check for constant features
        constant_features = []
        for col in X.columns:
            if X[col].nunique() <= 1:
                constant_features.append(col)
        
        if constant_features:
            warnings.append(f"Constant features detected: {constant_features}")
        
        # Check for highly correlated features
        numeric_cols = X.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 1:
            corr_matrix = X[numeric_cols].corr().abs()
            high_corr_pairs = []
            for i in range(len(corr_matrix.columns)):
                for j in range(i+1, len(corr_matrix.columns)):
                    if corr_matrix.iloc[i, j] > 0.95:
                        high_corr_pairs.append((corr_matrix.columns[i], corr_matrix.columns[j]))
            
            if high_corr_pairs:
                warnings.append(f"Highly correlated features: {high_corr_pairs[:5]}")  # Show first 5
        
        # Check target if provided
        if y is not None:
            if y.isnull().any():
                issues.append(f"Missing values in target: {y.isnull().sum()}")
            
            if np.isinf(y).any():
                issues.append("Infinite values in target")
            
            if (y <= 0).any():
                warnings.append(f"Non-positive target values: {(y <= 0).sum()}")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'warnings': warnings,
            'n_samples': len(X),
            'n_features': len(X.columns),
            'missing_features': missing_features.to_dict() if missing_features.any() else {},
            'constant_features': constant_features,
            'high_corr_pairs': high_corr_pairs if 'high_corr_pairs' in locals() else []
        }
    
    def get_feature_info(self, X: pd.DataFrame) -> Dict[str, Any]:
        """Get information about features in the dataset."""
        info = {
            'total_features': len(X.columns),
            'numeric_features': len(X.select_dtypes(include=[np.number]).columns),
            'categorical_features': len(X.select_dtypes(include=['object', 'category']).columns),
            'missing_values': X.isnull().sum().to_dict(),
            'data_types': X.dtypes.to_dict(),
            'feature_ranges': {}
        }
        
        # Get ranges for numeric features
        for col in X.select_dtypes(include=[np.number]).columns:
            info['feature_ranges'][col] = {
                'min': float(X[col].min()),
                'max': float(X[col].max()),
                'mean': float(X[col].mean()),
                'std': float(X[col].std())
            }
        
        return info

def create_sample_dataset(n_samples: int = 1000, 
                         n_features: int = 20,
                         start_date: str = '2020-01-01') -> Tuple[pd.DataFrame, pd.Series]:
    """Create a sample dataset for testing."""
    
    # Generate dates
    dates = pd.date_range(start=start_date, periods=n_samples, freq='D')
    
    # Generate features
    np.random.seed(42)
    feature_data = {}
    
    for i in range(n_features):
        feature_data[f'feature_{i}'] = np.random.normal(0, 1, n_samples)
    
    # Add some realistic features
    feature_data['volume_bbl'] = np.random.lognormal(10, 1, n_samples)
    feature_data['price_usd_bbl'] = np.random.normal(80, 10, n_samples)
    feature_data['company_size'] = np.random.choice(['small', 'medium', 'large'], n_samples)
    
    # Create DataFrame
    X = pd.DataFrame(feature_data)
    X['date'] = dates
    X['company_id'] = np.random.choice(['Shell', 'ExxonMobil', 'Chevron', 'NNPC'], n_samples)
    
    # Generate target (revenue) with some realistic relationship
    y = (X['volume_bbl'] * X['price_usd_bbl'] * 
         np.random.uniform(0.6, 0.9, n_samples) + 
         np.random.normal(0, 1000000, n_samples))
    
    return X, y


