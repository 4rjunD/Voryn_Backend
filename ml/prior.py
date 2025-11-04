"""
Physics Prior Module for TRUE Revenue Pipeline

Implements physics-based revenue estimation using volume × price × netback
formula with uncertainty-aware weighting.
"""

import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

@dataclass
class PhysicsPriorResult:
    """Result of physics prior calculation."""
    
    estimated_revenue: float
    confidence: float
    components: Dict[str, float]
    uncertainty: float
    netback_factor: float
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class PhysicsPrior:
    """Physics-based revenue estimation using volume × price × netback."""
    
    def __init__(self):
        self.netback_factors = self._initialize_netback_factors()
        self.confidence_weights = {}
        self.prior_history = []
    
    def _initialize_netback_factors(self) -> Dict[str, float]:
        """Initialize netback factors by product and country."""
        return {
            # Crude oil netback factors (fraction of price retained after costs)
            "crude_nigeria": 0.75,  # 75% netback for Nigerian crude
            "crude_angola": 0.72,   # 72% netback for Angolan crude
            "crude_algeria": 0.70,  # 70% netback for Algerian crude
            "crude_libya": 0.68,    # 68% netback for Libyan crude
            "crude_international": 0.80,  # 80% netback for international companies
            
            # Refined products netback factors
            "refined_gasoline": 0.85,  # 85% netback for gasoline
            "refined_diesel": 0.82,    # 82% netback for diesel
            "refined_jet_fuel": 0.80,  # 80% netback for jet fuel
            
            # Natural gas netback factors
            "natural_gas_nigeria": 0.60,  # 60% netback for Nigerian gas
            "natural_gas_international": 0.70,  # 70% netback for international gas
        }
    
    def estimate_revenue(self,
                        volume_bbl: float,
                        price_usd_bbl: float,
                        product_type: str = "crude",
                        country: str = "Nigeria",
                        company_type: str = "international",
                        confidence_scores: Optional[Dict[str, float]] = None) -> PhysicsPriorResult:
        """
        Estimate revenue using physics prior.
        
        Args:
            volume_bbl: Production volume in barrels
            price_usd_bbl: Price per barrel in USD
            product_type: Type of product (crude, refined, natural_gas)
            country: Country of operation
            company_type: Type of company (international, national, independent)
            confidence_scores: Confidence scores for inputs
            
        Returns:
            PhysicsPriorResult with estimated revenue and confidence
        """
        # Get netback factor
        netback_key = self._get_netback_key(product_type, country, company_type)
        netback_factor = self.netback_factors.get(netback_key, 0.75)  # Default 75%
        
        # Calculate base revenue
        base_revenue = volume_bbl * price_usd_bbl * netback_factor
        
        # Calculate confidence based on input quality
        confidence = self._calculate_confidence(confidence_scores)
        
        # Calculate uncertainty
        uncertainty = self._calculate_uncertainty(volume_bbl, price_usd_bbl, netback_factor, confidence)
        
        # Create components breakdown
        components = {
            "volume_bbl": volume_bbl,
            "price_usd_bbl": price_usd_bbl,
            "netback_factor": netback_factor,
            "base_revenue": volume_bbl * price_usd_bbl,
            "netback_revenue": base_revenue
        }
        
        result = PhysicsPriorResult(
            estimated_revenue=base_revenue,
            confidence=confidence,
            components=components,
            uncertainty=uncertainty,
            netback_factor=netback_factor,
            metadata={
                "product_type": product_type,
                "country": country,
                "company_type": company_type,
                "netback_key": netback_key
            }
        )
        
        # Store in history
        self.prior_history.append(result)
        
        return result
    
    def _get_netback_key(self, product_type: str, country: str, company_type: str) -> str:
        """Get netback factor key based on product and location."""
        if product_type == "crude":
            if country == "Nigeria":
                return "crude_nigeria"
            elif country == "Angola":
                return "crude_angola"
            elif country == "Algeria":
                return "crude_algeria"
            elif country == "Libya":
                return "crude_libya"
            else:
                return "crude_international"
        
        elif product_type == "refined":
            if "gasoline" in product_type.lower():
                return "refined_gasoline"
            elif "diesel" in product_type.lower():
                return "refined_diesel"
            elif "jet" in product_type.lower():
                return "refined_jet_fuel"
            else:
                return "refined_gasoline"  # Default to gasoline
        
        elif product_type == "natural_gas":
            if country == "Nigeria":
                return "natural_gas_nigeria"
            else:
                return "natural_gas_international"
        
        else:
            return "crude_international"  # Default fallback
    
    def _calculate_confidence(self, confidence_scores: Optional[Dict[str, float]]) -> float:
        """Calculate overall confidence from input confidence scores."""
        if not confidence_scores:
            return 0.5  # Default confidence
        
        # Weight different confidence scores
        weights = {
            "volume_confidence": 0.4,
            "price_confidence": 0.4,
            "allocation_confidence": 0.2
        }
        
        weighted_confidence = 0.0
        total_weight = 0.0
        
        for score_name, weight in weights.items():
            if score_name in confidence_scores:
                weighted_confidence += confidence_scores[score_name] * weight
                total_weight += weight
        
        if total_weight > 0:
            return weighted_confidence / total_weight
        else:
            return 0.5
    
    def _calculate_uncertainty(self,
                              volume_bbl: float,
                              price_usd_bbl: float,
                              netback_factor: float,
                              confidence: float) -> float:
        """Calculate uncertainty in revenue estimate."""
        # Base uncertainty from input variability
        volume_uncertainty = volume_bbl * 0.1  # 10% volume uncertainty
        price_uncertainty = price_usd_bbl * 0.05  # 5% price uncertainty
        netback_uncertainty = netback_factor * 0.1  # 10% netback uncertainty
        
        # Combine uncertainties using error propagation
        base_uncertainty = np.sqrt(
            (volume_uncertainty * price_usd_bbl * netback_factor) ** 2 +
            (volume_bbl * price_uncertainty * netback_factor) ** 2 +
            (volume_bbl * price_usd_bbl * netback_uncertainty) ** 2
        )
        
        # Adjust for confidence
        uncertainty = base_uncertainty * (2 - confidence)  # Higher confidence = lower uncertainty
        
        return uncertainty
    
    def estimate_revenue_batch(self,
                              data: pd.DataFrame,
                              volume_col: str = "allocated_volume_bbl",
                              price_col: str = "realized_price_usd_bbl",
                              product_col: str = "product_type",
                              country_col: str = "country",
                              company_type_col: str = "company_type") -> List[PhysicsPriorResult]:
        """Estimate revenue for a batch of data."""
        results = []
        
        for _, row in data.iterrows():
            try:
                result = self.estimate_revenue(
                    volume_bbl=row[volume_col],
                    price_usd_bbl=row[price_col],
                    product_type=row.get(product_col, "crude"),
                    country=row.get(country_col, "Nigeria"),
                    company_type=row.get(company_type_col, "international")
                )
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to estimate revenue for row: {e}")
                # Create error result
                error_result = PhysicsPriorResult(
                    estimated_revenue=0.0,
                    confidence=0.0,
                    components={},
                    uncertainty=0.0,
                    netback_factor=0.0,
                    metadata={"error": str(e)}
                )
                results.append(error_result)
        
        return results
    
    def update_netback_factor(self,
                             product_type: str,
                             country: str,
                             company_type: str,
                             new_factor: float) -> None:
        """Update netback factor for specific product/location combination."""
        key = self._get_netback_key(product_type, country, company_type)
        self.netback_factors[key] = new_factor
        logger.info(f"Updated netback factor for {key}: {new_factor}")
    
    def get_netback_factors(self) -> Dict[str, float]:
        """Get all netback factors."""
        return self.netback_factors.copy()
    
    def validate_physics_constraints(self,
                                   estimated_revenue: float,
                                   volume_bbl: float,
                                   price_usd_bbl: float) -> List[str]:
        """Validate physics constraints on revenue estimate."""
        violations = []
        
        # Check if revenue is within reasonable bounds
        min_revenue = volume_bbl * price_usd_bbl * 0.3  # At least 30% of gross revenue
        max_revenue = volume_bbl * price_usd_bbl * 1.0  # At most 100% of gross revenue
        
        if estimated_revenue < min_revenue:
            violations.append(f"Revenue {estimated_revenue:.2f} below minimum {min_revenue:.2f}")
        
        if estimated_revenue > max_revenue:
            violations.append(f"Revenue {estimated_revenue:.2f} above maximum {max_revenue:.2f}")
        
        # Check for negative values
        if estimated_revenue < 0:
            violations.append("Revenue cannot be negative")
        
        if volume_bbl < 0:
            violations.append("Volume cannot be negative")
        
        if price_usd_bbl < 0:
            violations.append("Price cannot be negative")
        
        return violations
    
    def get_prior_summary(self) -> Dict[str, Any]:
        """Get summary of physics prior performance."""
        if not self.prior_history:
            return {"total_estimates": 0}
        
        revenues = [result.estimated_revenue for result in self.prior_history]
        confidences = [result.confidence for result in self.prior_history]
        uncertainties = [result.uncertainty for result in self.prior_history]
        
        return {
            "total_estimates": len(self.prior_history),
            "revenue_stats": {
                "mean": np.mean(revenues),
                "std": np.std(revenues),
                "min": np.min(revenues),
                "max": np.max(revenues)
            },
            "confidence_stats": {
                "mean": np.mean(confidences),
                "std": np.std(confidences),
                "min": np.min(confidences),
                "max": np.max(confidences)
            },
            "uncertainty_stats": {
                "mean": np.mean(uncertainties),
                "std": np.std(uncertainties),
                "min": np.min(uncertainties),
                "max": np.max(uncertainties)
            },
            "netback_factors": self.netback_factors
        }


