"""
Utility Functions for TRUE Revenue Pipeline

Provides data parsing, unit conversion, and other utility functions
for data ingestion and processing.
"""

import re
import json
import csv
import io
from typing import Dict, Any, List, Optional, Union, Tuple
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)

class DataParser:
    """Parser for various data formats."""
    
    @staticmethod
    def parse_csv(content: str, **kwargs) -> List[Dict[str, Any]]:
        """Parse CSV content into list of dictionaries."""
        try:
            csv_reader = csv.DictReader(io.StringIO(content))
            return list(csv_reader)
        except Exception as e:
            logger.error(f"Failed to parse CSV: {e}")
            raise
    
    @staticmethod
    def parse_json(content: str) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """Parse JSON content."""
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            raise
    
    @staticmethod
    def parse_excel(content: bytes, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """Parse Excel content."""
        try:
            return pd.read_excel(io.BytesIO(content), sheet_name=sheet_name)
        except Exception as e:
            logger.error(f"Failed to parse Excel: {e}")
            raise
    
    @staticmethod
    def parse_xml(content: str) -> Dict[str, Any]:
        """Parse XML content (basic implementation)."""
        try:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(content)
            return DataParser._xml_to_dict(root)
        except Exception as e:
            logger.error(f"Failed to parse XML: {e}")
            raise
    
    @staticmethod
    def _xml_to_dict(element) -> Dict[str, Any]:
        """Convert XML element to dictionary."""
        result = {}
        
        # Add attributes
        if element.attrib:
            result['@attributes'] = element.attrib
        
        # Add text content
        if element.text and element.text.strip():
            result['text'] = element.text.strip()
        
        # Add children
        for child in element:
            child_data = DataParser._xml_to_dict(child)
            if child.tag in result:
                if not isinstance(result[child.tag], list):
                    result[child.tag] = [result[child.tag]]
                result[child.tag].append(child_data)
            else:
                result[child.tag] = child_data
        
        return result

class UnitConverter:
    """Handles unit conversions for various measurements."""
    
    # Volume conversions (to barrels)
    VOLUME_CONVERSIONS = {
        'bbl': 1.0,
        'barrel': 1.0,
        'barrels': 1.0,
        'mbbl': 1000.0,
        'thousand_barrels': 1000.0,
        'mmbbl': 1000000.0,
        'million_barrels': 1000000.0,
        'billion_barrels': 1000000000.0,
        'bbbl': 1000000000.0,
        'cubic_meter': 6.28981,
        'm3': 6.28981,
        'cubic_meters': 6.28981,
        'liter': 0.00628981,
        'liters': 0.00628981,
        'gallon': 0.0238095,
        'gallons': 0.0238095,
        'us_gallon': 0.0238095,
        'us_gallons': 0.0238095,
        'imperial_gallon': 0.028594,
        'imperial_gallons': 0.028594,
        'tonne': 7.33,  # Approximate for crude oil
        'tonnes': 7.33,
        'metric_ton': 7.33,
        'metric_tons': 7.33,
        'ton': 7.33,
        'tons': 7.33
    }
    
    # Currency conversions (to USD)
    CURRENCY_CONVERSIONS = {
        'USD': 1.0,
        'US$': 1.0,
        '$': 1.0,
        'EUR': 1.05,  # Placeholder - should use real rates
        '€': 1.05,
        'GBP': 1.25,  # Placeholder
        '£': 1.25,
        'NGN': 0.0007,  # Placeholder
        '₦': 0.0007,
        'CAD': 0.75,  # Placeholder
        'C$': 0.75,
        'AUD': 0.65,  # Placeholder
        'A$': 0.65,
        'JPY': 0.0067,  # Placeholder
        '¥': 0.0067,
        'CNY': 0.14,  # Placeholder
        '¥': 0.14
    }
    
    # Weight conversions (to tonnes)
    WEIGHT_CONVERSIONS = {
        'tonne': 1.0,
        'tonnes': 1.0,
        'metric_ton': 1.0,
        'metric_tons': 1.0,
        'ton': 0.907185,  # US ton
        'tons': 0.907185,
        'short_ton': 0.907185,
        'short_tons': 0.907185,
        'long_ton': 1.01605,
        'long_tons': 1.01605,
        'kg': 0.001,
        'kilogram': 0.001,
        'kilograms': 0.001,
        'pound': 0.000453592,
        'pounds': 0.000453592,
        'lb': 0.000453592,
        'lbs': 0.000453592
    }
    
    @classmethod
    def convert_volume(cls, value: Union[float, str], from_unit: str, to_unit: str = 'bbl') -> float:
        """Convert volume between units."""
        try:
            if isinstance(value, str):
                value = float(value.replace(',', ''))
        except (ValueError, AttributeError):
            logger.warning(f"Could not convert value to float: {value}")
            return 0.0
        
        from_unit = from_unit.lower().strip()
        to_unit = to_unit.lower().strip()
        
        if from_unit not in cls.VOLUME_CONVERSIONS:
            logger.warning(f"Unknown volume unit: {from_unit}")
            return value
        
        if to_unit not in cls.VOLUME_CONVERSIONS:
            logger.warning(f"Unknown target volume unit: {to_unit}")
            return value
        
        # Convert to base unit (barrels) then to target unit
        base_value = value * cls.VOLUME_CONVERSIONS[from_unit]
        return base_value / cls.VOLUME_CONVERSIONS[to_unit]
    
    @classmethod
    def convert_currency(cls, value: Union[float, str], from_currency: str, to_currency: str = 'USD') -> float:
        """Convert currency between units."""
        try:
            if isinstance(value, str):
                value = float(value.replace(',', '').replace('$', '').replace('€', '').replace('£', ''))
        except (ValueError, AttributeError):
            logger.warning(f"Could not convert value to float: {value}")
            return 0.0
        
        from_currency = from_currency.upper().strip()
        to_currency = to_currency.upper().strip()
        
        if from_currency not in cls.CURRENCY_CONVERSIONS:
            logger.warning(f"Unknown currency: {from_currency}")
            return value
        
        if to_currency not in cls.CURRENCY_CONVERSIONS:
            logger.warning(f"Unknown target currency: {to_currency}")
            return value
        
        # Convert to USD then to target currency
        usd_value = value * cls.CURRENCY_CONVERSIONS[from_currency]
        return usd_value / cls.CURRENCY_CONVERSIONS[to_currency]
    
    @classmethod
    def convert_weight(cls, value: Union[float, str], from_unit: str, to_unit: str = 'tonne') -> float:
        """Convert weight between units."""
        try:
            if isinstance(value, str):
                value = float(value.replace(',', ''))
        except (ValueError, AttributeError):
            logger.warning(f"Could not convert value to float: {value}")
            return 0.0
        
        from_unit = from_unit.lower().strip()
        to_unit = to_unit.lower().strip()
        
        if from_unit not in cls.WEIGHT_CONVERSIONS:
            logger.warning(f"Unknown weight unit: {from_unit}")
            return value
        
        if to_unit not in cls.WEIGHT_CONVERSIONS:
            logger.warning(f"Unknown target weight unit: {to_unit}")
            return value
        
        # Convert to base unit (tonnes) then to target unit
        base_value = value * cls.WEIGHT_CONVERSIONS[from_unit]
        return base_value / cls.WEIGHT_CONVERSIONS[to_unit]
    
    @classmethod
    def normalize_unit(cls, unit: str) -> str:
        """Normalize unit string to standard form."""
        unit = unit.lower().strip()
        
        # Volume normalization
        if unit in ['bbl', 'barrel', 'barrels']:
            return 'bbl'
        elif unit in ['mbbl', 'thousand_barrels']:
            return 'mbbl'
        elif unit in ['mmbbl', 'million_barrels']:
            return 'mmbbl'
        elif unit in ['cubic_meter', 'm3', 'cubic_meters']:
            return 'm3'
        
        # Currency normalization
        elif unit in ['usd', 'us$', '$']:
            return 'USD'
        elif unit in ['eur', '€']:
            return 'EUR'
        elif unit in ['gbp', '£']:
            return 'GBP'
        
        # Weight normalization
        elif unit in ['tonne', 'tonnes', 'metric_ton', 'metric_tons']:
            return 'tonne'
        elif unit in ['ton', 'tons', 'short_ton', 'short_tons']:
            return 'ton'
        
        return unit

class DataValidator:
    """Validates data quality and consistency."""
    
    @staticmethod
    def validate_numeric(value: Any, min_val: Optional[float] = None, max_val: Optional[float] = None) -> bool:
        """Validate that value is numeric and within bounds."""
        try:
            num_val = float(value)
            if min_val is not None and num_val < min_val:
                return False
            if max_val is not None and num_val > max_val:
                return False
            return True
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def validate_date(date_str: str, format: str = "%Y-%m-%d") -> bool:
        """Validate date string format."""
        try:
            datetime.strptime(date_str, format)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def validate_currency_code(currency: str) -> bool:
        """Validate currency code format."""
        return len(currency) == 3 and currency.isalpha()
    
    @staticmethod
    def validate_country_code(country: str) -> bool:
        """Validate country code format (ISO 3166-1 alpha-2)."""
        return len(country) == 2 and country.isalpha()

class TextProcessor:
    """Processes and cleans text data."""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text."""
        if not isinstance(text, str):
            return str(text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s\-.,()]', '', text)
        
        return text
    
    @staticmethod
    def extract_numbers(text: str) -> List[float]:
        """Extract all numbers from text."""
        pattern = r'-?\d+(?:,\d{3})*(?:\.\d+)?'
        matches = re.findall(pattern, text)
        return [float(match.replace(',', '')) for match in matches]
    
    @staticmethod
    def extract_currency(text: str) -> Tuple[Optional[float], Optional[str]]:
        """Extract currency amount and code from text."""
        # Pattern for currency amounts
        pattern = r'([$€£¥₦]?)\s*([\d,]+\.?\d*)\s*([A-Z]{3})?'
        match = re.search(pattern, text)
        
        if match:
            symbol, amount, currency = match.groups()
            try:
                value = float(amount.replace(',', ''))
                return value, currency or symbol
            except ValueError:
                pass
        
        return None, None

def safe_float(value: Any, default: float = 0.0) -> float:
    """Safely convert value to float."""
    try:
        if isinstance(value, str):
            # Remove common formatting
            value = value.replace(',', '').replace('$', '').replace('%', '')
        return float(value)
    except (ValueError, TypeError):
        return default

def safe_int(value: Any, default: int = 0) -> int:
    """Safely convert value to int."""
    try:
        if isinstance(value, str):
            value = value.replace(',', '')
        return int(float(value))
    except (ValueError, TypeError):
        return default

def format_currency(value: float, currency: str = 'USD', decimals: int = 2) -> str:
    """Format value as currency."""
    if currency == 'USD':
        return f"${value:,.{decimals}f}"
    elif currency == 'EUR':
        return f"€{value:,.{decimals}f}"
    elif currency == 'GBP':
        return f"£{value:,.{decimals}f}"
    else:
        return f"{value:,.{decimals}f} {currency}"

def format_volume(value: float, unit: str = 'bbl', decimals: int = 2) -> str:
    """Format value as volume."""
    if unit == 'bbl':
        return f"{value:,.{decimals}f} bbl"
    elif unit == 'mbbl':
        return f"{value:,.{decimals}f} mbbl"
    elif unit == 'mmbbl':
        return f"{value:,.{decimals}f} mmbbl"
    else:
        return f"{value:,.{decimals}f} {unit}"