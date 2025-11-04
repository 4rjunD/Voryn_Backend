"""
Tests for Physics Prior Module

Tests the physics-based revenue estimation using volume × price × netback formula.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch

from ml.prior import PhysicsPrior, PhysicsPriorResult


class TestPhysicsPrior:
    """Test cases for PhysicsPrior."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.prior = PhysicsPrior()
    
    def test_estimate_revenue_basic(self):
        """Test basic revenue estimation."""
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            product_type="crude",
            country="Nigeria",
            company_type="international"
        )
        
        assert isinstance(result, PhysicsPriorResult)
        assert result.estimated_revenue > 0
        assert 0.0 <= result.confidence <= 1.0
        assert result.uncertainty > 0
        assert result.netback_factor > 0
        assert "volume_bbl" in result.components
        assert "price_usd_bbl" in result.components
        assert "netback_factor" in result.components
    
    def test_estimate_revenue_nigerian_crude(self):
        """Test revenue estimation for Nigerian crude."""
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            product_type="crude",
            country="Nigeria",
            company_type="international"
        )
        
        # Should use Nigerian crude netback factor (75%)
        expected_revenue = 1000000 * 80.0 * 0.75
        assert abs(result.estimated_revenue - expected_revenue) < 1e-6
        assert result.netback_factor == 0.75
    
    def test_estimate_revenue_angolan_crude(self):
        """Test revenue estimation for Angolan crude."""
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            product_type="crude",
            country="Angola",
            company_type="international"
        )
        
        # Should use Angolan crude netback factor (72%)
        expected_revenue = 1000000 * 80.0 * 0.72
        assert abs(result.estimated_revenue - expected_revenue) < 1e-6
        assert result.netback_factor == 0.72
    
    def test_estimate_revenue_refined_products(self):
        """Test revenue estimation for refined products."""
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            product_type="refined",
            country="Nigeria",
            company_type="international"
        )
        
        # Should use refined products netback factor (85%) with 10% margin
        expected_base = 1000000 * 80.0 * 0.85
        expected_revenue = expected_base * 1.1  # 10% margin
        assert abs(result.estimated_revenue - expected_revenue) < 1e-6
    
    def test_estimate_revenue_natural_gas(self):
        """Test revenue estimation for natural gas."""
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=3.0,  # Natural gas price
            product_type="natural_gas",
            country="Nigeria",
            company_type="international"
        )
        
        # Should use natural gas netback factor (60%)
        expected_revenue = 1000000 * 3.0 * 0.60
        assert abs(result.estimated_revenue - expected_revenue) < 1e-6
        assert result.netback_factor == 0.60
    
    def test_estimate_revenue_with_confidence(self):
        """Test revenue estimation with confidence scores."""
        confidence_scores = {
            "volume_confidence": 0.9,
            "price_confidence": 0.8,
            "allocation_confidence": 0.7
        }
        
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            product_type="crude",
            country="Nigeria",
            company_type="international",
            confidence_scores=confidence_scores
        )
        
        # Should have higher confidence due to good input scores
        assert result.confidence > 0.7
        assert result.uncertainty < 1000000  # Should be reasonable
    
    def test_estimate_revenue_batch(self):
        """Test batch revenue estimation."""
        import pandas as pd
        
        data = pd.DataFrame({
            'allocated_volume_bbl': [1000000, 500000, 2000000],
            'realized_price_usd_bbl': [80.0, 75.0, 85.0],
            'product_type': ['crude', 'crude', 'refined'],
            'country': ['Nigeria', 'Angola', 'Nigeria'],
            'company_type': ['international', 'international', 'national']
        })
        
        results = self.prior.estimate_revenue_batch(data)
        
        assert len(results) == 3
        assert all(isinstance(r, PhysicsPriorResult) for r in results)
        assert all(r.estimated_revenue > 0 for r in results)
    
    def test_get_netback_key(self):
        """Test netback key generation."""
        # Test Nigerian crude
        key = self.prior._get_netback_key("crude", "Nigeria", "international")
        assert key == "crude_nigeria"
        
        # Test Angolan crude
        key = self.prior._get_netback_key("crude", "Angola", "international")
        assert key == "crude_angola"
        
        # Test refined products
        key = self.prior._get_netback_key("refined", "Nigeria", "international")
        assert key == "refined_gasoline"
        
        # Test natural gas
        key = self.prior._get_netback_key("natural_gas", "Nigeria", "international")
        assert key == "natural_gas_nigeria"
        
        # Test unknown product
        key = self.prior._get_netback_key("unknown", "Unknown", "international")
        assert key == "crude_international"
    
    def test_calculate_confidence(self):
        """Test confidence calculation."""
        # Test with good confidence scores
        confidence_scores = {
            "volume_confidence": 0.9,
            "price_confidence": 0.8,
            "allocation_confidence": 0.7
        }
        
        confidence = self.prior._calculate_confidence(confidence_scores)
        assert 0.7 < confidence < 0.9
        
        # Test with no confidence scores
        confidence = self.prior._calculate_confidence(None)
        assert confidence == 0.5
        
        # Test with empty confidence scores
        confidence = self.prior._calculate_confidence({})
        assert confidence == 0.5
    
    def test_calculate_uncertainty(self):
        """Test uncertainty calculation."""
        uncertainty = self.prior._calculate_uncertainty(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            netback_factor=0.75,
            confidence=0.8
        )
        
        assert uncertainty > 0
        assert uncertainty < 10000000  # Should be reasonable
        
        # Higher confidence should lead to lower uncertainty
        high_confidence_uncertainty = self.prior._calculate_uncertainty(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            netback_factor=0.75,
            confidence=0.9
        )
        
        low_confidence_uncertainty = self.prior._calculate_uncertainty(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            netback_factor=0.75,
            confidence=0.5
        )
        
        assert high_confidence_uncertainty < low_confidence_uncertainty
    
    def test_validate_physics_constraints(self):
        """Test physics constraint validation."""
        # Test valid revenue
        violations = self.prior.validate_physics_constraints(
            estimated_revenue=60000000,  # 60M USD
            volume_bbl=1000000,
            price_usd_bbl=80.0
        )
        assert len(violations) == 0
        
        # Test revenue too low (below 30% of gross)
        violations = self.prior.validate_physics_constraints(
            estimated_revenue=20000000,  # 20M USD (25% of gross)
            volume_bbl=1000000,
            price_usd_bbl=80.0
        )
        assert len(violations) > 0
        assert any("below minimum" in v for v in violations)
        
        # Test revenue too high (above 100% of gross)
        violations = self.prior.validate_physics_constraints(
            estimated_revenue=90000000,  # 90M USD (112.5% of gross)
            volume_bbl=1000000,
            price_usd_bbl=80.0
        )
        assert len(violations) > 0
        assert any("above maximum" in v for v in violations)
        
        # Test negative revenue
        violations = self.prior.validate_physics_constraints(
            estimated_revenue=-1000000,
            volume_bbl=1000000,
            price_usd_bbl=80.0
        )
        assert len(violations) > 0
        assert any("negative" in v for v in violations)
    
    def test_update_netback_factor(self):
        """Test netback factor updates."""
        # Update Nigerian crude netback factor
        self.prior.update_netback_factor("crude", "Nigeria", "international", 0.80)
        
        # Verify update
        assert self.prior.netback_factors["crude_nigeria"] == 0.80
        
        # Test that it affects revenue calculation
        result = self.prior.estimate_revenue(
            volume_bbl=1000000,
            price_usd_bbl=80.0,
            product_type="crude",
            country="Nigeria",
            company_type="international"
        )
        
        expected_revenue = 1000000 * 80.0 * 0.80
        assert abs(result.estimated_revenue - expected_revenue) < 1e-6
    
    def test_get_netback_factors(self):
        """Test getting all netback factors."""
        factors = self.prior.get_netback_factors()
        
        assert isinstance(factors, dict)
        assert len(factors) > 0
        assert all(0 < factor < 1 for factor in factors.values())
        assert "crude_nigeria" in factors
        assert "crude_angola" in factors
        assert "refined_gasoline" in factors
    
    def test_get_prior_summary(self):
        """Test prior summary generation."""
        # Perform some estimations
        self.prior.estimate_revenue(1000000, 80.0, "crude", "Nigeria", "international")
        self.prior.estimate_revenue(500000, 75.0, "crude", "Angola", "international")
        self.prior.estimate_revenue(2000000, 85.0, "refined", "Nigeria", "national")
        
        summary = self.prior.get_prior_summary()
        
        assert "total_estimates" in summary
        assert "revenue_stats" in summary
        assert "confidence_stats" in summary
        assert "uncertainty_stats" in summary
        assert "netback_factors" in summary
        
        assert summary["total_estimates"] == 3
        assert summary["revenue_stats"]["mean"] > 0
        assert summary["confidence_stats"]["mean"] > 0
        assert summary["uncertainty_stats"]["mean"] > 0


class TestPhysicsPriorResult:
    """Test cases for PhysicsPriorResult dataclass."""
    
    def test_physics_prior_result_creation(self):
        """Test PhysicsPriorResult creation."""
        result = PhysicsPriorResult(
            estimated_revenue=60000000,
            confidence=0.8,
            components={
                "volume_bbl": 1000000,
                "price_usd_bbl": 80.0,
                "netback_factor": 0.75
            },
            uncertainty=5000000,
            netback_factor=0.75
        )
        
        assert result.estimated_revenue == 60000000
        assert result.confidence == 0.8
        assert result.uncertainty == 5000000
        assert result.netback_factor == 0.75
        assert result.components["volume_bbl"] == 1000000
        assert result.metadata is not None
    
    def test_physics_prior_result_metadata(self):
        """Test PhysicsPriorResult metadata handling."""
        result = PhysicsPriorResult(
            estimated_revenue=60000000,
            confidence=0.8,
            components={},
            uncertainty=5000000,
            netback_factor=0.75,
            metadata={"product_type": "crude", "country": "Nigeria"}
        )
        
        assert result.metadata["product_type"] == "crude"
        assert result.metadata["country"] == "Nigeria"


@pytest.fixture
def sample_confidence_scores():
    """Sample confidence scores for testing."""
    return {
        "volume_confidence": 0.9,
        "price_confidence": 0.8,
        "allocation_confidence": 0.7
    }


def test_integration_physics_prior_workflow(sample_confidence_scores):
    """Test complete physics prior workflow."""
    prior = PhysicsPrior()
    
    # Estimate revenue for different scenarios
    scenarios = [
        (1000000, 80.0, "crude", "Nigeria", "international"),
        (500000, 75.0, "crude", "Angola", "international"),
        (2000000, 85.0, "refined", "Nigeria", "national"),
        (1000000, 3.0, "natural_gas", "Nigeria", "international")
    ]
    
    results = []
    for volume, price, product, country, company_type in scenarios:
        result = prior.estimate_revenue(
            volume_bbl=volume,
            price_usd_bbl=price,
            product_type=product,
            country=country,
            company_type=company_type,
            confidence_scores=sample_confidence_scores
        )
        results.append(result)
    
    # Verify all results are valid
    assert len(results) == 4
    assert all(r.estimated_revenue > 0 for r in results)
    assert all(0 <= r.confidence <= 1 for r in results)
    assert all(r.uncertainty > 0 for r in results)
    
    # Check that different products have different netback factors
    netback_factors = [r.netback_factor for r in results]
    assert len(set(netback_factors)) > 1  # Should have different factors
    
    # Test summary
    summary = prior.get_prior_summary()
    assert summary["total_estimates"] == 4
    assert summary["revenue_stats"]["mean"] > 0


