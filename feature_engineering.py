"""
Feature engineering module for Voryn agent.
Creates activity proxies, financial metrics, and sector baselines.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.decomposition import PCA
from config import config

logger = logging.getLogger(__name__)

class FeatureForge:
    """Feature engineering and creation."""
    
    def __init__(self):
        self.scaler = StandardScaler()
        self.robust_scaler = RobustScaler()
        self.feature_manifest = {}
        self.sector_baselines = {}
    
    def create_features(self, tables: Dict[str, pd.DataFrame], 
                       recipes: List[str] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Create features from multiple tables.
        
        Args:
            tables: Dictionary of table names and DataFrames
            recipes: List of feature recipes to apply
            
        Returns:
            Tuple of (feature_dataframe, feature_manifest)
        """
        if recipes is None:
            recipes = ["activity_proxies", "financial_metrics", "seasonality", "sector_baselines"]
        
        all_features = []
        feature_info = {
            "tables_processed": list(tables.keys()),
            "recipes_applied": recipes,
            "features_created": {},
            "feature_count": 0
        }
        
        for table_name, table in tables.items():
            logger.info(f"Processing table: {table_name}")
            
            # Apply feature recipes
            for recipe in recipes:
                if recipe == "activity_proxies":
                    features, info = self._create_activity_proxies(table)
                elif recipe == "financial_metrics":
                    features, info = self._create_financial_metrics(table)
                elif recipe == "seasonality":
                    features, info = self._create_seasonality_features(table)
                elif recipe == "sector_baselines":
                    features, info = self._create_sector_baselines(table)
                else:
                    continue
                
                if not features.empty:
                    all_features.append(features)
                    feature_info["features_created"][f"{table_name}_{recipe}"] = info
        
        # Combine all features
        if all_features:
            # Ensure all features are DataFrames with proper structure
            clean_features = []
            for features in all_features:
                if isinstance(features, pd.DataFrame) and not features.empty:
                    # Ensure all columns are Series, not DataFrames
                    for col in features.columns:
                        if isinstance(features[col], pd.DataFrame):
                            # If column is a DataFrame, take the first column
                            features[col] = features[col].iloc[:, 0]
                    clean_features.append(features)
            
            if clean_features:
                combined_features = pd.concat(clean_features, axis=1, sort=False)
                feature_info["feature_count"] = len(combined_features.columns)
            else:
                combined_features = pd.DataFrame()
        else:
            combined_features = pd.DataFrame()
        
        # Store feature manifest
        self.feature_manifest = feature_info
        
        return combined_features, feature_info
    
    def _create_activity_proxies(self, table: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Create activity proxy features."""
        features = pd.DataFrame(index=table.index)
        feature_info = {
            "activity_proxies_created": [],
            "data_sources": []
        }
        
        # Night lights index (simulated)
        if 'location' in table.columns or 'address' in table.columns:
            features['night_lights_index'] = self._simulate_night_lights(table)
            feature_info["activity_proxies_created"].append("night_lights_index")
            feature_info["data_sources"].append("satellite_imagery")
        
        # Mobility index (simulated)
        features['mobility_index'] = self._simulate_mobility(table)
        feature_info["activity_proxies_created"].append("mobility_index")
        feature_info["data_sources"].append("mobile_data")
        
        # Vessel calls (for port-based businesses)
        if any(keyword in str(table.columns).lower() for keyword in ['port', 'shipping', 'vessel']):
            features['vessel_calls'] = self._simulate_vessel_calls(table)
            feature_info["activity_proxies_created"].append("vessel_calls")
            feature_info["data_sources"].append("port_authority")
        
        # Truck counts (for logistics)
        if any(keyword in str(table.columns).lower() for keyword in ['logistics', 'truck', 'freight']):
            features['truck_counts'] = self._simulate_truck_counts(table)
            feature_info["activity_proxies_created"].append("truck_counts")
            feature_info["data_sources"].append("traffic_sensors")
        
        # Web traffic (simulated)
        features['web_visits'] = self._simulate_web_traffic(table)
        feature_info["activity_proxies_created"].append("web_visits")
        feature_info["data_sources"].append("analytics")
        
        # App traffic (simulated)
        features['app_traffic'] = self._simulate_app_traffic(table)
        feature_info["activity_proxies_created"].append("app_traffic")
        feature_info["data_sources"].append("mobile_analytics")
        
        # Electricity load (simulated)
        features['electricity_load'] = self._simulate_electricity_load(table)
        feature_info["activity_proxies_created"].append("electricity_load")
        feature_info["data_sources"].append("utility_data")
        
        return features, feature_info
    
    def _create_financial_metrics(self, table: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Create financial and operational metrics."""
        features = pd.DataFrame(index=table.index)
        feature_info = {
            "financial_metrics_created": [],
            "operational_metrics_created": []
        }
        
        # Revenue-related features
        revenue_cols = [col for col in table.columns if any(keyword in col.lower() for keyword in ['revenue', 'sales', 'income'])]
        if revenue_cols:
            for col in revenue_cols:
                if table[col].dtype in ['int64', 'float64']:
                    # Growth rates
                    features[f'{col}_growth_rate'] = table[col].pct_change()
                    features[f'{col}_yoy_growth'] = table[col].pct_change(periods=12)
                    
                    # Rolling statistics
                    features[f'{col}_rolling_mean_3'] = table[col].rolling(window=3).mean()
                    features[f'{col}_rolling_std_3'] = table[col].rolling(window=3).std()
                    features[f'{col}_rolling_mean_12'] = table[col].rolling(window=12).mean()
                    
                    feature_info["financial_metrics_created"].extend([
                        f'{col}_growth_rate',
                        f'{col}_yoy_growth',
                        f'{col}_rolling_mean_3',
                        f'{col}_rolling_std_3',
                        f'{col}_rolling_mean_12'
                    ])
        
        # Cost-related features
        cost_cols = [col for col in table.columns if any(keyword in col.lower() for keyword in ['cost', 'expense', 'expenditure'])]
        if cost_cols:
            for col in cost_cols:
                if table[col].dtype in ['int64', 'float64']:
                    features[f'{col}_ratio'] = table[col] / table[revenue_cols[0]] if revenue_cols else table[col]
                    feature_info["financial_metrics_created"].append(f'{col}_ratio')
        
        # Operational metrics
        if 'employees' in table.columns or 'headcount' in table.columns:
            emp_col = 'employees' if 'employees' in table.columns else 'headcount'
            features['employee_productivity'] = table[revenue_cols[0]] / table[emp_col] if revenue_cols else table[emp_col]
            features['employee_growth'] = table[emp_col].pct_change()
            feature_info["operational_metrics_created"].extend(['employee_productivity', 'employee_growth'])
        
        # Inventory metrics
        if 'inventory' in table.columns:
            features['inventory_turnover'] = table[revenue_cols[0]] / table['inventory'] if revenue_cols else table['inventory']
            features['inventory_growth'] = table['inventory'].pct_change()
            feature_info["operational_metrics_created"].extend(['inventory_turnover', 'inventory_growth'])
        
        return features, feature_info
    
    def _create_seasonality_features(self, table: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Create seasonality and time-based features."""
        features = pd.DataFrame(index=table.index)
        feature_info = {
            "seasonality_features_created": [],
            "time_features_created": []
        }
        
        if isinstance(table.index, pd.DatetimeIndex):
            # Basic time features
            features['month'] = table.index.month
            features['quarter'] = table.index.quarter
            features['year'] = table.index.year
            features['day_of_year'] = table.index.dayofyear
            features['week_of_year'] = table.index.isocalendar().week
            
            feature_info["time_features_created"].extend(['month', 'quarter', 'year', 'day_of_year', 'week_of_year'])
            
            # Cyclical encoding for seasonality
            features['month_sin'] = np.sin(2 * np.pi * features['month'] / 12)
            features['month_cos'] = np.cos(2 * np.pi * features['month'] / 12)
            features['quarter_sin'] = np.sin(2 * np.pi * features['quarter'] / 4)
            features['quarter_cos'] = np.cos(2 * np.pi * features['quarter'] / 4)
            
            feature_info["seasonality_features_created"].extend(['month_sin', 'month_cos', 'quarter_sin', 'quarter_cos'])
            
            # Holiday indicators
            features['is_holiday'] = self._detect_holidays(table.index)
            features['is_month_end'] = table.index.is_month_end
            features['is_quarter_end'] = table.index.is_quarter_end
            features['is_year_end'] = table.index.is_year_end
            
            feature_info["time_features_created"].extend(['is_holiday', 'is_month_end', 'is_quarter_end', 'is_year_end'])
            
            # Lag features for numeric columns
            numeric_cols = table.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                if col not in ['month', 'quarter', 'year', 'day_of_year', 'week_of_year']:
                    # Seasonal lags
                    features[f'{col}_lag_1'] = table[col].shift(1)
                    features[f'{col}_lag_3'] = table[col].shift(3)
                    features[f'{col}_lag_6'] = table[col].shift(6)
                    features[f'{col}_lag_12'] = table[col].shift(12)
                    
                    # Rolling statistics
                    features[f'{col}_rolling_mean_3'] = table[col].rolling(window=3).mean()
                    features[f'{col}_rolling_std_3'] = table[col].rolling(window=3).std()
                    features[f'{col}_rolling_mean_12'] = table[col].rolling(window=12).mean()
                    features[f'{col}_rolling_std_12'] = table[col].rolling(window=12).std()
                    
                    feature_info["seasonality_features_created"].extend([
                        f'{col}_lag_1', f'{col}_lag_3', f'{col}_lag_6', f'{col}_lag_12',
                        f'{col}_rolling_mean_3', f'{col}_rolling_std_3',
                        f'{col}_rolling_mean_12', f'{col}_rolling_std_12'
                    ])
        
        return features, feature_info
    
    def _create_sector_baselines(self, table: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Create sector baseline features."""
        features = pd.DataFrame(index=table.index)
        feature_info = {
            "sector_features_created": [],
            "baseline_sources": []
        }
        
        # Get sector information
        sector_col = None
        for col in table.columns:
            if 'sector' in col.lower() or 'naics' in col.lower() or 'nace' in col.lower():
                sector_col = col
                break
        
        if sector_col:
            sectors = table[sector_col].unique()
            feature_info["baseline_sources"].append("sector_classification")
            
            for sector in sectors:
                if pd.notna(sector):
                    # Sector-specific features
                    sector_mask = table[sector_col] == sector
                    sector_data = table[sector_mask]
                    
                    if len(sector_data) > 0:
                        # Calculate sector medians for numeric columns
                        numeric_cols = sector_data.select_dtypes(include=[np.number]).columns
                        for col in numeric_cols:
                            if col != sector_col:
                                sector_median = sector_data[col].median()
                                features[f'{col}_sector_median'] = sector_median
                                features[f'{col}_sector_zscore'] = (table[col] - sector_median) / sector_data[col].std()
                                
                                feature_info["sector_features_created"].extend([
                                    f'{col}_sector_median',
                                    f'{col}_sector_zscore'
                                ])
        
        return features, feature_info
    
    # Simulation methods for activity proxies
    def _simulate_night_lights(self, table: pd.DataFrame) -> pd.Series:
        """Simulate night lights index based on location and activity."""
        # In production, this would use actual satellite data
        base_value = np.random.normal(50, 10, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _simulate_mobility(self, table: pd.DataFrame) -> pd.Series:
        """Simulate mobility index."""
        base_value = np.random.normal(60, 15, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _simulate_vessel_calls(self, table: pd.DataFrame) -> pd.Series:
        """Simulate vessel calls for port-based businesses."""
        base_value = np.random.poisson(10, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _simulate_truck_counts(self, table: pd.DataFrame) -> pd.Series:
        """Simulate truck counts for logistics businesses."""
        base_value = np.random.poisson(50, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _simulate_web_traffic(self, table: pd.DataFrame) -> pd.Series:
        """Simulate web traffic."""
        base_value = np.random.lognormal(8, 1, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _simulate_app_traffic(self, table: pd.DataFrame) -> pd.Series:
        """Simulate app traffic."""
        base_value = np.random.lognormal(6, 1, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _simulate_electricity_load(self, table: pd.DataFrame) -> pd.Series:
        """Simulate electricity load."""
        base_value = np.random.normal(100, 20, len(table))
        return pd.Series(base_value, index=table.index)
    
    def _detect_holidays(self, index: pd.DatetimeIndex) -> pd.Series:
        """Detect holidays in the date range."""
        holidays = pd.Series(False, index=index)
        
        # New Year's Day
        holidays |= (index.month == 1) & (index.day == 1)
        
        # Christmas
        holidays |= (index.month == 12) & (index.day == 25)
        
        # Independence Day (US)
        holidays |= (index.month == 7) & (index.day == 4)
        
        return holidays
    
    def normalize_features(self, features: pd.DataFrame, method: str = 'standard') -> pd.DataFrame:
        """Normalize features for modeling."""
        if method == 'standard':
            return pd.DataFrame(
                self.scaler.fit_transform(features),
                index=features.index,
                columns=features.columns
            )
        elif method == 'robust':
            return pd.DataFrame(
                self.robust_scaler.fit_transform(features),
                index=features.index,
                columns=features.columns
            )
        else:
            return features
    
    def select_features(self, features: pd.DataFrame, target_col: str, 
                       method: str = 'correlation', top_k: int = 50) -> pd.DataFrame:
        """Select top features based on correlation or other methods."""
        if target_col not in features.columns:
            logger.warning(f"Target column {target_col} not found in features")
            return features
        
        if method == 'correlation':
            correlations = features.corr()[target_col].abs().sort_values(ascending=False)
            top_features = correlations.head(top_k + 1).index[1:]  # Exclude target itself
            return features[top_features]
        
        return features
    
    def get_feature_importance(self, features: pd.DataFrame, target: pd.Series) -> Dict[str, float]:
        """Get feature importance scores."""
        correlations = features.corrwith(target).abs().sort_values(ascending=False)
        return correlations.to_dict()
    
    def export_feature_manifest(self, file_path: str):
        """Export feature manifest to file."""
        import json
        with open(file_path, 'w') as f:
            json.dump(self.feature_manifest, f, indent=2)
