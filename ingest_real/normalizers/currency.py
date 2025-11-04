"""
Currency conversion utilities.
"""

import requests
from typing import Dict, Any, Optional
from datetime import date, datetime
import logging
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class CurrencyConverter:
    """Handles currency conversion using exchange rate APIs."""
    
    def __init__(self, cache_path: str = "data/cache/currency"):
        self.cache_path = Path(cache_path)
        self.cache_path.mkdir(parents=True, exist_ok=True)
        self.exchange_rates: Dict[str, Dict[str, float]] = {}
        self._load_cached_rates()
    
    def convert(self, amount: float, from_currency: str, to_currency: str, 
                conversion_date: date) -> float:
        """
        Convert amount from one currency to another.
        
        Args:
            amount: Amount to convert
            from_currency: Source currency code (e.g., 'USD', 'EUR')
            to_currency: Target currency code (e.g., 'USD', 'EUR')
            conversion_date: Date for exchange rate lookup
        
        Returns:
            Converted amount in target currency
        """
        if from_currency == to_currency:
            return amount
        
        try:
            # Get exchange rate
            rate = self._get_exchange_rate(from_currency, to_currency, conversion_date)
            return amount * rate
        
        except Exception as e:
            logger.error(f"Currency conversion failed: {e}")
            return amount  # Return original amount if conversion fails
    
    def _get_exchange_rate(self, from_currency: str, to_currency: str, 
                          conversion_date: date) -> float:
        """Get exchange rate between two currencies for a specific date."""
        date_str = conversion_date.strftime('%Y-%m-%d')
        
        # Check cache first
        cache_key = f"{from_currency}_{to_currency}_{date_str}"
        if cache_key in self.exchange_rates.get(date_str, {}):
            return self.exchange_rates[date_str][cache_key]
        
        # Fetch from API
        try:
            rate = self._fetch_exchange_rate(from_currency, to_currency, conversion_date)
            
            # Cache the rate
            if date_str not in self.exchange_rates:
                self.exchange_rates[date_str] = {}
            self.exchange_rates[date_str][cache_key] = rate
            
            # Save to cache file
            self._save_cached_rates()
            
            return rate
        
        except Exception as e:
            logger.error(f"Failed to fetch exchange rate: {e}")
            # Return 1.0 as fallback (no conversion)
            return 1.0
    
    def _fetch_exchange_rate(self, from_currency: str, to_currency: str, 
                           conversion_date: date) -> float:
        """Fetch exchange rate from external API."""
        # Try exchangeratesapi.io first (free tier)
        try:
            url = f"https://api.exchangeratesapi.io/{conversion_date}"
            params = {'base': from_currency, 'symbols': to_currency}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if 'rates' in data and to_currency in data['rates']:
                return data['rates'][to_currency]
        
        except Exception as e:
            logger.warning(f"exchangeratesapi.io failed: {e}")
        
        # Fallback to fixer.io (requires API key)
        try:
            api_key = self._get_fixer_api_key()
            if api_key:
                url = f"http://data.fixer.io/{conversion_date}"
                params = {
                    'access_key': api_key,
                    'base': from_currency,
                    'symbols': to_currency
                }
                
                response = requests.get(url, params=params, timeout=10)
                response.raise_for_status()
                
                data = response.json()
                if 'rates' in data and to_currency in data['rates']:
                    return data['rates'][to_currency]
        
        except Exception as e:
            logger.warning(f"fixer.io failed: {e}")
        
        # Final fallback: use current rates
        logger.warning(f"Using current exchange rate for {from_currency}->{to_currency}")
        return self._get_current_rate(from_currency, to_currency)
    
    def _get_current_rate(self, from_currency: str, to_currency: str) -> float:
        """Get current exchange rate as fallback."""
        try:
            url = f"https://api.exchangeratesapi.io/latest"
            params = {'base': from_currency, 'symbols': to_currency}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            if 'rates' in data and to_currency in data['rates']:
                return data['rates'][to_currency]
        
        except Exception as e:
            logger.error(f"Failed to get current rate: {e}")
        
        return 1.0  # Ultimate fallback
    
    def _get_fixer_api_key(self) -> Optional[str]:
        """Get Fixer.io API key from environment."""
        import os
        return os.getenv('FIXER_API_KEY')
    
    def _load_cached_rates(self):
        """Load cached exchange rates from file."""
        cache_file = self.cache_path / "exchange_rates.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    self.exchange_rates = json.load(f)
                logger.info(f"Loaded {len(self.exchange_rates)} cached exchange rate dates")
            except Exception as e:
                logger.warning(f"Failed to load cached rates: {e}")
                self.exchange_rates = {}
        else:
            self.exchange_rates = {}
    
    def _save_cached_rates(self):
        """Save exchange rates to cache file."""
        cache_file = self.cache_path / "exchange_rates.json"
        try:
            with open(cache_file, 'w') as f:
                json.dump(self.exchange_rates, f, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save cached rates: {e}")
    
    def get_supported_currencies(self) -> list:
        """Get list of supported currency codes."""
        return [
            'USD', 'EUR', 'GBP', 'JPY', 'CHF', 'CAD', 'AUD', 'NZD',
            'SEK', 'NOK', 'DKK', 'PLN', 'CZK', 'HUF', 'RUB', 'TRY',
            'BRL', 'MXN', 'ZAR', 'KRW', 'SGD', 'HKD', 'CNY', 'INR',
            'AED', 'SAR', 'QAR', 'KWD', 'BHD', 'OMR', 'JOD', 'LBP',
            'EGP', 'NGN', 'GHS', 'KES', 'TZS', 'UGX', 'ZMW', 'BWP',
            'MUR', 'SCR', 'SZL', 'LSL', 'NAD', 'ZWL'
        ]
