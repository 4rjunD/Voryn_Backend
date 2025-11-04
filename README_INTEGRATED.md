# 🎯 Voryn Complete System - AI Tax Evasion Detection

**Production-grade AI system for detecting tax under-reporting with real-time data ingestion from 9 major public sources.**

## 🚀 Quick Start

### 1. **One-Command Setup**
```bash
# Windows
start_voryn_complete.bat

# Or manually
python start_voryn_complete.py
```

### 2. **System Requirements**
- Python 3.11+
- Redis (for task queue)
- 4GB+ RAM
- Internet connection (for data sources)

### 3. **First-Time Setup**
```bash
# Install dependencies
pip install -r requirements.txt

# Setup Redis (if needed)
python setup_redis.py

# Start complete system
python start_voryn_complete.py
```

## 🏗️ **System Architecture**

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend UI   │    │   Backend API   │    │  Data Sources  │
│   (Port 3001)   │◄──►│   (Port 8000)   │◄──►│   (9 Sources)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Interactive   │    │   Celery Worker  │    │  Real-time      │
│   Dashboard     │    │   (Background)   │    │  Data Ingestion │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │  Celery Beat    │
                       │  (Scheduler)     │
                       └─────────────────┘
```

## 📊 **Real Data Sources (9 Active)**

| Source | Type | Frequency | Data |
|--------|------|-----------|------|
| **OPEC** | Oil Production | Monthly | ASB/MOMR reports |
| **JODI** | Oil Supply/Demand | Monthly | Global oil flows |
| **EITI** | Tax Payments | Quarterly | Extractive payments |
| **LEI/GLEIF** | Company Registry | Weekly | Legal entity data |
| **UK Companies House** | Company Data | Weekly | UK registrations |
| **NUPRC** | Nigeria Oil | Monthly | Nigerian production |
| **GHGRP** | US Emissions | Quarterly | EPA facility data |
| **OpenSanctions** | Sanctions | Daily | Compliance data |
| **AIS Hub** | Vessel Tracking | Hourly | Port calls & shipping |

## 🎯 **Key Features**

### **🤖 AI-Powered Analysis**
- **47 Variables** fed into ensemble ML models
- **XGBoost, LightGBM, Random Forest** for revenue estimation
- **Isolation Forest, One-Class SVM** for anomaly detection
- **Conformal Prediction** for uncertainty quantification

### **📈 Real-Time Data Pipeline**
- **Automated ingestion** from 9 public sources
- **Rate limiting** and **retry logic** for reliability
- **Data provenance** tracking for auditability
- **Celery scheduling** for periodic updates

### **🌍 Global Coverage**
- **516+ African oil & gas companies** in database
- **Multi-country tax rules** (Nigeria, Angola, Ghana, etc.)
- **Cross-border trade analysis** via UN Comtrade
- **Satellite data integration** (night lights, emissions)

### **🔍 Advanced Detection**
- **Revenue estimation** vs reported tax
- **Tax gap calculation** with confidence intervals
- **Risk scoring** (High/Medium/Low)
- **Plain English explanations** for findings

## 🖥️ **User Interface**

### **Interactive Dashboard**
- **Risk Map**: Visual representation of companies by risk level
- **Company List**: Detailed view of all analyzed entities
- **Performance Metrics**: Model accuracy and system health
- **Data Upload**: Manual data ingestion interface

### **Real-Time Controls**
- **Trigger Ingestion**: Manual data source updates
- **Status Monitoring**: Task progress and completion
- **Source Management**: Enable/disable data sources
- **Backfill Tools**: Historical data retrieval

## 🔧 **API Endpoints**

### **Core Analysis**
- `POST /analyze` - Start new analysis
- `GET /analysis/{id}` - Get analysis results
- `GET /metrics/{id}` - Get company metrics
- `GET /health` - System health check

### **Data Ingestion**
- `GET /ingest/sources` - List data sources
- `POST /ingest/trigger` - Trigger ingestion
- `GET /ingest/status/{task_id}` - Check task status
- `POST /ingest/backfill` - Historical data backfill
- `GET /ingest/health` - Ingestion system health

### **Data Access**
- `GET /data/real` - Get real scraped data
- `GET /analyses` - List all analyses
- `GET /download/{id}/{format}` - Export results

## ⚙️ **Configuration**

### **Environment Variables (.env)**
```bash
# Redis Configuration
REDIS_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# API Keys (Optional)
UKCH_API_KEY=your_uk_companies_house_key
AISHUB_API_KEY=your_aishub_key

# Contact Information
GLEIF_CONTACT_EMAIL=ops@voryn.ai
EITI_APP_EMAIL=ops@voryn.ai
```

### **Rate Limits**
Each data source has configurable rate limits:
- **OPEC**: 30 requests/min
- **JODI**: 60 requests/min  
- **EITI**: 120 requests/min
- **LEI**: 100 requests/min
- **UKCH**: 600 requests/min
- **NUPRC**: 30 requests/min
- **GHGRP**: 60 requests/min
- **OpenSanctions**: 120 requests/min
- **AIS Hub**: 60 requests/min

## 📊 **Data Flow**

```
Public APIs → Rate Limiter → Data Normalizer → ML Models → Risk Assessment → Dashboard
     ↓              ↓              ↓              ↓              ↓
  Raw Data → Provenance → Feature Eng → Tax Calc → Results
```

## 🧪 **Testing**

```bash
# Run all tests
pytest ingest_real/tests/

# Run specific connector tests
pytest ingest_real/tests/test_connectors_opec.py

# Run with coverage
pytest --cov=ingest_real ingest_real/tests/
```

## 📈 **Monitoring**

### **Prometheus Metrics**
- `ingestion_success_total{source}` - Successful ingestion count
- `ingestion_fail_total{source}` - Failed ingestion count
- `ingestion_duration_seconds{source}` - Ingestion duration
- `records_processed_total{source}` - Records processed count

### **Structured Logging**
All operations logged with structured JSON:
```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "INFO",
  "source": "OPEC",
  "run_id": "uuid-here",
  "records_processed": 150,
  "status": "success"
}
```

## 🚨 **Error Handling**

- **Exponential backoff** for transient failures
- **Circuit breaker** for persistent failures
- **Graceful degradation** - continue if one source fails
- **Comprehensive logging** for debugging

## 🔒 **Security & Compliance**

- **API key management** via environment variables
- **Rate limit respect** for all sources
- **Data privacy** - no sensitive data stored
- **GDPR compliance** ready
- **Audit trails** for all operations

## 📊 **Performance**

- **Parallel processing** with Celery workers
- **Connection pooling** for database access
- **Efficient caching** with Redis
- **Horizontal scaling** support

## 🎯 **Usage Examples**

### **Start Complete System**
```bash
# Windows
start_voryn_complete.bat

# Linux/Mac
python start_voryn_complete.py
```

### **Trigger Data Ingestion**
```bash
# Via API
curl -X POST "http://localhost:8000/ingest/trigger" \
  -H "Content-Type: application/json" \
  -d '{"source": "OPEC", "params": {}}'

# Via CLI
python -m ingest_real.backfill --source OPEC --report-url "https://example.com/opec/momr/current.xlsx"
```

### **Check System Health**
```bash
curl http://localhost:8000/health
curl http://localhost:8000/ingest/health
```

## 🆘 **Troubleshooting**

### **Common Issues**

1. **Redis Connection Error**
   ```bash
   # Check if Redis is running
   redis-cli ping
   
   # Start Redis
   redis-server
   ```

2. **Port Conflicts**
   ```bash
   # Check ports
   netstat -an | findstr :8000
   netstat -an | findstr :3001
   ```

3. **Missing Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **API Key Issues**
   - Check `.env` file
   - Verify API key validity
   - Some sources work without keys

### **Logs Location**
- **Backend**: Console output
- **Celery**: Console output  
- **Frontend**: Browser console (F12)

## 🤝 **Contributing**

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📄 **License**

MIT License - see LICENSE file for details.

## 🆘 **Support**

- **GitHub Issues**: Create an issue for bugs/features
- **Email**: ops@voryn.ai
- **Documentation**: This README + inline code docs

---

## 🎉 **Ready to Detect Tax Evasion!**

The Voryn system is now fully integrated with real-time data ingestion from 9 major public sources. Start the system and begin detecting tax under-reporting with AI-powered analysis! 🚀



