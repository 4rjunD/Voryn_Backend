"""
Feature Engineering Module for TRUE Revenue Pipeline

Implements rolling statistics, lag features, interactions, and other
feature engineering operations for the revenue estimation pipeline.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class FeatureEngineer:
    """Engineers features for the revenue estimation pipeline."""
    
    def __init__(self):
        self.feature_registry = {}
        self.rolling_windows = [1, 3, 6, 12]  # months
        self.lag_periods = list(range(1, 13))  # 1-12 months
        self.interaction_features = []
    
    def engineer_features(self,
                         data: pd.DataFrame,
                         company_id: str,
                         target_column: str = "revenue") -> pd.DataFrame:
        """
        Engineer features for a company's data.
        
        Args:
            data: Company data with time series
            company_id: Company identifier
            target_column: Name of target column
            
        Returns:
            DataFrame with engineered features
        """
        if data.empty:
            return data
        
        # Ensure data is sorted by date
        if 'date' in data.columns:
            data = data.sort_values('date').reset_index(drop=True)
        
        # Create a copy to avoid modifying original
        df = data.copy()
        
        # Add basic features
        df = self._add_basic_features(df)
        
        # Add rolling statistics
        df = self._add_rolling_features(df)
        
        # Add lag features
        df = self._add_lag_features(df, target_column)
        
        # Add interaction features
        df = self._add_interaction_features(df)
        
        # Add volatility features
        df = self._add_volatility_features(df)
        
        # Add seasonal features
        df = self._add_seasonal_features(df)
        
        # Add confidence-weighted features
        df = self._add_confidence_features(df)
        
        # Register features
        self._register_features(df, company_id)
        
        return df
    
    def _add_basic_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add basic derived features."""
        # Volume-based features
        if 'allocated_volume_bbl' in df.columns:
            df['volume_log'] = np.log1p(df['allocated_volume_bbl'])
            df['volume_sqrt'] = np.sqrt(df['allocated_volume_bbl'])
        
        # Price-based features
        if 'realized_price_usd_bbl' in df.columns:
            df['price_log'] = np.log(df['realized_price_usd_bbl'])
            df['price_sqrt'] = np.sqrt(df['realized_price_usd_bbl'])
        
        # Trade value features
        if 'allocated_trade_value_usd' in df.columns:
            df['trade_value_log'] = np.log1p(df['allocated_trade_value_usd'])
            df['trade_value_sqrt'] = np.sqrt(df['allocated_trade_value_usd'])
        
        # Ratio features
        if 'allocated_volume_bbl' in df.columns and 'realized_price_usd_bbl' in df.columns:
            df['volume_price_ratio'] = df['allocated_volume_bbl'] / df['realized_price_usd_bbl']
        
        if 'allocated_trade_value_usd' in df.columns and 'allocated_volume_bbl' in df.columns:
            df['trade_volume_ratio'] = df['allocated_trade_value_usd'] / df['allocated_volume_bbl']
        
        return df
    
    def _add_rolling_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add rolling window features."""
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        
        for window in self.rolling_windows:
            for col in numeric_columns:
                if col in ['date', 'year', 'month']:
                    continue
                
                # Rolling mean
                df[f'{col}_rolling_mean_{window}m'] = df[col].rolling(
                    window=window, min_periods=1
                ).mean()
                
                # Rolling std
                df[f'{col}_rolling_std_{window}m'] = df[col].rolling(
                    window=window, min_periods=1
                ).std()
                
                # Rolling min/max
                df[f'{col}_rolling_min_{window}m'] = df[col].rolling(
                    window=window, min_periods=1
                ).min()
                
                df[f'{col}_rolling_max_{window}m'] = df[col].rolling(
                    window=window, min_periods=1
                ).max()
                
                # Rolling quantiles
                df[f'{col}_rolling_q25_{window}m'] = df[col].rolling(
                    window=window, min_periods=1
                ).quantile(0.25)
                
                df[f'{col}_rolling_q75_{window}m'] = df[col].rolling(
                    window=window, min_periods=1
                ).quantile(0.75)
        
        return df
    
    def _add_lag_features(self, df: pd.DataFrame, target_column: str) -> pd.DataFrame:
        """Add lag features for target and key predictors."""
        lag_columns = [target_column, 'allocated_volume_bbl', 'realized_price_usd_bbl']
        lag_columns = [col for col in lag_columns if col in df.columns]
        
        for col in lag_columns:
            for lag in self.lag_periods:
                df[f'{col}_lag_{lag}'] = df[col].shift(lag)
        
        return df
    
    def _add_interaction_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add interaction features between key variables."""
        # Volume × Price interactions
        if 'allocated_volume_bbl' in df.columns and 'realized_price_usd_bbl' in df.columns:
            df['volume_price_interaction'] = (
                df['allocated_volume_bbl'] * df['realized_price_usd_bbl']
            )
            
            # Rolling interactions
            for window in [3, 6, 12]:
                df[f'volume_price_rolling_{window}m'] = (
                    df['allocated_volume_bbl'].rolling(window=window, min_periods=1).mean() *
                    df['realized_price_usd_bbl'].rolling(window=window, min_periods=1).mean()
                )
        
        # Trade × Price interactions
        if 'allocated_trade_value_usd' in df.columns and 'realized_price_usd_bbl' in df.columns:
            df['trade_price_interaction'] = (
                df['allocated_trade_value_usd'] * df['realized_price_usd_bbl']
            )
        
        # Activity × Volume interactions
        if 'port_calls' in df.columns and 'allocated_volume_bbl' in df.columns:
            df['activity_volume_interaction'] = (
                df['port_calls'] * df['allocated_volume_bbl']
            )
        
        return df
    
    def _add_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volatility and stability features."""
        price_columns = [col for col in df.columns if 'price' in col.lower()]
        
        for col in price_columns:
            if col in df.columns:
                # Price volatility (rolling std)
                for window in [3, 6, 12]:
                    df[f'{col}_volatility_{window}m'] = df[col].rolling(
                        window=window, min_periods=1
                    ).std()
                
                # Price stability (inverse of coefficient of variation)
                rolling_mean = df[col].rolling(window=12, min_periods=1).mean()
                rolling_std = df[col].rolling(window=12, min_periods=1).std()
                df[f'{col}_stability_12m'] = rolling_mean / (rolling_std + 1e-8)
                
                # Price momentum (rate of change)
                for window in [1, 3, 6]:
                    df[f'{col}_momentum_{window}m'] = df[col].pct_change(window)
        
        return df
    
    def _add_seasonal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add seasonal and cyclical features."""
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df['month'] = df['date'].dt.month
            df['quarter'] = df['date'].dt.quarter
            df['year'] = df['date'].dt.year
            
            # Cyclical encoding for month
            df['month_sin'] = np.sin(2 * np.pi * df['month'] / 12)
            df['month_cos'] = np.cos(2 * np.pi * df['month'] / 12)
            
            # Cyclical encoding for quarter
            df['quarter_sin'] = np.sin(2 * np.pi * df['quarter'] / 4)
            df['quarter_cos'] = np.cos(2 * np.pi * df['quarter'] / 4)
        
        return df
    
    def _add_confidence_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add confidence-weighted features."""
        confidence_columns = [col for col in df.columns if 'confidence' in col.lower()]
        
        for col in confidence_columns:
            if col in df.columns:
                # Confidence-weighted rolling means
                for window in [3, 6, 12]:
                    df[f'{col}_weighted_mean_{window}m'] = df[col].rolling(
                        window=window, min_periods=1
                    ).mean()
                
                # Overall confidence score
                if len(confidence_columns) > 1:
                    df['overall_confidence'] = df[confidence_columns].mean(axis=1)
        
        return df
    
    def _register_features(self, df: pd.DataFrame, company_id: str):
        """Register engineered features for tracking."""
        feature_columns = [col for col in df.columns if col not in ['date', 'company_id']]
        
        self.feature_registry[company_id] = {
            'total_features': len(feature_columns),
            'feature_names': feature_columns,
            'last_updated': datetime.now().isoformat(),
            'data_shape': df.shape
        }
    
    def get_feature_importance(self, 
                              model,
                              feature_names: List[str],
                              top_n: int = 20) -> Dict[str, float]:
        """Get feature importance from trained model."""
        try:
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
            elif hasattr(model, 'coef_'):
                importances = np.abs(model.coef_)
            else:
                logger.warning("Model does not have feature importance attributes")
                return {}
            
            # Create importance dictionary
            importance_dict = dict(zip(feature_names, importances))
            
            # Sort by importance
            sorted_importance = dict(sorted(
                importance_dict.items(), 
                key=lambda x: x[1], 
                reverse=True
            ))
            
            return dict(list(sorted_importance.items())[:top_n])
        
        except Exception as e:
            logger.error(f"Failed to get feature importance: {e}")
            return {}
    
    def create_feature_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Create summary of engineered features."""
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        
        summary = {
            'total_features': len(numeric_columns),
            'feature_categories': {
                'basic': len([col for col in numeric_columns if not any(
                    x in col for x in ['rolling', 'lag', 'interaction', 'volatility', 'seasonal']
                )]),
                'rolling': len([col for col in numeric_columns if 'rolling' in col]),
                'lag': len([col for col in numeric_columns if 'lag' in col]),
                'interaction': len([col for col in numeric_columns if 'interaction' in col]),
                'volatility': len([col for col in numeric_columns if 'volatility' in col]),
                'seasonal': len([col for col in numeric_columns if any(
                    x in col for x in ['month', 'quarter', 'sin', 'cos']
                )])
            },
            'missing_values': df[numeric_columns].isnull().sum().to_dict(),
            'feature_ranges': {
                col: {
                    'min': float(df[col].min()),
                    'max': float(df[col].max()),
                    'mean': float(df[col].mean()),
                    'std': float(df[col].std())
                } for col in numeric_columns
            }
        }
        
        return summary
    
    def validate_features(self, df: pd.DataFrame) -> List[str]:
        """Validate engineered features for issues."""
        issues = []
        
        # Check for infinite values
        numeric_columns = df.select_dtypes(include=[np.number]).columns
        for col in numeric_columns:
            if np.isinf(df[col]).any():
                issues.append(f"Column {col} contains infinite values")
        
        # Check for extreme values
        for col in numeric_columns:
            if df[col].max() > 1e10:
                issues.append(f"Column {col} contains extremely large values")
        
        # Check for constant columns
        for col in numeric_columns:
            if df[col].nunique() <= 1:
                issues.append(f"Column {col} is constant")
        
        return issues


