# 🏗️ Voryn Backend Architecture - Detailed Explanation

## 📋 **Table of Contents**

1. [Overview](#overview)
2. [Architecture Layers](#architecture-layers)
3. [Core Components](#core-components)
4. [Data Flow](#data-flow)
5. [API Endpoints](#api-endpoints)
6. [Key Modules](#key-modules)
7. [Component Interactions](#component-interactions)
8. [Technology Stack](#technology-stack)

---

## 🎯 **Overview**

The Voryn backend is a **production-grade FastAPI application** that:
- Estimates revenue for oil & gas companies using physics-based models
- Detects tax under-reporting by comparing estimated vs reported revenue
- Ingests data from 17+ public data sources
- Provides RESTful API endpoints for frontend integration
- Uses machine learning models with strict anti-leakage controls

**Main Entry Point:** `app_mvp_fixed.py` (Production MVP application)

---

## 🏛️ **Architecture Layers**

```
┌─────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ FastAPI App  │  │  API Router  │  │  Frontend    │       │
│  │ (app_mvp)    │  │  (api/router)│  │  (Static)    │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    BUSINESS LOGIC LAYER                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │Voryn Agent   │  │Physics Prior │  │ Feature Eng. │       │
│  │(Orchestrator)│  │  (Revenue)   │  │  (Features)  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ ML Models    │  │Tax Compute   │  │  Allocation  │       │
│  │ (LightGBM,   │  │  (Tax Calc)  │  │  (Volume)    │       │
│  │  XGBoost)    │  │              │  │              │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    DATA LAYER                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │Data Ingestion│  │   Connectors │  │  Real Data   │       │
│  │ (ingest_real)│  │  (17 Sources)│  │  (company_   │       │
│  │              │  │              │  │  real_data)  │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ HTTP Client  │  │ Provenance   │  │  Mappers     │       │
│  │ (Rate Limit) │  │  (Tracking)  │  │  (Normalize) │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔧 **Core Components**

### **1. FastAPI Application (`app_mvp_fixed.py`)**

**Purpose:** Main application server and request handler

**Key Features:**
- FastAPI framework with automatic OpenAPI documentation
- CORS middleware for frontend integration
- Static file serving for frontend assets
- Background task processing for async analysis
- In-memory storage for analysis results
- Graceful fallbacks for missing components

**Structure:**
```python
# Application Initialization
app = FastAPI(
    title="Voryn Under-Reporting Detection System",
    version="2.0.0",
    lifespan=lifespan  # Startup/shutdown handlers
)

# Middleware
app.add_middleware(CORSMiddleware, ...)

# Endpoints
@app.post("/analyze")      # Start analysis
@app.get("/analysis/{id}") # Get results
@app.get("/data/real")     # Get real company data
@app.get("/metrics/{id}")  # Get company metrics
```

**Lifecycle:**
1. **Startup:** Initialize components (source registry, physics prior, metrics)
2. **Runtime:** Handle HTTP requests, process background tasks
3. **Shutdown:** Clean up resources (if needed)

---

### **2. TRUE Revenue Pipeline Components**

#### **A. Source Registry (`ingest_real/config.py`)**

**Purpose:** Manages all data sources with strict role assignments

**Key Features:**
- **17 Data Sources** categorized by role:
  - **FEATURE Sources:** OPEC, JODI, NUPRC, UN_COMTRADE, EIA, ICE, PLATTS, GHGRP, AISHUB
  - **CONSTRAINT Sources:** EITI, FIRS (for validation only)
  - **LABEL Sources:** SEC_EDGAR (for training only)
  - **ID_QUALITY Sources:** LEI, UKCH, OpenSanctions, Alpha Vantage, Yahoo Finance
- **Anti-Leakage Rules:** Prevents using sensitive data (e.g., SEC revenue) as features
- **API Key Management:** Checks environment variables for API keys
- **Rate Limiting:** Configures request rate limits per source

**Example:**
```python
source_registry = get_source_registry()
sources = source_registry.get_all_sources()
feature_sources = source_registry.get_feature_sources()
```

#### **B. Physics Prior (`ml/prior.py`)**

**Purpose:** Estimates revenue using physics-based formula

**Formula:**
```
Revenue = Volume × Price × Netback Factor
```

**Key Features:**
- **Netback Factors:** Different factors by country/product
  - Nigeria: 75%
  - International: 80%
  - Angola: 72%
- **Confidence Calculation:** Based on input data quality
- **Uncertainty Quantification:** Estimates prediction uncertainty
- **Component Breakdown:** Returns detailed calculation components

**Usage:**
```python
physics_prior = PhysicsPrior()
result = physics_prior.estimate_revenue(
    volume_bbl=1_118_725_000,
    price_usd_bbl=72.5,
    product_type="crude",
    country="Nigeria",
    company_type="international"
)
# Returns: estimated_revenue, confidence, uncertainty, components
```

#### **C. Company Allocator (`features/allocation.py`)**

**Purpose:** Allocates national production volumes to individual companies

**Key Features:**
- Allocates production based on company shares
- Calculates confidence scores for allocations
- Handles regional data (Nigeria, Angola, etc.)

#### **D. Metrics & Logging (`monitoring/metrics.py`)**

**Purpose:** Observability and monitoring

**Key Features:**
- Prometheus metrics export
- Structured JSON logging
- Performance tracking
- Error monitoring

---

### **3. Data Ingestion System (`ingest_real/`)**

#### **A. HTTP Client (`ingest_real/http_client.py`)**

**Purpose:** Robust HTTP requests with rate limiting and retry logic

**Features:**
- **Token Bucket Rate Limiting:** Prevents API throttling
- **Retry with Exponential Backoff:** Handles temporary failures
- **Request Headers Management:** SEC EDGAR requires User-Agent with email
- **Timeout Handling:** Configurable timeouts per source

#### **B. Connectors (`ingest_real/connectors/`)**

**Purpose:** Source-specific data fetching and normalization

**Connectors Available:**
- `opec.py` - OPEC production data
- `jodi.py` - JODI supply/demand data
- `eia.py` - EIA pricing data
- `comtrade.py` - UN Comtrade trade flows
- `sec_edgar.py` - SEC EDGAR financial filings
- `companies_house.py` - UK Companies House data
- `eiti.py` - EITI payment disclosures
- And 10 more...

**Pattern:**
Each connector:
1. Inherits from `BaseConnector`
2. Implements `fetch_data()` - gets raw data from API
3. Implements `normalize_data()` - converts to standard format
4. Creates provenance records for audit trail

#### **C. Mappers (`ingest_real/mappers/`)**

**Purpose:** Normalize data from different sources to common schemas

**Mappers:**
- `production_data.py` - Production volume data
- `trade_data.py` - Trade flow data
- `tax_data.py` - Tax payment data
- `external_data.py` - External indicators
- `company_data.py` - Company identification

**Normalizers:**
- `currency.py` - Currency conversion
- `units.py` - Unit standardization (barrels, cubic meters, etc.)
- `time_alignment.py` - Temporal alignment
- `entity_resolution.py` - Company name matching

#### **D. Provenance (`ingest_real/provenance/`)**

**Purpose:** Track data lineage and origin

**Features:**
- Records source URL, timestamp, confidence
- Tracks data transformations
- Maintains audit trail
- Stores metadata (units, currency, etc.)

---

### **4. Real Company Data (`data/company_real_data.py`)**

**Purpose:** Hardcoded real data for known companies (Chevron, Shell, ExxonMobil)

**Structure:**
```python
CHEVRON_DATA = {
    "2023": {
        "production_bbl_annual": 1_118_725_000,
        "price_realized_usd_bbl": 72.5,
        "revenue_usd": 200_949_000_000,
        "data_source": "SEC EDGAR 10-K Filing 2023"
    },
    "regions": {
        "nigeria": {
            "production_bbl_annual": 127_750_000,
            "percentage_of_total": 11.4
        }
    }
}
```

**Functions:**
- `get_company_data(company_name, year)` - Get company data
- `get_company_production_data(company_name, year, region)` - Get production data

---

### **5. Machine Learning Stack (`ml/`)**

#### **A. Models (`ml/models.py`)**

**Purpose:** ML model definitions and stacking

**Models:**
- **LightGBM:** Gradient boosting for regression
- **XGBoost:** Gradient boosting with regularization
- **ElasticNet:** Linear model with L1/L2 regularization
- **Stacking Meta-Learner:** Combines base models

#### **B. Training (`ml/train.py`)**

**Purpose:** Train ML models on historical data

**Features:**
- Temporal cross-validation (time-series splits)
- Feature selection
- Hyperparameter tuning
- Model persistence

#### **C. Prediction (`ml/predict.py`)**

**Purpose:** Generate revenue predictions

**Features:**
- Point predictions
- Uncertainty quantification
- Feature importance
- Explainability

#### **D. Conformal Prediction (`ml/conformal.py`)**

**Purpose:** Generate prediction intervals with guaranteed coverage

**Features:**
- 90% confidence intervals
- Calibrated uncertainty
- Coverage guarantees

#### **E. Datasets (`ml/datasets.py`)**

**Purpose:** Dataset creation and temporal splitting

**Features:**
- Builds training datasets from ingested data
- Time-series splits (no future leakage)
- Feature matrix creation
- Label extraction (from SEC EDGAR)

---

### **6. Feature Engineering (`features/`)**

#### **A. Engineering (`features/engineering.py`)**

**Purpose:** Create predictive features

**Features Created:**
- Rolling statistics (7-day, 30-day averages)
- Lag features (previous periods)
- Interaction features (price × volume)
- Seasonal indicators
- Company-specific features

#### **B. Manifest (`features/manifest.py`)**

**Purpose:** Feature registry and completeness tracking

**Features:**
- Feature definitions
- Completeness reports
- Confidence scoring
- Required vs optional features

---

### **7. API Router (`api/router.py`)**

**Purpose:** Organized API endpoints

**Endpoints:**
- `/api/v1/health` - Health check
- `/api/v1/sources` - Data sources status
- `/api/v1/ml/predict/{company_id}` - Revenue prediction
- `/api/v1/ml/explain/{company_id}` - Prediction explanation

**Benefits:**
- Clean separation of concerns
- Versioning support (`/api/v1`)
- Reusable router pattern

---

### **8. Voryn Agent (`voryn_agent.py`)**

**Purpose:** Orchestrates the entire analysis pipeline

**Pipeline Steps:**
1. **Data Ingestion** - Load files/API data
2. **Data Cleaning** - Standardize, validate
3. **Entity Resolution** - Match companies across sources
4. **Feature Engineering** - Create predictive features
5. **Model Training** - Train ML models (if needed)
6. **Revenue Prediction** - Estimate revenue
7. **Tax Computation** - Calculate expected tax
8. **Discrepancy Analysis** - Compare estimated vs reported
9. **Reporting** - Generate reports

**Note:** The MVP uses physics prior directly instead of full agent pipeline.

---

## 📊 **Data Flow**

### **Request Flow:**

```
1. Frontend Request
   └─► POST /analyze
       └─► app_mvp_fixed.py
           └─► run_analysis_with_true_revenue() [Background Task]
               │
               ├─► get_company_data() - Get real SEC data
               │   └─► data/company_real_data.py
               │
               ├─► physics_prior.estimate_revenue()
               │   └─► ml/prior.py
               │       └─► Returns: revenue, confidence, uncertainty
               │
               ├─► Calculate tax metrics
               │   └─► expected_tax = revenue × 0.25
               │   └─► tax_gap = expected_tax - reported_tax
               │
               └─► Store results
                   └─► analysis_storage[analysis_id]
```

### **Data Ingestion Flow:**

```
1. Connector.fetch_data()
   └─► HTTP Client makes request
       └─► Rate limiter checks quota
       └─► Retry logic on failure
       └─► Returns raw API response
   
2. Connector.normalize_data()
   └─► Parse raw response
   └─► Convert to standard format
   └─► Apply units/currency conversion
   └─► Returns normalized data
   
3. Create Provenance Record
   └─► Record source URL, timestamp
   └─► Store confidence score
   └─► Track data transformations
   
4. Store in Database (optional)
   └─► Save to SQLite/PostgreSQL
   └─► Link to provenance record
```

---

## 🌐 **API Endpoints**

### **Main Endpoints (`app_mvp_fixed.py`):**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Serve frontend HTML |
| `/analyze` | POST | Start company analysis |
| `/analysis/{id}` | GET | Get analysis results |
| `/data/real` | GET | Get real company data |
| `/metrics/{id}` | GET | Get company metrics |
| `/health` | GET | Health check |
| `/analyses` | GET | List all analyses |

### **API v1 Endpoints (`api/router.py`):**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/v1/health` | GET | API health check |
| `/api/v1/sources` | GET | Data sources status |
| `/api/v1/ml/predict/{company_id}` | POST | Predict revenue |
| `/api/v1/ml/explain/{company_id}` | GET | Explain prediction |

### **Request/Response Examples:**

**POST /analyze:**
```json
{
  "company_list": ["Chevron", "Shell"],
  "time_window": ["2023-01-01", "2023-12-31"],
  "sector": "Oil & Gas",
  "currency": "USD",
  "jurisdiction": "US",
  "tax_rules_version": "2024"
}

Response:
{
  "analysis_id": "uuid-here",
  "status": "running",
  "message": "Analysis started successfully"
}
```

**GET /data/real:**
```json
Response:
{
  "data": [
    {
      "identifier": "CVX",
      "name": "Chevron Corporation",
      "estimated_revenue": 64886050000,
      "volume_bbl_used": 1118725000,
      "price_usd_bbl_used": 72.5,
      "data_source_info": "Real data (SEC EDGAR 10-K Filing 2023, 2023)"
    }
  ],
  "count": 1
}
```

---

## 📁 **Key Modules**

### **Directory Structure:**

```
vorynbackend/
├── app_mvp_fixed.py          # Main FastAPI application
├── api/
│   ├── router.py             # API router with v1 endpoints
│   └── v1/
│       └── routes_true_revenue.py  # TRUE Revenue endpoints
├── ingest_real/              # Data ingestion system
│   ├── config.py             # Source registry
│   ├── roles.py              # Source roles (FEATURE, LABEL, etc.)
│   ├── http_client.py        # HTTP client with rate limiting
│   ├── connectors/           # Data source connectors
│   │   ├── base.py           # Base connector class
│   │   ├── sec_edgar.py      # SEC EDGAR connector
│   │   ├── comtrade.py       # UN Comtrade connector
│   │   └── ...               # 15 more connectors
│   ├── mappers/              # Data normalization
│   ├── normalizers/          # Unit/currency conversion
│   └── provenance/           # Data lineage tracking
├── ml/                       # Machine learning
│   ├── prior.py              # Physics prior (revenue calculation)
│   ├── models.py             # ML model definitions
│   ├── train.py              # Training pipeline
│   ├── predict.py            # Prediction pipeline
│   ├── conformal.py          # Conformal prediction intervals
│   └── datasets.py           # Dataset creation
├── features/                 # Feature engineering
│   ├── allocation.py         # Volume allocation to companies
│   ├── engineering.py        # Feature creation
│   └── manifest.py           # Feature registry
├── data/
│   └── company_real_data.py  # Real company data (Chevron, Shell, etc.)
├── monitoring/
│   └── metrics.py            # Prometheus metrics, logging
└── config.py                 # Application configuration
```

---

## 🔄 **Component Interactions**

### **Analysis Request Flow:**

```
┌─────────────┐
│  Frontend   │
│  (Browser)  │
└──────┬──────┘
       │ POST /analyze
       ▼
┌──────────────────┐
│ app_mvp_fixed.py │
│  FastAPI App     │
└──────┬───────────┘
       │
       ├─► Create analysis_id (UUID)
       ├─► Store in analysis_storage
       └─► Add background task
           │
           ▼
┌──────────────────────────┐
│ run_analysis_with_true_  │
│ revenue() [Background]   │
└──────┬───────────────────┘
       │
       ├─► For each company:
       │   │
       │   ├─► get_company_data()
       │   │   └─► data/company_real_data.py
       │   │       └─► Returns: volume, price, year
       │   │
       │   ├─► physics_prior.estimate_revenue()
       │   │   └─► ml/prior.py
       │   │       └─► Formula: volume × price × netback
       │   │       └─► Returns: revenue, confidence, uncertainty
       │   │
       │   ├─► Calculate tax metrics
       │   │   └─► expected_tax = revenue × 0.25
       │   │   └─► tax_gap = expected - reported
       │   │
       │   └─► Store results
       │
       └─► Update analysis_storage[analysis_id]
           └─► status = "completed"
           └─► results = [...]
```

### **Data Source Query Flow:**

```
┌──────────────────┐
│ Source Registry  │
│ (config.py)      │
└──────┬───────────┘
       │
       ├─► get_source("SEC_EDGAR")
       │   └─► Returns SourceConfig
       │
       └─► Check API key, rate limit, role
           │
           ▼
┌──────────────────┐
│ Connector        │
│ (sec_edgar.py)   │
└──────┬───────────┘
       │
       ├─► fetch_data()
       │   └─► HTTP Client
       │       └─► Rate Limiter
       │       └─► Retry Logic
       │       └─► GET request to SEC API
       │
       ├─► normalize_data()
       │   └─► Parse JSON response
       │   └─► Extract revenue data
       │   └─► Convert to standard format
       │
       └─► create_provenance_record()
           └─► Track source URL, timestamp
```

---

## 💻 **Technology Stack**

### **Core Framework:**
- **FastAPI** - Modern, fast web framework
- **Pydantic v2** - Data validation
- **Uvicorn** - ASGI server

### **Data Processing:**
- **Pandas** - Data manipulation
- **NumPy** - Numerical computing

### **Machine Learning:**
- **LightGBM** - Gradient boosting
- **XGBoost** - Gradient boosting
- **scikit-learn** - ML utilities

### **Data Ingestion:**
- **aiohttp** - Async HTTP client
- **requests** - HTTP library
- **Celery** - Task queue (optional)

### **Observability:**
- **Prometheus** - Metrics
- **Loguru** - Structured logging

### **Database:**
- **SQLite** (default) - File-based database
- **PostgreSQL** (production) - Full-featured database
- **Alembic** - Database migrations

---

## 🎯 **Summary**

The Voryn backend is a **production-grade, modular system** with:

1. **Layered Architecture:** Presentation → Business Logic → Data
2. **17+ Data Sources:** Organized by role (FEATURE, LABEL, CONSTRAINT)
3. **Physics-Based Revenue:** Volume × Price × Netback formula
4. **ML Models:** LightGBM, XGBoost, ElasticNet with stacking
5. **Strict Anti-Leakage:** Prevents using sensitive data as features
6. **RESTful API:** FastAPI with automatic documentation
7. **Observability:** Prometheus metrics, structured logging
8. **Graceful Fallbacks:** Works with or without API keys

**The system is designed for production use with real data sources, comprehensive error handling, and detailed audit trails.**


