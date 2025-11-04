"""
Entity resolution module for Voryn agent.
Handles entity matching, time alignment, and registry operations.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
import logging
from fuzzywuzzy import fuzz, process
from config import config

logger = logging.getLogger(__name__)

class EntityResolve:
    """Handles entity resolution and matching."""
    
    def __init__(self):
        self.fuzzy_threshold = config.fuzzy_threshold
        self.max_candidates = config.max_entity_candidates
        self.entity_mapping = {}  # source_id -> canonical_company_id
        self.registry = None
    
    def resolve_entities(self, table: pd.DataFrame, keys: List[str], 
                        registry: Optional[Dict] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Resolve entities in a table against a registry.
        
        Args:
            table: Input DataFrame
            keys: List of key fields for matching (legal_name, tax_id, address)
            registry: Optional registry dictionary
            
        Returns:
            Tuple of (resolved_dataframe, resolution_info)
        """
        if registry is None:
            registry = self._get_default_registry()
        
        self.registry = registry
        resolution_info = {
            "total_entities": len(table),
            "exact_matches": 0,
            "fuzzy_matches": 0,
            "unmatched": 0,
            "mapping_table": {}
        }
        
        # Add canonical_id column
        table['canonical_id'] = None
        table['match_confidence'] = None
        table['match_method'] = None
        
        for idx, row in table.iterrows():
            match_result = self._match_entity(row, keys)
            
            if match_result['matched']:
                table.at[idx, 'canonical_id'] = match_result['canonical_id']
                table.at[idx, 'match_confidence'] = match_result['confidence']
                table.at[idx, 'match_method'] = match_result['method']
                
                # Update resolution info
                if match_result['method'] == 'exact':
                    resolution_info['exact_matches'] += 1
                else:
                    resolution_info['fuzzy_matches'] += 1
                
                # Store mapping
                source_id = row.get('id', idx)
                resolution_info['mapping_table'][str(source_id)] = {
                    'canonical_id': match_result['canonical_id'],
                    'confidence': match_result['confidence'],
                    'method': match_result['method']
                }
            else:
                resolution_info['unmatched'] += 1
                table.at[idx, 'match_confidence'] = 0.0
                table.at[idx, 'match_method'] = 'unmatched'
        
        return table, resolution_info
    
    def _match_entity(self, row: pd.Series, keys: List[str]) -> Dict[str, Any]:
        """Match a single entity against the registry."""
        # Try exact match first
        exact_match = self._exact_match(row, keys)
        if exact_match:
            return exact_match
        
        # Try fuzzy match
        fuzzy_match = self._fuzzy_match(row, keys)
        if fuzzy_match:
            return fuzzy_match
        
        return {
            'matched': False,
            'canonical_id': None,
            'confidence': 0.0,
            'method': 'unmatched'
        }
    
    def _exact_match(self, row: pd.Series, keys: List[str]) -> Optional[Dict[str, Any]]:
        """Try exact matching on key fields."""
        for registry_id, registry_entity in self.registry.items():
            match_score = 0
            total_fields = 0
            
            for key in keys:
                if key in row and key in registry_entity:
                    total_fields += 1
                    if str(row[key]).strip().lower() == str(registry_entity[key]).strip().lower():
                        match_score += 1
            
            if total_fields > 0 and match_score == total_fields:
                return {
                    'matched': True,
                    'canonical_id': registry_id,
                    'confidence': 1.0,
                    'method': 'exact'
                }
        
        return None
    
    def _fuzzy_match(self, row: pd.Series, keys: List[str]) -> Optional[Dict[str, Any]]:
        """Try fuzzy matching on key fields."""
        best_match = None
        best_score = 0
        
        for registry_id, registry_entity in self.registry.items():
            total_score = 0
            total_weight = 0
            
            for key in keys:
                if key in row and key in registry_entity:
                    # Calculate fuzzy match score
                    score = fuzz.ratio(
                        str(row[key]).strip().lower(),
                        str(registry_entity[key]).strip().lower()
                    )
                    
                    # Weight by field importance
                    weight = self._get_field_weight(key)
                    total_score += score * weight
                    total_weight += weight
            
            if total_weight > 0:
                normalized_score = total_score / total_weight
                if normalized_score > best_score and normalized_score >= self.fuzzy_threshold:
                    best_score = normalized_score
                    best_match = {
                        'matched': True,
                        'canonical_id': registry_id,
                        'confidence': normalized_score,
                        'method': 'fuzzy'
                    }
        
        return best_match
    
    def _get_field_weight(self, field: str) -> float:
        """Get weight for field importance in matching."""
        weights = {
            'tax_id': 1.0,
            'legal_name': 0.8,
            'company_name': 0.8,
            'address': 0.6,
            'phone': 0.4,
            'email': 0.4
        }
        return weights.get(field, 0.5)
    
    def _get_default_registry(self) -> Dict[str, Dict]:
        """Get default registry for testing."""
        return {
            'COMP001': {
                'legal_name': 'Acme Corporation',
                'tax_id': '123456789',
                'address': '123 Main St, New York, NY',
                'sector': 'Technology'
            },
            'COMP002': {
                'legal_name': 'Beta Industries',
                'tax_id': '987654321',
                'address': '456 Oak Ave, Los Angeles, CA',
                'sector': 'Manufacturing'
            }
        }

class TimeAlign:
    """Handles time alignment and resampling."""
    
    def __init__(self):
        self.default_frequency = 'M'  # Monthly
        self.timezone = 'UTC'
    
    def align_time(self, table: pd.DataFrame, freq: str = 'M', 
                  tz: str = 'UTC', calendar: str = 'standard') -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Align time series data to specified frequency.
        
        Args:
            table: Input DataFrame
            freq: Target frequency (M, Q, Y)
            tz: Timezone
            calendar: Calendar type
            
        Returns:
            Tuple of (aligned_dataframe, alignment_info)
        """
        alignment_info = {
            "original_frequency": None,
            "target_frequency": freq,
            "records_before": len(table),
            "records_after": 0,
            "time_range": None,
            "aggregations_applied": {}
        }
        
        # Find date columns
        date_columns = self._find_date_columns(table)
        if not date_columns:
            logger.warning("No date columns found for time alignment")
            return table, alignment_info
        
        # Use the first date column as primary
        primary_date_col = date_columns[0]
        
        # Convert to datetime if needed
        if not pd.api.types.is_datetime64_any_dtype(table[primary_date_col]):
            table[primary_date_col] = pd.to_datetime(table[primary_date_col], errors='coerce')
        
        # Set as index
        table = table.set_index(primary_date_col)
        
        # Detect original frequency
        alignment_info["original_frequency"] = self._detect_frequency(table.index)
        
        # Resample to target frequency
        table_resampled = self._resample_data(table, freq)
        
        # Calculate time range
        alignment_info["time_range"] = {
            "start": str(table_resampled.index.min()),
            "end": str(table_resampled.index.max())
        }
        
        alignment_info["records_after"] = len(table_resampled)
        
        return table_resampled, alignment_info
    
    def _find_date_columns(self, table: pd.DataFrame) -> List[str]:
        """Find columns that contain date information."""
        date_columns = []
        
        for col in table.columns:
            if pd.api.types.is_datetime64_any_dtype(table[col]):
                date_columns.append(col)
            else:
                # Try to detect date patterns in string columns
                sample = table[col].dropna().head(10)
                if len(sample) > 0:
                    try:
                        pd.to_datetime(sample, errors='raise')
                        date_columns.append(col)
                    except:
                        pass
        
        return date_columns
    
    def _detect_frequency(self, index: pd.DatetimeIndex) -> str:
        """Detect the frequency of a datetime index."""
        if len(index) < 2:
            return "unknown"
        
        # Calculate time differences
        diffs = index.to_series().diff().dropna()
        
        # Most common difference
        most_common_diff = diffs.mode()
        if len(most_common_diff) > 0:
            diff = most_common_diff.iloc[0]
            
            if diff.days == 1:
                return "D"  # Daily
            elif diff.days == 7:
                return "W"  # Weekly
            elif 28 <= diff.days <= 31:
                return "M"  # Monthly
            elif 90 <= diff.days <= 95:
                return "Q"  # Quarterly
            elif 365 <= diff.days <= 370:
                return "Y"  # Yearly
        
        return "irregular"
    
    def _resample_data(self, table: pd.DataFrame, freq: str) -> pd.DataFrame:
        """Resample data to target frequency."""
        # Separate numeric and non-numeric columns
        numeric_cols = table.select_dtypes(include=[np.number]).columns
        non_numeric_cols = table.select_dtypes(exclude=[np.number]).columns
        
        resampled_data = {}
        
        # Aggregate numeric columns
        if len(numeric_cols) > 0:
            numeric_data = table[numeric_cols].resample(freq).agg({
                col: 'sum' for col in numeric_cols
            })
            resampled_data.update(numeric_data.to_dict('series'))
        
        # Handle non-numeric columns (take first value)
        if len(non_numeric_cols) > 0:
            for col in non_numeric_cols:
                resampled_data[col] = table[col].resample(freq).first()
        
        # Create new DataFrame
        result_df = pd.DataFrame(resampled_data)
        
        # Fill missing values
        result_df = result_df.fillna(method='ffill')
        
        return result_df
    
    def create_time_features(self, table: pd.DataFrame) -> pd.DataFrame:
        """Create time-based features."""
        if not isinstance(table.index, pd.DatetimeIndex):
            return table
        
        # Add time features
        table['year'] = table.index.year
        table['month'] = table.index.month
        table['quarter'] = table.index.quarter
        table['day_of_year'] = table.index.dayofyear
        table['week_of_year'] = table.index.isocalendar().week
        
        # Add seasonality features
        table['is_holiday'] = self._detect_holidays(table.index)
        table['is_month_end'] = table.index.is_month_end
        table['is_quarter_end'] = table.index.is_quarter_end
        table['is_year_end'] = table.index.is_year_end
        
        # Add lag features
        numeric_cols = table.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col not in ['year', 'month', 'quarter', 'day_of_year', 'week_of_year']:
                table[f'{col}_lag_1'] = table[col].shift(1)
                table[f'{col}_lag_3'] = table[col].shift(3)
                table[f'{col}_lag_12'] = table[col].shift(12)
                
                # Rolling statistics
                table[f'{col}_rolling_mean_3'] = table[col].rolling(window=3).mean()
                table[f'{col}_rolling_std_3'] = table[col].rolling(window=3).std()
        
        return table
    
    def _detect_holidays(self, index: pd.DatetimeIndex) -> pd.Series:
        """Detect holidays in the date range."""
        # Simplified holiday detection - in production, use a proper holiday calendar
        holidays = pd.Series(False, index=index)
        
        # New Year's Day
        holidays |= (index.month == 1) & (index.day == 1)
        
        # Christmas
        holidays |= (index.month == 12) & (index.day == 25)
        
        # Independence Day (US)
        holidays |= (index.month == 7) & (index.day == 4)
        
        return holidays
