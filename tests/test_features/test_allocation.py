"""
Tests for Company Allocation Module

Tests the company allocation logic for volume and trade value distribution.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch

from features.allocation import CompanyAllocator, AllocationResult


class TestCompanyAllocator:
    """Test cases for CompanyAllocator."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.allocator = CompanyAllocator()
        self.companies = ["Shell", "ExxonMobil", "Chevron", "NNPC", "Seplat"]
    
    def test_set_company_weights(self):
        """Test setting company weights."""
        weights = {
            "Shell": 0.2,
            "ExxonMobil": 0.15,
            "Chevron": 0.1,
            "NNPC": 0.3,
            "Seplat": 0.05
        }
        
        self.allocator.set_company_weights(weights)
        assert self.allocator.company_weights == weights
    
    def test_allocate_production_volume_weighted(self):
        """Test weighted allocation of production volume."""
        # Set up weights
        weights = {
            "Shell": 0.2,
            "ExxonMobil": 0.15,
            "Chevron": 0.1,
            "NNPC": 0.3,
            "Seplat": 0.05
        }
        self.allocator.set_company_weights(weights)
        
        # Allocate 1,000,000 barrels
        national_volume = 1000000
        results = self.allocator.allocate_production_volume(
            national_volume, self.companies, method="weighted"
        )
        
        # Check results
        assert len(results) == len(self.companies)
        
        # Check Shell allocation (20%)
        shell_result = next(r for r in results if r.company_id == "Shell")
        assert shell_result.allocated_volume_bbl == 200000
        assert shell_result.allocation_method == "weighted"
        assert shell_result.allocation_confidence > 0.5
        
        # Check total allocation
        total_allocated = sum(r.allocated_volume_bbl for r in results)
        assert abs(total_allocated - national_volume) < 1e-6
    
    def test_allocate_production_volume_equal(self):
        """Test equal allocation of production volume."""
        national_volume = 1000000
        results = self.allocator.allocate_production_volume(
            national_volume, self.companies, method="equal"
        )
        
        # Check equal allocation
        per_company_volume = national_volume / len(self.companies)
        for result in results:
            assert result.allocated_volume_bbl == per_company_volume
            assert result.allocation_method == "equal"
            assert result.allocation_confidence == 0.5
    
    def test_allocate_production_volume_market_share(self):
        """Test market share allocation of production volume."""
        market_shares = {
            "Shell": 0.25,
            "ExxonMobil": 0.20,
            "Chevron": 0.15,
            "NNPC": 0.30,
            "Seplat": 0.10
        }
        
        national_volume = 1000000
        results = self.allocator.allocate_production_volume(
            national_volume, self.companies, method="market_share",
            market_shares=market_shares
        )
        
        # Check Shell allocation (25%)
        shell_result = next(r for r in results if r.company_id == "Shell")
        assert shell_result.allocated_volume_bbl == 250000
        assert shell_result.allocation_method == "market_share"
        
        # Check total allocation
        total_allocated = sum(r.allocated_volume_bbl for r in results)
        assert abs(total_allocated - national_volume) < 1e-6
    
    def test_allocate_trade_value(self):
        """Test allocation of trade value."""
        weights = {
            "Shell": 0.2,
            "ExxonMobil": 0.15,
            "Chevron": 0.1,
            "NNPC": 0.3,
            "Seplat": 0.05
        }
        self.allocator.set_company_weights(weights)
        
        national_trade_value = 1000000000  # 1 billion USD
        results = self.allocator.allocate_trade_value(
            national_trade_value, self.companies, method="weighted"
        )
        
        # Check Shell allocation (20%)
        shell_result = next(r for r in results if r.company_id == "Shell")
        assert shell_result.allocated_trade_value_usd == 200000000
        assert shell_result.allocation_method == "weighted"
        
        # Check total allocation
        total_allocated = sum(r.allocated_trade_value_usd for r in results)
        assert abs(total_allocated - national_trade_value) < 1e-6
    
    def test_calculate_price_realization(self):
        """Test price realization calculation."""
        benchmark_prices = {
            "wti": 75.0,
            "brent": 80.0,
            "bonny_light": 82.0,
            "dubai": 78.0
        }
        
        # Test Nigerian company
        price, confidence = self.allocator.calculate_price_realization(
            company_id="NNPC",
            benchmark_prices=benchmark_prices,
            company_location="Nigeria",
            product_type="crude"
        )
        
        # Should use Bonny Light price with premium
        assert price > 82.0  # Should be higher than base price
        assert confidence > 0.8  # High confidence for Nigerian crude
        
        # Test international company
        price_intl, confidence_intl = self.allocator.calculate_price_realization(
            company_id="Shell",
            benchmark_prices=benchmark_prices,
            company_location="International",
            product_type="crude"
        )
        
        # Should use Brent price
        assert price_intl >= 80.0
        assert confidence_intl > 0.7
    
    def test_calculate_activity_confidence(self):
        """Test activity confidence calculation."""
        confidence = self.allocator.calculate_activity_confidence(
            company_id="Shell",
            port_calls=50,
            vessel_tonnage=500000,
            ghg_emissions=10000
        )
        
        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.5  # Should be reasonable confidence
    
    def test_get_default_market_shares(self):
        """Test default market share calculation."""
        shares = self.allocator._get_default_market_shares(self.companies)
        
        assert len(shares) == len(self.companies)
        assert all(0 < share < 1 for share in shares.values())
        
        # Check that shares sum to approximately 1
        total_share = sum(shares.values())
        assert abs(total_share - 1.0) < 0.1
    
    def test_calculate_weight_confidence(self):
        """Test weight-based confidence calculation."""
        # High weight should have high confidence
        high_confidence = self.allocator._calculate_weight_confidence(0.3)
        assert high_confidence > 0.8
        
        # Low weight should have low confidence
        low_confidence = self.allocator._calculate_weight_confidence(0.02)
        assert low_confidence < 0.5
        
        # Medium weight should have medium confidence
        medium_confidence = self.allocator._calculate_weight_confidence(0.1)
        assert 0.5 < medium_confidence < 0.8
    
    def test_calculate_market_share_confidence(self):
        """Test market share-based confidence calculation."""
        # High market share should have high confidence
        high_confidence = self.allocator._calculate_market_share_confidence(0.4)
        assert high_confidence > 0.9
        
        # Low market share should have low confidence
        low_confidence = self.allocator._calculate_market_share_confidence(0.02)
        assert low_confidence < 0.5
        
        # Medium market share should have medium confidence
        medium_confidence = self.allocator._calculate_market_share_confidence(0.1)
        assert 0.5 < medium_confidence < 0.8
    
    def test_get_allocation_summary(self):
        """Test allocation summary generation."""
        # Perform some allocations
        self.allocator.allocate_production_volume(1000000, self.companies)
        self.allocator.allocate_trade_value(1000000000, self.companies)
        
        summary = self.allocator.get_allocation_summary()
        
        assert "total_allocations" in summary
        assert "companies_with_weights" in summary
        assert "allocation_methods_used" in summary
        assert "average_confidence" in summary
        
        assert summary["total_allocations"] > 0
        assert summary["average_confidence"] > 0
    
    def test_invalid_allocation_method(self):
        """Test error handling for invalid allocation method."""
        with pytest.raises(ValueError, match="Unknown allocation method"):
            self.allocator.allocate_production_volume(
                1000000, self.companies, method="invalid"
            )
    
    def test_empty_companies_list(self):
        """Test handling of empty companies list."""
        results = self.allocator.allocate_production_volume(1000000, [])
        assert len(results) == 0
    
    def test_zero_volume(self):
        """Test handling of zero volume."""
        results = self.allocator.allocate_production_volume(0, self.companies)
        
        for result in results:
            assert result.allocated_volume_bbl == 0
            assert result.allocation_confidence >= 0


class TestAllocationResult:
    """Test cases for AllocationResult dataclass."""
    
    def test_allocation_result_creation(self):
        """Test AllocationResult creation."""
        result = AllocationResult(
            company_id="Shell",
            allocated_volume_bbl=100000,
            allocated_trade_value_usd=50000000,
            allocation_confidence=0.8,
            price_confidence=0.9,
            trade_confidence=0.7,
            activity_confidence=0.6,
            allocation_method="weighted"
        )
        
        assert result.company_id == "Shell"
        assert result.allocated_volume_bbl == 100000
        assert result.allocated_trade_value_usd == 50000000
        assert result.allocation_confidence == 0.8
        assert result.allocation_method == "weighted"
        assert result.metadata is not None
    
    def test_allocation_result_metadata(self):
        """Test AllocationResult metadata handling."""
        result = AllocationResult(
            company_id="Shell",
            allocated_volume_bbl=100000,
            allocated_trade_value_usd=50000000,
            allocation_confidence=0.8,
            price_confidence=0.9,
            trade_confidence=0.7,
            activity_confidence=0.6,
            allocation_method="weighted",
            metadata={"weight": 0.2, "total_weight": 1.0}
        )
        
        assert result.metadata["weight"] == 0.2
        assert result.metadata["total_weight"] == 1.0


@pytest.fixture
def sample_companies():
    """Sample companies for testing."""
    return ["Shell", "ExxonMobil", "Chevron", "NNPC", "Seplat"]


@pytest.fixture
def sample_weights():
    """Sample company weights for testing."""
    return {
        "Shell": 0.2,
        "ExxonMobil": 0.15,
        "Chevron": 0.1,
        "NNPC": 0.3,
        "Seplat": 0.05
    }


def test_integration_allocation_workflow(sample_companies, sample_weights):
    """Test complete allocation workflow."""
    allocator = CompanyAllocator()
    allocator.set_company_weights(sample_weights)
    
    # Allocate production volume
    volume_results = allocator.allocate_production_volume(
        1000000, sample_companies, method="weighted"
    )
    
    # Allocate trade value
    trade_results = allocator.allocate_trade_value(
        1000000000, sample_companies, method="weighted"
    )
    
    # Verify results
    assert len(volume_results) == len(sample_companies)
    assert len(trade_results) == len(sample_companies)
    
    # Check that Shell gets 20% of both
    shell_volume = next(r for r in volume_results if r.company_id == "Shell")
    shell_trade = next(r for r in trade_results if r.company_id == "Shell")
    
    assert shell_volume.allocated_volume_bbl == 200000
    assert shell_trade.allocated_trade_value_usd == 200000000
    
    # Check summary
    summary = allocator.get_allocation_summary()
    assert summary["total_allocations"] == 10  # 5 companies × 2 allocations
    assert summary["companies_with_weights"] == 5


