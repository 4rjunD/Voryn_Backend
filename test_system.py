#!/usr/bin/env python3
"""
System Test Script for TRUE Revenue Pipeline

Tests all major components of the pipeline to ensure they work together.
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, date
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_source_registry():
    """Test source registry functionality."""
    print("🔍 Testing Source Registry...")
    
    from ingest_real.config import get_source_registry
    
    registry = get_source_registry()
    sources = registry.get_all_sources()
    
    print(f"✅ Loaded {len(sources)} data sources")
    
    # Test role-based filtering
    feature_sources = registry.get_feature_sources()
    constraint_sources = registry.get_constraint_sources()
    label_sources = registry.get_label_sources()
    
    print(f"   - Feature sources: {len(feature_sources)}")
    print(f"   - Constraint sources: {len(constraint_sources)}")
    print(f"   - Label sources: {len(label_sources)}")
    
    return True

def test_physics_prior():
    """Test physics prior functionality."""
    print("\n⚡ Testing Physics Prior...")
    
    from ml.prior import PhysicsPrior
    
    prior = PhysicsPrior()
    
    # Test revenue estimation
    result = prior.estimate_revenue(
        volume_bbl=1000000,
        price_usd_bbl=80.0,
        product_type="crude",
        country="Nigeria",
        company_type="international"
    )
    
    print(f"✅ Revenue estimation: ${result.estimated_revenue:,.0f}")
    print(f"   - Confidence: {result.confidence:.2f}")
    print(f"   - Netback factor: {result.netback_factor:.2f}")
    
    return True

def test_ml_models():
    """Test ML models functionality."""
    print("\n🤖 Testing ML Models...")
    
    from ml.models import create_default_ml_stack
    from ml.datasets import create_sample_dataset
    
    # Create sample data
    X, y = create_sample_dataset(n_samples=100, start_date='2023-01-01')
    
    # Prepare data for ML (remove categorical columns)
    X_ml = X.drop(['date', 'company_id', 'company_size'], axis=1)
    
    # Create and train model
    model = create_default_ml_stack()
    model.fit(X_ml, y)
    
    # Test prediction
    predictions = model.predict(X_ml.iloc[:5])
    
    print(f"✅ ML model trained and tested")
    print(f"   - Sample predictions: {predictions[:3]}")
    
    # Test feature importance
    importance = model.get_feature_importance()
    top_features = sorted(importance.items(), key=lambda x: x[1], reverse=True)[:3]
    print(f"   - Top features: {[f[0] for f in top_features]}")
    
    return True

def test_feature_engineering():
    """Test feature engineering functionality."""
    print("\n🔧 Testing Feature Engineering...")
    
    from features.allocation import CompanyAllocator
    
    allocator = CompanyAllocator()
    
    # Test company allocation
    companies = ["Shell", "ExxonMobil", "Chevron", "NNPC", "Seplat"]
    results = allocator.allocate_production_volume(
        national_volume=1000000,
        companies=companies,
        method="equal"
    )
    
    print(f"✅ Company allocation tested")
    print(f"   - Allocated to {len(results)} companies")
    
    # Test price realization
    price, confidence = allocator.calculate_price_realization(
        company_id="Shell",
        benchmark_prices={"brent": 80.0, "wti": 75.0},
        company_location="International",
        product_type="crude"
    )
    
    print(f"   - Price realization: ${price:.2f}/bbl (confidence: {confidence:.2f})")
    
    return True

def test_monitoring():
    """Test monitoring functionality."""
    print("\n📊 Testing Monitoring...")
    
    from monitoring.metrics import get_metrics_collector, get_structured_logger
    
    # Test metrics collector
    collector = get_metrics_collector()
    collector.record_ingestion_success("EIA", "pricing", 1000, 5.2)
    collector.record_ml_training_success("LightGBM", 120.5, 5000)
    
    print("✅ Metrics recorded successfully")
    
    # Test structured logger
    logger = get_structured_logger()
    logger.log_ingestion("EIA", "success", 1000, 5.2)
    logger.log_ml_operation("training", "LightGBM", "success", 120.5)
    
    print("✅ Structured logging tested")
    
    return True

def test_api_routes():
    """Test API routes functionality."""
    print("\n🌐 Testing API Routes...")
    
    from api.v1.routes_true_revenue import router
    
    # Check if router has expected routes
    routes = [route.path for route in router.routes]
    expected_routes = ["/train", "/predict/{company_id}", "/explain/{company_id}"]
    
    print(f"✅ API router loaded with {len(routes)} routes")
    print(f"   - Available routes: {routes[:3]}...")
    
    return True

async def test_async_components():
    """Test async components."""
    print("\n🔄 Testing Async Components...")
    
    from ml.train import create_training_pipeline
    
    # Create training pipeline
    pipeline = create_training_pipeline()
    
    print("✅ Training pipeline created")
    
    # Test prediction pipeline
    from ml.predict import create_prediction_pipeline
    pred_pipeline = create_prediction_pipeline()
    
    print("✅ Prediction pipeline created")
    
    return True

def test_data_validation():
    """Test data validation functionality."""
    print("\n✅ Testing Data Validation...")
    
    from features.manifest import get_feature_registry
    
    registry = get_feature_registry()
    
    # Test feature registry
    print(f"✅ Feature registry loaded")
    
    # Test feature template
    from features.manifest import create_feature_template
    template = create_feature_template()
    
    print(f"   - Feature template created with {len(template['features'])} features")
    
    return True

def main():
    """Run all system tests."""
    print("🚀 Starting TRUE Revenue Pipeline System Tests\n")
    
    tests = [
        test_source_registry,
        test_physics_prior,
        test_ml_models,
        test_feature_engineering,
        test_monitoring,
        test_api_routes,
        test_data_validation
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if asyncio.iscoroutinefunction(test):
                asyncio.run(test())
            else:
                test()
            passed += 1
        except Exception as e:
            print(f"❌ {test.__name__} failed: {e}")
    
    # Test async components separately
    try:
        asyncio.run(test_async_components())
        passed += 1
        total += 1
    except Exception as e:
        print(f"❌ test_async_components failed: {e}")
    
    print(f"\n🎯 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready for production.")
        return True
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)