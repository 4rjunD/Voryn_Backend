"""
Time alignment utilities for data normalization.
"""

from typing import List, Dict, Any
from datetime import datetime, date
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class TimeAligner:
    """Handles time series alignment and resampling."""
    
    def __init__(self, frequency: str = 'M'):
        """
        Initialize time aligner.
        
        Args:
            frequency: Target frequency ('M' for monthly, 'Q' for quarterly, 'Y' for yearly)
        """
        self.frequency = frequency
    
    def align_time_series(self, data: List[Dict[str, Any]], 
                         date_column: str = 'year_month',
                         value_columns: List[str] = None) -> List[Dict[str, Any]]:
        """
        Align time series data to consistent frequency.
        
        Args:
            data: List of records with time information
            date_column: Name of the date column
            value_columns: List of numeric columns to align
        
        Returns:
            List of aligned records
        """
        if not data:
            return []
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Convert date column to datetime
            df[date_column] = pd.to_datetime(df[date_column])
            
            # Set date as index
            df.set_index(date_column, inplace=True)
            
            # Resample to target frequency
            if value_columns:
                # Resample numeric columns
                for col in value_columns:
                    if col in df.columns:
                        df[col] = df[col].resample(self.frequency).sum()
            else:
                # Resample all numeric columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                for col in numeric_cols:
                    df[col] = df[col].resample(self.frequency).sum()
            
            # Forward fill categorical columns
            categorical_cols = df.select_dtypes(include=['object']).columns
            for col in categorical_cols:
                df[col] = df[col].resample(self.frequency).first()
            
            # Reset index
            df.reset_index(inplace=True)
            
            # Convert back to list of dictionaries
            aligned_data = df.to_dict('records')
            
            logger.info(f"Aligned {len(data)} records to {len(aligned_data)} records with frequency {self.frequency}")
            return aligned_data
        
        except Exception as e:
            logger.error(f"Time alignment failed: {e}")
            return data
    
    def fill_missing_periods(self, data: List[Dict[str, Any]], 
                           date_column: str = 'year_month',
                           fill_method: str = 'forward') -> List[Dict[str, Any]]:
        """
        Fill missing time periods in the data.
        
        Args:
            data: List of records with time information
            date_column: Name of the date column
            fill_method: Method to fill missing data ('forward', 'backward', 'interpolate')
        
        Returns:
            List of records with filled missing periods
        """
        if not data:
            return []
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame(data)
            
            # Convert date column to datetime
            df[date_column] = pd.to_datetime(df[date_column])
            
            # Set date as index
            df.set_index(date_column, inplace=True)
            
            # Create complete date range
            start_date = df.index.min()
            end_date = df.index.max()
            date_range = pd.date_range(start=start_date, end=end_date, freq=self.frequency)
            
            # Reindex with complete date range
            df = df.reindex(date_range)
            
            # Fill missing values
            if fill_method == 'forward':
                df = df.fillna(method='ffill')
            elif fill_method == 'backward':
                df = df.fillna(method='bfill')
            elif fill_method == 'interpolate':
                numeric_cols = df.select_dtypes(include=['number']).columns
                for col in numeric_cols:
                    df[col] = df[col].interpolate()
                categorical_cols = df.select_dtypes(include=['object']).columns
                for col in categorical_cols:
                    df[col] = df[col].fillna(method='ffill')
            
            # Reset index
            df.reset_index(inplace=True)
            df.rename(columns={'index': date_column}, inplace=True)
            
            # Convert back to list of dictionaries
            filled_data = df.to_dict('records')
            
            logger.info(f"Filled missing periods: {len(data)} -> {len(filled_data)} records")
            return filled_data
        
        except Exception as e:
            logger.error(f"Missing period filling failed: {e}")
            return data
