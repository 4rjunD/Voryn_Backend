"""
Company Allocation Module for TRUE Revenue Pipeline

Allocates national volumes, trade values, and other metrics to individual
companies using various allocation methods and confidence scoring.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

@dataclass
class AllocationResult:
    """Result of company allocation."""
    
    company_id: str
    allocated_volume_bbl: float
    allocated_trade_value_usd: float
    allocation_confidence: float
    price_confidence: float
    trade_confidence: float
    activity_confidence: float
    allocation_method: str
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class CompanyAllocator:
    """Allocates national-level data to individual companies."""
    
    def __init__(self):
        self.company_weights = {}
        self.allocation_history = []
    
    def set_company_weights(self, weights: Dict[str, float]):
        """Set allocation weights for companies."""
        self.company_weights = weights
        logger.info(f"Set allocation weights for {len(weights)} companies")
    
    def allocate_production_volume(self,
                                 national_volume: float,
                                 companies: List[str],
                                 method: str = "weighted",
                                 **kwargs) -> List[AllocationResult]:
        """
        Allocate national production volume to companies.
        
        Args:
            national_volume: Total national production volume
            companies: List of company IDs
            method: Allocation method (weighted, equal, market_share)
            **kwargs: Additional parameters
            
        Returns:
            List of allocation results
        """
        if method == "weighted":
            return self._allocate_weighted(national_volume, companies, "production")
        elif method == "equal":
            return self._allocate_equal(national_volume, companies, "production")
        elif method == "market_share":
            return self._allocate_market_share(national_volume, companies, "production", **kwargs)
        else:
            raise ValueError(f"Unknown allocation method: {method}")
    
    def allocate_trade_value(self,
                           national_trade_value: float,
                           companies: List[str],
                           method: str = "weighted",
                           **kwargs) -> List[AllocationResult]:
        """
        Allocate national trade value to companies.
        
        Args:
            national_trade_value: Total national trade value
            companies: List of company IDs
            method: Allocation method
            **kwargs: Additional parameters
            
        Returns:
            List of allocation results
        """
        if method == "weighted":
            return self._allocate_weighted(national_trade_value, companies, "trade")
        elif method == "equal":
            return self._allocate_equal(national_trade_value, companies, "trade")
        elif method == "market_share":
            return self._allocate_market_share(national_trade_value, companies, "trade", **kwargs)
        else:
            raise ValueError(f"Unknown allocation method: {method}")
    
    def _allocate_weighted(self,
                          total_value: float,
                          companies: List[str],
                          allocation_type: str) -> List[AllocationResult]:
        """Allocate using predefined weights."""
        results = []
        
        # Get weights for companies
        weights = []
        for company in companies:
            weight = self.company_weights.get(company, 0.1)  # Default 10%
            weights.append(weight)
        
        # Normalize weights
        total_weight = sum(weights)
        if total_weight == 0:
            weights = [1.0 / len(companies)] * len(companies)
        else:
            weights = [w / total_weight for w in weights]
        
        # Allocate values
        for i, company in enumerate(companies):
            allocated_value = total_value * weights[i]
            confidence = self._calculate_weight_confidence(weights[i])
            
            if allocation_type == "production":
                result = AllocationResult(
                    company_id=company,
                    allocated_volume_bbl=allocated_value,
                    allocated_trade_value_usd=0.0,
                    allocation_confidence=confidence,
                    price_confidence=0.0,
                    trade_confidence=0.0,
                    activity_confidence=0.0,
                    allocation_method="weighted",
                    metadata={"weight": weights[i], "total_weight": total_weight}
                )
            else:  # trade
                result = AllocationResult(
                    company_id=company,
                    allocated_volume_bbl=0.0,
                    allocated_trade_value_usd=allocated_value,
                    allocation_confidence=confidence,
                    price_confidence=0.0,
                    trade_confidence=0.0,
                    activity_confidence=0.0,
                    allocation_method="weighted",
                    metadata={"weight": weights[i], "total_weight": total_weight}
                )
            
            results.append(result)
        
        return results
    
    def _allocate_equal(self,
                       total_value: float,
                       companies: List[str],
                       allocation_type: str) -> List[AllocationResult]:
        """Allocate equally among companies."""
        results = []
        per_company_value = total_value / len(companies)
        confidence = 0.5  # Lower confidence for equal allocation
        
        for company in companies:
            if allocation_type == "production":
                result = AllocationResult(
                    company_id=company,
                    allocated_volume_bbl=per_company_value,
                    allocated_trade_value_usd=0.0,
                    allocation_confidence=confidence,
                    price_confidence=0.0,
                    trade_confidence=0.0,
                    activity_confidence=0.0,
                    allocation_method="equal",
                    metadata={"companies_count": len(companies)}
                )
            else:  # trade
                result = AllocationResult(
                    company_id=company,
                    allocated_volume_bbl=0.0,
                    allocated_trade_value_usd=per_company_value,
                    allocation_confidence=confidence,
                    price_confidence=0.0,
                    trade_confidence=0.0,
                    activity_confidence=0.0,
                    allocation_method="equal",
                    metadata={"companies_count": len(companies)}
                )
            
            results.append(result)
        
        return results
    
    def _allocate_market_share(self,
                              total_value: float,
                              companies: List[str],
                              allocation_type: str,
                              market_shares: Optional[Dict[str, float]] = None,
                              **kwargs) -> List[AllocationResult]:
        """Allocate based on market share data."""
        results = []
        
        if not market_shares:
            # Use default market shares based on company size
            market_shares = self._get_default_market_shares(companies)
        
        # Normalize market shares
        total_share = sum(market_shares.values())
        if total_share == 0:
            market_shares = {company: 1.0 / len(companies) for company in companies}
        else:
            market_shares = {k: v / total_share for k, v in market_shares.items()}
        
        # Allocate values
        for company in companies:
            share = market_shares.get(company, 0.0)
            allocated_value = total_value * share
            confidence = self._calculate_market_share_confidence(share)
            
            if allocation_type == "production":
                result = AllocationResult(
                    company_id=company,
                    allocated_volume_bbl=allocated_value,
                    allocated_trade_value_usd=0.0,
                    allocation_confidence=confidence,
                    price_confidence=0.0,
                    trade_confidence=0.0,
                    activity_confidence=0.0,
                    allocation_method="market_share",
                    metadata={"market_share": share, "total_share": total_share}
                )
            else:  # trade
                result = AllocationResult(
                    company_id=company,
                    allocated_volume_bbl=0.0,
                    allocated_trade_value_usd=allocated_value,
                    allocation_confidence=confidence,
                    price_confidence=0.0,
                    trade_confidence=0.0,
                    activity_confidence=0.0,
                    allocation_method="market_share",
                    metadata={"market_share": share, "total_share": total_share}
                )
            
            results.append(result)
        
        return results
    
    def _get_default_market_shares(self, companies: List[str]) -> Dict[str, float]:
        """Get default market shares based on company characteristics."""
        # This would typically be based on historical data, company size, etc.
        # For now, use simple heuristics
        shares = {}
        
        for company in companies:
            company_lower = company.lower()
            
            if any(major in company_lower for major in ["shell", "exxon", "chevron", "bp", "total"]):
                shares[company] = 0.15  # Major international oil companies
            elif any(noc in company_lower for noc in ["nnpc", "sonangol", "sonatrach"]):
                shares[company] = 0.25  # National oil companies
            elif any(indie in company_lower for indie in ["seplat", "oando", "addax"]):
                shares[company] = 0.05  # Independent companies
            else:
                shares[company] = 0.02  # Other companies
        
        return shares
    
    def _calculate_weight_confidence(self, weight: float) -> float:
        """Calculate confidence based on allocation weight."""
        # Higher weights indicate more reliable allocation
        if weight >= 0.2:
            return 0.9
        elif weight >= 0.1:
            return 0.7
        elif weight >= 0.05:
            return 0.5
        else:
            return 0.3
    
    def _calculate_market_share_confidence(self, market_share: float) -> float:
        """Calculate confidence based on market share."""
        # Higher market shares are more reliable
        if market_share >= 0.3:
            return 0.95
        elif market_share >= 0.15:
            return 0.8
        elif market_share >= 0.05:
            return 0.6
        else:
            return 0.4
    
    def calculate_price_realization(self,
                                  company_id: str,
                                  benchmark_prices: Dict[str, float],
                                  company_location: str = "Nigeria",
                                  product_type: str = "crude") -> Tuple[float, float]:
        """
        Calculate realized price for a company.
        
        Args:
            company_id: Company identifier
            benchmark_prices: Dictionary of benchmark prices
            company_location: Company's primary location
            product_type: Type of product (crude, refined, etc.)
            
        Returns:
            Tuple of (realized_price, confidence)
        """
        # Select appropriate benchmark based on location and product
        if company_location == "Nigeria":
            if "bonny_light" in benchmark_prices:
                base_price = benchmark_prices["bonny_light"]
                confidence = 0.9
            elif "brent" in benchmark_prices:
                base_price = benchmark_prices["brent"]
                confidence = 0.8
            else:
                base_price = benchmark_prices.get("wti", 75.0)
                confidence = 0.6
        else:
            # International companies
            if "brent" in benchmark_prices:
                base_price = benchmark_prices["brent"]
                confidence = 0.85
            else:
                base_price = benchmark_prices.get("wti", 75.0)
                confidence = 0.7
        
        # Apply regional differentials
        if company_location == "Nigeria":
            # Nigerian crude typically trades at a premium to Brent
            differential = 1.5  # USD per barrel
            base_price += differential
            confidence *= 0.95  # Slight uncertainty in differential
        
        # Apply product-specific adjustments
        if product_type == "refined":
            # Refined products typically have higher margins
            base_price *= 1.1
            confidence *= 0.9
        
        return base_price, confidence
    
    def calculate_activity_confidence(self,
                                    company_id: str,
                                    port_calls: int = 0,
                                    vessel_tonnage: float = 0.0,
                                    ghg_emissions: float = 0.0) -> float:
        """
        Calculate activity confidence based on operational indicators.
        
        Args:
            company_id: Company identifier
            port_calls: Number of port calls
            vessel_tonnage: Total vessel tonnage
            ghg_emissions: GHG emissions
            
        Returns:
            Activity confidence score
        """
        confidence_factors = []
        
        # Port calls factor
        if port_calls > 0:
            port_confidence = min(port_calls / 100, 1.0)  # Normalize to 0-1
            confidence_factors.append(port_confidence)
        
        # Vessel tonnage factor
        if vessel_tonnage > 0:
            tonnage_confidence = min(vessel_tonnage / 1000000, 1.0)  # Normalize to 0-1
            confidence_factors.append(tonnage_confidence)
        
        # GHG emissions factor (higher emissions = more activity)
        if ghg_emissions > 0:
            emissions_confidence = min(ghg_emissions / 1000000, 1.0)  # Normalize to 0-1
            confidence_factors.append(emissions_confidence)
        
        if not confidence_factors:
            return 0.5  # Default confidence
        
        # Average confidence factors
        return sum(confidence_factors) / len(confidence_factors)
    
    def get_allocation_summary(self) -> Dict[str, Any]:
        """Get summary of allocation operations."""
        return {
            "total_allocations": len(self.allocation_history),
            "companies_with_weights": len(self.company_weights),
            "allocation_methods_used": list(set(
                result.allocation_method for result in self.allocation_history
            )),
            "average_confidence": np.mean([
                result.allocation_confidence for result in self.allocation_history
            ]) if self.allocation_history else 0.0
        }


