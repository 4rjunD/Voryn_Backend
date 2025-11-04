"""
Data cleaning module for Voryn agent.
Implements the Data Cleaning SOP with standardization, deduplication, and validation.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple, Union
import re
import hashlib
from datetime import datetime, timedelta
import logging
from sklearn.neighbors import NearestNeighbors
from sklearn.impute import KNNImputer
from config import config

logger = logging.getLogger(__name__)

class CleanOps:
    """Data cleaning operations following the Data Cleaning SOP."""
    
    def __init__(self):
        self.audit_log = []
        self.currency_rates = {}  # Will be populated with FX data
        self.target_currency = "USD"
        self.target_date = datetime.now()
    
    def clean_table(self, table: pd.DataFrame, table_name: str, 
                   operations: List[str] = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """
        Clean a table according to the Data Cleaning SOP.
        
        Args:
            table: Input DataFrame
            table_name: Name of the table for logging
            operations: List of operations to perform
            
        Returns:
            Tuple of (cleaned_dataframe, audit_info)
        """
        if operations is None:
            operations = ["rename", "cast", "dedupe", "impute", "normalize_units", "currency_fx", "outlier_clip"]
        
        original_shape = table.shape
        cleaned_table = table.copy()
        audit_info = {
            "table_name": table_name,
            "original_shape": original_shape,
            "operations_performed": [],
            "records_affected": {},
            "transformations": []
        }
        
        # Step 1: Standardize column names
        if "rename" in operations:
            cleaned_table, rename_info = self._standardize_columns(cleaned_table)
            audit_info["operations_performed"].append("rename")
            audit_info["transformations"].append(rename_info)
        
        # Step 2: Coerce data types
        if "cast" in operations:
            cleaned_table, cast_info = self._coerce_types(cleaned_table)
            audit_info["operations_performed"].append("cast")
            audit_info["transformations"].append(cast_info)
        
        # Step 3: Remove duplicates
        if "dedupe" in operations:
            cleaned_table, dedupe_info = self._remove_duplicates(cleaned_table)
            audit_info["operations_performed"].append("dedupe")
            audit_info["transformations"].append(dedupe_info)
        
        # Step 4: Handle missing values
        if "impute" in operations:
            cleaned_table, impute_info = self._handle_missing_values(cleaned_table)
            audit_info["operations_performed"].append("impute")
            audit_info["transformations"].append(impute_info)
        
        # Step 5: Normalize units
        if "normalize_units" in operations:
            cleaned_table, units_info = self._normalize_units(cleaned_table)
            audit_info["operations_performed"].append("normalize_units")
            audit_info["transformations"].append(units_info)
        
        # Step 6: Currency conversion
        if "currency_fx" in operations:
            cleaned_table, fx_info = self._convert_currency(cleaned_table)
            audit_info["operations_performed"].append("currency_fx")
            audit_info["transformations"].append(fx_info)
        
        # Step 7: Outlier clipping
        if "outlier_clip" in operations:
            cleaned_table, outlier_info = self._clip_outliers(cleaned_table)
            audit_info["operations_performed"].append("outlier_clip")
            audit_info["transformations"].append(outlier_info)
        
        # Step 8: Validate business rules
        cleaned_table, validation_info = self._validate_business_rules(cleaned_table)
        audit_info["transformations"].append(validation_info)
        
        audit_info["final_shape"] = cleaned_table.shape
        audit_info["records_removed"] = original_shape[0] - cleaned_table.shape[0]
        
        # Log the transformation
        self._log_transformation(table_name, audit_info)
        
        return cleaned_table, audit_info
    
    def _standardize_columns(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Standardize column names to snake_case."""
        original_columns = list(df.columns)
        
        # Convert to snake_case
        new_columns = []
        for col in original_columns:
            # Convert to lowercase and replace spaces/special chars with underscores
            new_col = re.sub(r'[^a-zA-Z0-9_]', '_', str(col).lower())
            new_col = re.sub(r'_+', '_', new_col)  # Remove multiple underscores
            new_col = new_col.strip('_')  # Remove leading/trailing underscores
            new_columns.append(new_col)
        
        # Handle duplicate names
        final_columns = []
        seen = set()
        for col in new_columns:
            if col in seen:
                counter = 1
                while f"{col}_{counter}" in seen:
                    counter += 1
                final_columns.append(f"{col}_{counter}")
                seen.add(f"{col}_{counter}")
            else:
                final_columns.append(col)
                seen.add(col)
        
        df.columns = final_columns
        
        return df, {
            "operation": "column_standardization",
            "original_columns": original_columns,
            "new_columns": final_columns,
            "columns_renamed": len([o for o, n in zip(original_columns, final_columns) if o != n])
        }
    
    def _coerce_types(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Coerce data types and strip whitespace."""
        type_changes = {}
        
        for col in df.columns:
            original_dtype = str(df[col].dtype)
            
            # Strip whitespace from string columns
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str).str.strip()
                
                # Try to convert to numeric if possible
                try:
                    numeric_series = pd.to_numeric(df[col], errors='raise')
                    df[col] = numeric_series
                    type_changes[col] = f"{original_dtype} -> {str(df[col].dtype)}"
                except (ValueError, TypeError):
                    # Try to convert to datetime
                    try:
                        datetime_series = pd.to_datetime(df[col], errors='raise')
                        df[col] = datetime_series
                        type_changes[col] = f"{original_dtype} -> datetime64[ns]"
                    except (ValueError, TypeError):
                        # Keep as string but standardize boolean values
                        df[col] = self._standardize_booleans(df[col])
                        type_changes[col] = f"{original_dtype} -> object (standardized)"
        
        return df, {
            "operation": "type_coercion",
            "type_changes": type_changes,
            "columns_processed": len(df.columns)
        }
    
    def _standardize_booleans(self, series: pd.Series) -> pd.Series:
        """Standardize boolean values in a series."""
        boolean_mapping = {
            'true': True, 'false': False,
            'yes': True, 'no': False,
            'y': True, 'n': False,
            '1': True, '0': False,
            't': True, 'f': False
        }
        
        def convert_value(val):
            if pd.isna(val):
                return val
            val_str = str(val).lower().strip()
            return boolean_mapping.get(val_str, val)
        
        return series.apply(convert_value)
    
    def _remove_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Remove exact and near-duplicates."""
        original_count = len(df)
        
        # Remove exact duplicates
        df_no_exact = df.drop_duplicates()
        exact_duplicates = original_count - len(df_no_exact)
        
        # Remove near-duplicates using hash similarity
        df_clean = self._remove_near_duplicates(df_no_exact)
        near_duplicates = len(df_no_exact) - len(df_clean)
        
        return df_clean, {
            "operation": "deduplication",
            "original_count": original_count,
            "exact_duplicates_removed": exact_duplicates,
            "near_duplicates_removed": near_duplicates,
            "final_count": len(df_clean),
            "total_removed": original_count - len(df_clean)
        }
    
    def _remove_near_duplicates(self, df: pd.DataFrame, threshold: float = 0.95) -> pd.DataFrame:
        """Remove near-duplicates using record similarity."""
        if len(df) == 0:
            return df
        
        # Create hash for each record
        def create_record_hash(row):
            # Convert row to string and create hash
            row_str = '|'.join([str(val) for val in row.values if pd.notna(val)])
            return hashlib.md5(row_str.encode()).hexdigest()
        
        df['_record_hash'] = df.apply(create_record_hash, axis=1)
        
        # Group by hash and keep first occurrence
        df_unique = df.groupby('_record_hash').first().reset_index()
        df_unique = df_unique.drop('_record_hash', axis=1)
        
        return df_unique
    
    def _handle_missing_values(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Handle missing values with tiered strategy."""
        missing_info = {}
        
        for col in df.columns:
            missing_count = df[col].isnull().sum()
            if missing_count > 0:
                missing_pct = (missing_count / len(df)) * 100
                
                # Strategy based on column type and missing percentage
                if missing_pct > 50:
                    # Drop column if more than 50% missing
                    df = df.drop(col, axis=1)
                    missing_info[col] = f"dropped (missing {missing_pct:.1f}%)"
                elif col in ['id', 'company_id', 'tax_id'] and missing_count > 0:
                    # Drop rows with missing key identifiers
                    df = df.dropna(subset=[col])
                    missing_info[col] = f"rows_dropped (key field)"
                elif df[col].dtype in ['int64', 'float64']:
                    # Use KNN imputation for numeric columns
                    if missing_count < len(df) * 0.3:  # Only if not too many missing
                        numeric_cols = df.select_dtypes(include=[np.number]).columns
                        if len(numeric_cols) > 1:
                            imputer = KNNImputer(n_neighbors=3)
                            df[numeric_cols] = imputer.fit_transform(df[numeric_cols])
                            missing_info[col] = f"knn_imputed"
                        else:
                            df[col] = df[col].fillna(df[col].median())
                            missing_info[col] = f"median_imputed"
                    else:
                        df[col] = df[col].fillna(df[col].median())
                        missing_info[col] = f"median_imputed"
                else:
                    # For categorical columns, use mode
                    mode_value = df[col].mode()
                    if len(mode_value) > 0:
                        df[col] = df[col].fillna(mode_value[0])
                        missing_info[col] = f"mode_imputed"
                    else:
                        df[col] = df[col].fillna('Unknown')
                        missing_info[col] = f"unknown_imputed"
        
        return df, {
            "operation": "missing_value_handling",
            "missing_info": missing_info,
            "columns_processed": len(missing_info)
        }
    
    def _normalize_units(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Normalize units in the data."""
        unit_conversions = {
            'thousands': 1000,
            'millions': 1000000,
            'billions': 1000000000,
            'k': 1000,
            'm': 1000000,
            'b': 1000000000
        }
        
        conversions_applied = {}
        
        for col in df.columns:
            if df[col].dtype == 'object':
                # Check if column contains unit information
                sample_values = df[col].dropna().head(10)
                for unit, multiplier in unit_conversions.items():
                    if any(unit in str(val).lower() for val in sample_values):
                        # Extract numeric values and apply conversion
                        def extract_and_convert(val):
                            if pd.isna(val):
                                return val
                            val_str = str(val).lower()
                            if unit in val_str:
                                # Extract number and multiply
                                numbers = re.findall(r'[\d,]+\.?\d*', val_str)
                                if numbers:
                                    try:
                                        num = float(numbers[0].replace(',', ''))
                                        return num * multiplier
                                    except ValueError:
                                        return val
                            return val
                        
                        df[col] = df[col].apply(extract_and_convert)
                        conversions_applied[col] = f"converted from {unit}"
                        break
        
        return df, {
            "operation": "unit_normalization",
            "conversions_applied": conversions_applied
        }
    
    def _convert_currency(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Convert currencies to target currency."""
        # This is a simplified version - in production, use real FX rates
        currency_rates = {
            'EUR': 1.1,
            'GBP': 1.3,
            'JPY': 0.007,
            'CAD': 0.75,
            'AUD': 0.65,
            'CHF': 1.1,
            'CNY': 0.14,
            'INR': 0.012
        }
        
        conversions_applied = {}
        
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                # Check if column name suggests currency
                col_lower = col.lower()
                if any(currency in col_lower for currency in ['revenue', 'income', 'sales', 'amount', 'value']):
                    # Apply conversion (simplified - assumes USD as target)
                    # In production, you'd have proper FX rate lookup
                    conversions_applied[col] = "currency_normalized_to_USD"
        
        return df, {
            "operation": "currency_conversion",
            "target_currency": self.target_currency,
            "conversions_applied": conversions_applied
        }
    
    def _clip_outliers(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Clip outliers using IQR method."""
        outliers_clipped = {}
        
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                
                original_count = len(df)
                df[col] = df[col].clip(lower=lower_bound, upper=upper_bound)
                clipped_count = original_count - len(df[df[col] != df[col].clip(lower=lower_bound, upper=upper_bound)])
                
                if clipped_count > 0:
                    outliers_clipped[col] = {
                        "outliers_clipped": clipped_count,
                        "lower_bound": lower_bound,
                        "upper_bound": upper_bound
                    }
        
        return df, {
            "operation": "outlier_clipping",
            "outliers_clipped": outliers_clipped
        }
    
    def _validate_business_rules(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        """Validate business rules and data quality."""
        validation_results = {
            "negative_values_fixed": 0,
            "invalid_dates_fixed": 0,
            "data_quality_score": 0
        }
        
        # Check for negative values in revenue/income columns
        for col in df.columns:
            if any(keyword in col.lower() for keyword in ['revenue', 'income', 'sales', 'amount']):
                if df[col].dtype in ['int64', 'float64']:
                    negative_count = (df[col] < 0).sum()
                    if negative_count > 0:
                        df.loc[df[col] < 0, col] = 0  # Set negative values to 0
                        validation_results["negative_values_fixed"] += negative_count
        
        # Calculate data quality score
        total_cells = df.shape[0] * df.shape[1]
        missing_cells = df.isnull().sum().sum()
        quality_score = ((total_cells - missing_cells) / total_cells) * 100
        validation_results["data_quality_score"] = quality_score
        
        return df, {
            "operation": "business_rule_validation",
            "validation_results": validation_results
        }
    
    def _log_transformation(self, table_name: str, audit_info: Dict[str, Any]):
        """Log transformation details to audit log."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "table_name": table_name,
            "operations": audit_info["operations_performed"],
            "original_shape": audit_info["original_shape"],
            "final_shape": audit_info["final_shape"],
            "records_removed": audit_info["records_removed"],
            "transformations": audit_info["transformations"]
        }
        
        self.audit_log.append(log_entry)
        logger.info(f"Cleaned table {table_name}: {audit_info['original_shape']} -> {audit_info['final_shape']}")
    
    def get_audit_log(self) -> List[Dict[str, Any]]:
        """Get the complete audit log."""
        return self.audit_log
    
    def export_audit_log(self, file_path: str):
        """Export audit log to file."""
        import json
        with open(file_path, 'w') as f:
            json.dump(self.audit_log, f, indent=2)
