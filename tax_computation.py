"""
Tax computation module for Voryn agent.
Handles expected tax calculation and discrepancy scoring.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
from config import config

logger = logging.getLogger(__name__)

class TaxComputation:
    """Tax computation and discrepancy scoring."""
    
    def __init__(self, jurisdiction: str = "US", tax_rules_version: str = "2024"):
        self.jurisdiction = jurisdiction
        self.tax_rules_version = tax_rules_version
        self.tax_rates = self._load_tax_rates()
        self.deduction_rates = self._load_deduction_rates()
    
    def compute_expected_tax(self, estimated_revenue: pd.Series, 
                           deductible_estimates: Optional[pd.Series] = None,
                           sector: Optional[str] = None) -> pd.Series:
        """
        Compute expected tax based on estimated revenue.
        
        Args:
            estimated_revenue: Estimated revenue series
            deductible_estimates: Optional deductible estimates
            sector: Optional sector for sector-specific rules
            
        Returns:
            Expected tax series
        """
        # Calculate taxable base
        if deductible_estimates is not None:
            taxable_base = estimated_revenue - deductible_estimates
        else:
            # Use sector-specific deduction rates
            deduction_rate = self._get_deduction_rate(sector)
            deductible_estimates = estimated_revenue * deduction_rate
            taxable_base = estimated_revenue - deductible_estimates
        
        # Apply tax rate
        tax_rate = self._get_tax_rate(sector)
        expected_tax = taxable_base * tax_rate
        
        # Apply any sector-specific adjustments
        if sector:
            expected_tax = self._apply_sector_adjustments(expected_tax, sector)
        
        return expected_tax
    
    def calculate_tax_gap(self, expected_tax: pd.Series, 
                         reported_tax: pd.Series) -> pd.Series:
        """
        Calculate tax gap between expected and reported tax.
        
        Args:
            expected_tax: Expected tax series
            reported_tax: Reported tax series
            
        Returns:
            Tax gap series
        """
        return expected_tax - reported_tax
    
    def calculate_discrepancy_score(self, tax_gap: pd.Series, 
                                  consistency_weight: float = 1.0,
                                  signal_agreement: float = 1.0) -> pd.Series:
        """
        Calculate discrepancy score using sigmoid function.
        
        Args:
            tax_gap: Tax gap series
            consistency_weight: Weight for consistency
            signal_agreement: Weight for signal agreement
            
        Returns:
            Discrepancy score series
        """
        # Calculate z-score of tax gap
        gap_zscore = (tax_gap - tax_gap.mean()) / tax_gap.std()
        
        # Apply weights
        weighted_score = gap_zscore * consistency_weight * signal_agreement
        
        # Apply sigmoid function
        discrepancy_score = 1 / (1 + np.exp(-weighted_score))
        
        return discrepancy_score
    
    def compute_confidence_intervals(self, expected_tax: pd.Series, 
                                  prediction_intervals: Optional[np.ndarray] = None,
                                  confidence_level: float = 0.95) -> Tuple[pd.Series, pd.Series]:
        """
        Compute confidence intervals for expected tax.
        
        Args:
            expected_tax: Expected tax series
            prediction_intervals: Optional prediction intervals from model
            confidence_level: Confidence level
            
        Returns:
            Tuple of (lower_bound, upper_bound)
        """
        if prediction_intervals is not None:
            # Use model prediction intervals
            margin = prediction_intervals * (expected_tax.std() / expected_tax.mean())
            lower_bound = expected_tax - margin
            upper_bound = expected_tax + margin
        else:
            # Use statistical confidence intervals
            alpha = 1 - confidence_level
            z_score = 1.96  # For 95% confidence
            margin = z_score * expected_tax.std()
            lower_bound = expected_tax - margin
            upper_bound = expected_tax + margin
        
        return lower_bound, upper_bound
    
    def _load_tax_rates(self) -> Dict[str, float]:
        """Load tax rates for different jurisdictions and sectors."""
        return {
            "US": {
                "corporate": 0.21,
                "technology": 0.21,
                "manufacturing": 0.21,
                "retail": 0.21,
                "default": 0.21
            },
            "EU": {
                "corporate": 0.25,
                "technology": 0.20,
                "manufacturing": 0.25,
                "retail": 0.25,
                "default": 0.25
            },
            "UK": {
                "corporate": 0.25,
                "technology": 0.19,
                "manufacturing": 0.25,
                "retail": 0.25,
                "default": 0.25
            }
        }
    
    def _load_deduction_rates(self) -> Dict[str, float]:
        """Load deduction rates for different sectors."""
        return {
            "technology": 0.15,  # R&D deductions
            "manufacturing": 0.20,  # Equipment depreciation
            "retail": 0.10,  # Standard deductions
            "services": 0.12,  # Professional services
            "default": 0.15
        }
    
    def _get_tax_rate(self, sector: Optional[str] = None) -> float:
        """Get tax rate for jurisdiction and sector."""
        jurisdiction_rates = self.tax_rates.get(self.jurisdiction, self.tax_rates["US"])
        
        if sector:
            return jurisdiction_rates.get(sector, jurisdiction_rates["default"])
        else:
            return jurisdiction_rates["default"]
    
    def _get_deduction_rate(self, sector: Optional[str] = None) -> float:
        """Get deduction rate for sector."""
        if sector:
            return self.deduction_rates.get(sector, self.deduction_rates["default"])
        else:
            return self.deduction_rates["default"]
    
    def _apply_sector_adjustments(self, expected_tax: pd.Series, sector: str) -> pd.Series:
        """Apply sector-specific tax adjustments."""
        adjustments = {
            "technology": 0.95,  # 5% reduction for R&D credits
            "manufacturing": 1.0,  # No adjustment
            "retail": 1.0,  # No adjustment
            "services": 0.98,  # 2% reduction for service credits
        }
        
        adjustment_factor = adjustments.get(sector, 1.0)
        return expected_tax * adjustment_factor

class DiscrepancyAnalysis:
    """Discrepancy analysis and scoring."""
    
    def __init__(self):
        self.discrepancy_threshold = config.discrepancy_threshold
        self.confidence_threshold = config.confidence_threshold
    
    def analyze_discrepancy(self, estimated_revenue: pd.Series,
                          expected_tax: pd.Series,
                          reported_tax: pd.Series,
                          confidence_scores: Optional[pd.Series] = None) -> Dict[str, Any]:
        """
        Analyze tax discrepancy and provide scoring.
        
        Args:
            estimated_revenue: Estimated revenue
            expected_tax: Expected tax
            reported_tax: Reported tax
            confidence_scores: Optional confidence scores
            
        Returns:
            Dictionary with discrepancy analysis
        """
        # Calculate tax gap
        tax_gap = expected_tax - reported_tax
        
        # Calculate discrepancy score
        discrepancy_score = self._calculate_discrepancy_score(tax_gap, expected_tax)
        
        # Determine confidence level
        confidence_level = self._determine_confidence_level(
            estimated_revenue, expected_tax, reported_tax, confidence_scores
        )
        
        # Flag potential under-reporting
        under_reporting_flag = self._flag_under_reporting(
            discrepancy_score, confidence_level
        )
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(
            discrepancy_score, confidence_level, tax_gap
        )
        
        return {
            "tax_gap": tax_gap,
            "discrepancy_score": discrepancy_score,
            "confidence_level": confidence_level,
            "under_reporting_flag": under_reporting_flag,
            "risk_score": risk_score,
            "analysis_summary": self._generate_analysis_summary(
                tax_gap, discrepancy_score, confidence_level, under_reporting_flag
            )
        }
    
    def _calculate_discrepancy_score(self, tax_gap: pd.Series, 
                                   expected_tax: pd.Series) -> pd.Series:
        """Calculate normalized discrepancy score."""
        # Normalize by expected tax to get percentage gap
        percentage_gap = tax_gap / expected_tax
        
        # Apply sigmoid function to get score between 0 and 1
        discrepancy_score = 1 / (1 + np.exp(-percentage_gap * 10))
        
        return discrepancy_score
    
    def _determine_confidence_level(self, estimated_revenue: pd.Series,
                                  expected_tax: pd.Series,
                                  reported_tax: pd.Series,
                                  confidence_scores: Optional[pd.Series] = None) -> pd.Series:
        """Determine confidence level for each prediction."""
        if confidence_scores is not None:
            # Use provided confidence scores
            return confidence_scores
        
        # Calculate confidence based on data quality indicators
        confidence = pd.Series(0.5, index=estimated_revenue.index)  # Default medium confidence
        
        # Higher confidence for larger companies (more data)
        revenue_quantiles = estimated_revenue.quantile([0.25, 0.75])
        large_companies = estimated_revenue > revenue_quantiles[0.75]
        confidence[large_companies] = 0.8
        
        # Lower confidence for very small companies
        small_companies = estimated_revenue < revenue_quantiles[0.25]
        confidence[small_companies] = 0.3
        
        # Higher confidence when expected and reported tax are close
        tax_ratio = reported_tax / expected_tax
        close_ratio = (tax_ratio > 0.8) & (tax_ratio < 1.2)
        confidence[close_ratio] = confidence[close_ratio] + 0.2
        
        # Cap confidence between 0 and 1
        confidence = confidence.clip(0, 1)
        
        return confidence
    
    def _flag_under_reporting(self, discrepancy_score: pd.Series,
                            confidence_level: pd.Series) -> pd.Series:
        """Flag potential under-reporting cases."""
        # Flag if discrepancy score is high AND confidence is high
        high_discrepancy = discrepancy_score > self.discrepancy_threshold
        high_confidence = confidence_level > self.confidence_threshold
        
        return high_discrepancy & high_confidence
    
    def _calculate_risk_score(self, discrepancy_score: pd.Series,
                            confidence_level: pd.Series,
                            tax_gap: pd.Series) -> pd.Series:
        """Calculate overall risk score."""
        # Combine discrepancy score and confidence level
        risk_score = discrepancy_score * confidence_level
        
        # Adjust for magnitude of tax gap
        normalized_gap = np.abs(tax_gap) / tax_gap.abs().max()
        risk_score = risk_score * (1 + normalized_gap)
        
        # Cap at 1.0
        return risk_score.clip(0, 1)
    
    def _generate_analysis_summary(self, tax_gap: pd.Series,
                                 discrepancy_score: pd.Series,
                                 confidence_level: pd.Series,
                                 under_reporting_flag: pd.Series) -> str:
        """Generate human-readable analysis summary."""
        total_cases = len(tax_gap)
        flagged_cases = under_reporting_flag.sum()
        avg_discrepancy = discrepancy_score.mean()
        avg_confidence = confidence_level.mean()
        
        summary = f"""
        Discrepancy Analysis Summary:
        - Total cases analyzed: {total_cases}
        - Cases flagged for under-reporting: {flagged_cases} ({flagged_cases/total_cases*100:.1f}%)
        - Average discrepancy score: {avg_discrepancy:.3f}
        - Average confidence level: {avg_confidence:.3f}
        - Risk assessment: {'HIGH' if flagged_cases/total_cases > 0.1 else 'MEDIUM' if flagged_cases/total_cases > 0.05 else 'LOW'}
        """
        
        return summary

class TaxRulesEngine:
    """Tax rules engine for different jurisdictions."""
    
    def __init__(self, jurisdiction: str = "US"):
        self.jurisdiction = jurisdiction
        self.rules = self._load_tax_rules()
    
    def _load_tax_rules(self) -> Dict[str, Any]:
        """Load tax rules for jurisdiction."""
        if self.jurisdiction == "US":
            return {
                "corporate_rate": 0.21,
                "deductions": {
                    "rd_credit": 0.20,
                    "equipment_depreciation": 0.10,
                    "standard_deduction": 0.15
                },
                "thresholds": {
                    "small_business": 1000000,
                    "large_business": 10000000
                }
            }
        elif self.jurisdiction == "EU":
            return {
                "corporate_rate": 0.25,
                "deductions": {
                    "rd_credit": 0.15,
                    "equipment_depreciation": 0.15,
                    "standard_deduction": 0.12
                },
                "thresholds": {
                    "small_business": 500000,
                    "large_business": 5000000
                }
            }
        else:
            # Default rules
            return {
                "corporate_rate": 0.25,
                "deductions": {
                    "rd_credit": 0.15,
                    "equipment_depreciation": 0.10,
                    "standard_deduction": 0.15
                },
                "thresholds": {
                    "small_business": 1000000,
                    "large_business": 10000000
                }
            }
    
    def apply_tax_rules(self, revenue: pd.Series, sector: str = None) -> Dict[str, pd.Series]:
        """Apply tax rules to calculate expected tax."""
        rules = self.rules
        
        # Determine business size
        business_size = self._determine_business_size(revenue)
        
        # Calculate deductions
        deductions = self._calculate_deductions(revenue, sector, business_size)
        
        # Calculate taxable income
        taxable_income = revenue - deductions
        
        # Apply tax rate
        tax_rate = rules["corporate_rate"]
        expected_tax = taxable_income * tax_rate
        
        return {
            "revenue": revenue,
            "deductions": deductions,
            "taxable_income": taxable_income,
            "expected_tax": expected_tax,
            "business_size": business_size
        }
    
    def _determine_business_size(self, revenue: pd.Series) -> pd.Series:
        """Determine business size category."""
        small_threshold = self.rules["thresholds"]["small_business"]
        large_threshold = self.rules["thresholds"]["large_business"]
        
        business_size = pd.Series("medium", index=revenue.index)
        business_size[revenue < small_threshold] = "small"
        business_size[revenue > large_threshold] = "large"
        
        return business_size
    
    def _calculate_deductions(self, revenue: pd.Series, sector: str, 
                            business_size: pd.Series) -> pd.Series:
        """Calculate applicable deductions."""
        rules = self.rules
        
        # Base deduction rate
        base_deduction_rate = rules["deductions"]["standard_deduction"]
        
        # Sector-specific adjustments
        if sector == "technology":
            base_deduction_rate += rules["deductions"]["rd_credit"]
        elif sector == "manufacturing":
            base_deduction_rate += rules["deductions"]["equipment_depreciation"]
        
        # Size-based adjustments
        size_adjustments = pd.Series(0, index=revenue.index)
        size_adjustments[business_size == "small"] = 0.05  # 5% additional deduction for small businesses
        size_adjustments[business_size == "large"] = -0.02  # 2% reduction for large businesses
        
        final_deduction_rate = base_deduction_rate + size_adjustments
        final_deduction_rate = final_deduction_rate.clip(0, 0.5)  # Cap at 50%
        
        return revenue * final_deduction_rate
