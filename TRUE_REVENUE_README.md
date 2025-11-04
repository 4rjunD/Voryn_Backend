# 🚀 VORYN TRUE REVENUE PIPELINE

A production-grade revenue estimation system for energy companies using curated public data sources with strict anti-leakage controls and physics-based priors.

## 🎯 **OVERVIEW**

The TRUE Revenue Pipeline provides accurate revenue estimation for energy companies by combining:
- **Machine Learning Models**: LightGBM, XGBoost, ElasticNet with stacking
- **Physics Priors**: Volume × Price × Netback formula with uncertainty weighting
- **Conformal Intervals**: Uncertainty quantification with guaranteed coverage
- **Anti-Leakage Controls**: Strict separation of features, constraints, and labels
- **17 Data Sources**: Comprehensive coverage of production, pricing, trade, and financial data

## 🏗️ **ARCHITECTURE**

### **Source Role Assignments**
- **FEATURE Sources**: OPEC, JODI, NUPRC, UN_COMTRADE, EIA, ICE, PLATTS, GHGRP, AISHUB
- **CONSTRAINT Sources**: EITI, FIRS (validation only)
- **LABEL Sources**: SEC_EDGAR (training only)
- **ID_QUALITY Sources**: LEI, UKCH, OpenSanctions, Alpha Vantage, Yahoo Finance

### **Anti-Leakage Rules**
- ✅ SEC revenue data may ONLY appear as labels
- ✅ Alpha Vantage/Yahoo Finance may NOT be used as predictive features
- ✅ Constraint data may NOT be used in feature matrix
- ✅ Hard fail if any leakage is detected

## 📁 **REPOSITORY STRUCTURE**

```
vorynbackend/
├── ingest_real/                 # Data ingestion module
│   ├── __init__.py
│   ├── config.py               # Source registry and roles
│   ├── roles.py                # Role definitions and validation
│   ├── provenance.py           # Data lineage tracking
│   ├── http_client.py          # HTTP client with rate limiting
│   ├── utils.py                # Data parsing and conversion
│   └── connectors/             # Data source connectors
│       ├── base.py
│       ├── eia.py              # EIA pricing data
│       ├── comtrade.py         # UN Comtrade trade data
│       ├── eiti.py             # EITI payment data
│       └── sec_edgar.py        # SEC financial filings
├── features/                   # Feature engineering
│   ├── allocation.py           # Company allocation logic
│   ├── engineering.py          # Feature engineering
│   └── manifest.py             # Feature registry
├── ml/                         # Machine learning
│   ├── models.py               # ML models and stacking
│   ├── prior.py                # Physics prior implementation
│   ├── conformal.py            # Conformal prediction intervals
│   ├── datasets.py             # Dataset builders
│   ├── train.py                # Training pipeline
│   └── predict.py              # Prediction pipeline
├── api/v1/                     # API endpoints
│   └── routes_true_revenue.py  # FastAPI routes
├── config/
│   └── feature_roles.yaml      # Feature role definitions
├── env_template.txt            # Environment configuration
└── TRUE_REVENUE_README.md      # This file
```

## 🚀 **QUICK START**

### **1. Installation**

```bash
# Clone repository
git clone <repository-url>
cd vorynbackend

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp env_template.txt .env
# Edit .env with your API keys
```

### **2. Configuration**

Edit `.env` file with your API keys:
```bash
EIA_API_KEY=your_eia_api_key_here
COMTRADE_API_KEY=your_comtrade_api_key_here
SEC_EMAIL=ops@voryn.ai
# ... other configurations
```

### **3. Run API Server**

```bash
# Start FastAPI server
uvicorn app:app --host 0.0.0.0 --port 8000

# API documentation available at:
# http://localhost:8000/docs
```

## 📊 **DATA SOURCES**

### **Feature Sources (9)**
| Source | Role | Purpose | Rate Limit |
|--------|------|---------|------------|
| OPEC | FEATURE | Oil production data | 2 req/sec |
| JODI | FEATURE | Supply/demand data | 1 req/sec |
| NUPRC | FEATURE | Nigerian production | 2 req/sec |
| UN_COMTRADE | FEATURE | Trade value data | 1 req/sec |
| EIA | FEATURE | Oil/gas pricing | 2 req/sec |
| ICE | FEATURE | Brent futures | 1 req/sec |
| PLATTS | FEATURE | Price assessments | 1 req/sec |
| GHGRP | FEATURE | Emissions data | 1 req/sec |
| AISHUB | FEATURE | Vessel tracking | 1 req/sec |

### **Constraint Sources (2)**
| Source | Role | Purpose | Rate Limit |
|--------|------|---------|------------|
| EITI | CONSTRAINT | Payment transparency | 2 req/sec |
| FIRS | CONSTRAINT | Tax data | 1 req/sec |

### **Label Sources (1)**
| Source | Role | Purpose | Rate Limit |
|--------|------|---------|------------|
| SEC_EDGAR | LABEL | Financial filings | 10 req/sec |

### **ID/Quality Sources (5)**
| Source | Role | Purpose | Rate Limit |
|--------|------|---------|------------|
| LEI | ID_QUALITY | Entity identification | 1.67 req/sec |
| UKCH | ID_QUALITY | Company data | 10 req/sec |
| OpenSanctions | ID_QUALITY | Compliance data | 2 req/sec |
| Alpha Vantage | ID_QUALITY | Market shocks | 5 req/min |
| Yahoo Finance | ID_QUALITY | Market shocks | 2 req/sec |

## 🔧 **API ENDPOINTS**

### **Training**
```http
POST /api/v1/ml/train
{
  "start_date": "2020-01-01",
  "end_date": "2023-12-31",
  "sectors": ["oil", "gas"],
  "countries": ["Nigeria", "Angola"],
  "validation_split": 0.2,
  "test_split": 0.1
}
```

### **Prediction**
```http
POST /api/v1/ml/predict/{company_id}
{
  "start_date": "2024-01-01",
  "end_date": "2024-12-31",
  "aggregation": "monthly",
  "include_intervals": true,
  "confidence_levels": [0.8, 0.9, 0.95]
}
```

### **Explanation**
```http
GET /api/v1/ml/explain/{company_id}?ym=2024-01
```

### **Health Check**
```http
GET /api/v1/health
```

## 🧮 **REVENUE CALCULATION**

### **Physics Prior Formula**
```
REAL_REVENUE = Σ(allocated_volume_i × realized_price_i × netback_factor_i)
```

Where:
- `allocated_volume_i`: Volume allocated to company i
- `realized_price_i`: Realized price for company i
- `netback_factor_i`: Netback factor (0.6-0.8) based on product/location

### **ML Stack Blending**
```
FINAL_REVENUE = w × ML_prediction + (1-w) × Physics_prior
```

Where:
```
w = σ_prior² / (σ_prior² + σ_ml²)
```

### **Conformal Intervals**
- 80%, 90%, 95% prediction intervals
- Guaranteed coverage on calibration data
- Uncertainty-aware blending

## 🛡️ **ANTI-LEAKAGE CONTROLS**

### **Strict Role Enforcement**
- **FEATURE**: Used only as predictive features
- **CONSTRAINT**: Used only for validation
- **LABEL**: Used only as ground truth
- **ID_QUALITY**: Used only for entity identification

### **Runtime Validation**
```python
# Hard fail if leakage detected
source_registry.check_feature_matrix_leakage(feature_columns)
```

### **Guardrails**
- SEC revenue data cannot appear in features
- Financial ratios cannot be used as features
- Constraint data cannot be used for prediction

## 📈 **FEATURE ENGINEERING**

### **Allocation Methods**
- **Weighted**: Based on company market share
- **Equal**: Equal allocation among companies
- **Market Share**: Based on historical market data

### **Feature Types**
- **Basic**: Volume, price, trade value
- **Rolling**: 1, 3, 6, 12-month statistics
- **Lag**: 1-12 month lags
- **Interaction**: Volume×Price, Trade×Price
- **Volatility**: Price volatility and stability
- **Seasonal**: Cyclical encodings
- **Confidence**: Weighted confidence scores

### **Feature Registry**
- 50+ engineered features
- Role-based validation
- Quality scoring
- Completeness tracking

## 🔬 **MACHINE LEARNING**

### **Model Stack**
- **Base Models**: LightGBM, XGBoost, ElasticNet
- **Stacking**: Linear meta-learner
- **Physics Prior**: Volume × Price × Netback
- **Blending**: Uncertainty-weighted combination

### **Training Pipeline**
- Temporal cross-validation
- No look-ahead bias
- Feature selection
- Hyperparameter tuning

### **Prediction Pipeline**
- Real-time inference
- Conformal intervals
- Constraint validation
- Explanation generation

## 📊 **MONITORING & OBSERVABILITY**

### **Metrics**
- Ingestion success/failure rates
- Model performance metrics
- Feature quality scores
- Prediction accuracy

### **Logging**
- Structured JSON logs
- Trace ID linking
- Error tracking
- Performance monitoring

### **Health Checks**
- Source availability
- Model status
- Feature quality
- System health

## 🧪 **TESTING**

### **Unit Tests**
```bash
# Run all tests
pytest tests/

# Run specific test categories
pytest tests/test_features/
pytest tests/test_ml/
pytest tests/test_api/
```

### **Integration Tests**
```bash
# Test data ingestion
pytest tests/test_integration/test_ingestion.py

# Test ML pipeline
pytest tests/test_integration/test_ml_pipeline.py
```

### **E2E Tests**
```bash
# Test complete pipeline
pytest tests/test_e2e/test_full_pipeline.py
```

## 🚀 **DEPLOYMENT**

### **Docker**
```bash
# Build image
docker build -t voryn-revenue .

# Run container
docker run -p 8000:8000 voryn-revenue
```

### **Kubernetes**
```bash
# Apply manifests
kubectl apply -f k8s/

# Check status
kubectl get pods -l app=voryn-revenue
```

### **Environment Variables**
See `env_template.txt` for complete configuration options.

## 📚 **DOCUMENTATION**

### **API Documentation**
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### **Code Documentation**
- Docstrings for all functions
- Type hints throughout
- Comprehensive README files

### **Architecture Diagrams**
- System architecture
- Data flow diagrams
- ML pipeline flow

## 🤝 **CONTRIBUTING**

### **Adding New Data Sources**
1. Create connector in `ingest_real/connectors/`
2. Add to source registry in `config.py`
3. Assign appropriate role
4. Add tests
5. Update documentation

### **Adding New Features**
1. Add to feature registry
2. Implement in `features/engineering.py`
3. Update role definitions
4. Add validation tests

### **Code Standards**
- PEP 8 compliance
- Type hints required
- Comprehensive tests
- Documentation updates

## 📄 **LICENSE**

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 **SUPPORT**

### **Issues**
- GitHub Issues for bug reports
- Feature requests welcome
- Documentation improvements

### **Contact**
- Email: ops@voryn.ai
- Documentation: [Link to docs]
- API Status: [Link to status page]

---

**🚀 The Voryn TRUE Revenue Pipeline provides production-grade revenue estimation with strict anti-leakage controls and comprehensive uncertainty quantification!**


