# Voryn Real Data Ingestion Framework

Production-grade, testable ingestion framework for oil & gas data sources with 9 major connectors, rate limiting, provenance tracking, and Celery scheduling.

## 🎯 Overview

This framework provides a comprehensive data ingestion pipeline for the Voryn tax evasion detection system, supporting multiple public data sources with robust error handling, rate limiting, and data provenance tracking.

## 📊 Supported Data Sources

### ✅ Active Connectors

1. **OPEC (ASB/MOMR)** - Monthly Oil Market Reports and Annual Statistical Bulletins
2. **JODI-Oil** - Joint Organisations Data Initiative for global oil supply/demand
3. **EITI** - Extractive Industries Transparency Initiative payment data
4. **LEI/GLEIF** - Global Legal Entity Identifier Foundation data
5. **UK Companies House** - UK company registration and filing data
6. **NUPRC** - Nigeria Upstream Petroleum Regulatory Commission data
7. **GHGRP** - US EPA Greenhouse Gas Reporting Program facility emissions
8. **OpenSanctions** - Sanctions and compliance data
9. **AIS Hub** - Vessel tracking and port call data

## 🏗️ Architecture

```
/ingest_real/
├── __init__.py              # Package initialization
├── config.py                # Source registry and configuration
├── http_client.py           # HTTP client with rate limiting
├── provenance.py            # Data provenance tracking
├── utils.py                 # Utility functions
├── tasks.py                 # Celery tasks and schedules
├── backfill.py              # CLI backfill utility
├── mappers/                 # Data mappers
│   ├── base.py             # Base mapper class
│   ├── companies.py        # Company data mapper
│   ├── trade.py            # Trade data mapper
│   ├── production.py       # Production data mapper
│   ├── tax.py              # Tax data mapper
│   └── external.py         # External data mapper
├── connectors/              # Data source connectors
│   ├── base.py             # Base connector class
│   ├── opec.py             # OPEC connector
│   ├── jodi.py             # JODI connector
│   ├── eiti.py             # EITI connector
│   ├── lei_gleif.py        # LEI connector
│   ├── companies_house.py  # UK Companies House connector
│   ├── nuprc.py            # NUPRC connector
│   ├── ghgrp.py            # GHGRP connector
│   ├── opensanctions.py    # OpenSanctions connector
│   └── aishub.py           # AIS Hub connector
└── tests/                   # Test suite
    ├── conftest.py         # Test configuration
    ├── test_connectors_*.py # Connector tests
    └── fixtures/           # Test fixtures
```

## 🚀 Quick Start

### 1. Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.template .env
# Edit .env with your API keys
```

### 2. Configuration

Create a `.env` file with required API keys:

```bash
# API Keys (optional - some sources work without keys)
UKCH_API_KEY=your_uk_companies_house_api_key
AISHUB_API_KEY=your_aishub_api_key

# Contact information for API requests
GLEIF_CONTACT_EMAIL=ops@voryn.ai
EITI_APP_EMAIL=ops@voryn.ai
```

### 3. Basic Usage

```python
from ingest_real.connectors.opec import OPECConnector
from ingest_real.connectors.jodi import JODIConnector

# Initialize connectors
opec_connector = OPECConnector(db_session)
jodi_connector = JODIConnector(db_session)

# Run ingestion
opec_result = opec_connector.run_ingestion(
    report_url="https://example.com/opec/momr/current.xlsx"
)

jodi_result = jodi_connector.run_ingestion(
    country="NGA",
    start_date="2024-01",
    end_date="2024-12"
)
```

### 4. Celery Tasks

```python
from ingest_real.tasks import run_opec_ingest, run_jodi_ingest

# Queue tasks
opec_task = run_opec_ingest.delay(
    report_url="https://example.com/opec/momr/current.xlsx"
)

jodi_task = run_jodi_ingest.delay(
    country="NGA",
    start_date="2024-01",
    end_date="2024-12"
)
```

### 5. CLI Backfill

```bash
# Backfill specific source
python -m ingest_real.backfill --source OPEC --report-url "https://example.com/opec/momr/current.xlsx"

# Backfill with date range
python -m ingest_real.backfill --source JODI --country NGA --start-date 2024-01 --end-date 2024-12

# Dry run (show what would be executed)
python -m ingest_real.backfill --source EITI --country Nigeria --dry-run
```

## 📋 Data Mapping

### Companies Table
- `identifier` - Unique company identifier
- `legal_name` - Company legal name
- `country` - Country code
- `sector` - Industry sector
- `lei` - Legal Entity Identifier
- `opencorporates_id` - OpenCorporates ID
- `sanctions_flags` - Sanctions information
- `addresses` - Company addresses
- `ownership_structure` - Ownership information

### Trade Data Table
- `year_month` - Time period (YYYY-MM)
- `hs_code` - Harmonized System code
- `trade_flow` - Import/export
- `trade_value_usd` - Trade value in USD
- `reporter_country` - Reporting country
- `partner_country` - Partner country
- `company_id` - Associated company

### Production Data Table
- `year_month` - Time period (YYYY-MM)
- `country` - Country code
- `field_name` - Oil field name
- `product_type` - Product type (crude_oil, etc.)
- `volume_bbl` - Volume in barrels
- `company_id` - Associated company

### Tax Data Table
- `fiscal_year` - Fiscal year
- `reported_tax_usd` - Reported tax in USD
- `payment_type` - Type of payment
- `company_id` - Associated company
- `country` - Country code
- `government_entity` - Government entity

### External Data Table
- `source` - Data source
- `metric` - Metric type
- `geo` - Geographic location
- `time` - Time period
- `value` - Metric value
- `unit` - Unit of measurement
- `facility_name` - Facility name
- `port_name` - Port name

## ⚙️ Configuration

### Rate Limits

Each source has configurable rate limits:

```python
from ingest_real.config import REGISTRY

# Check rate limits
opec_config = REGISTRY["OPEC"]
print(f"OPEC rate limit: {opec_config.rate_limit.requests_per_min} requests/min")
```

### Celery Beat Schedules

Pre-configured schedules for automatic data ingestion:

- **OPEC**: Monthly (5th of each month)
- **JODI**: Monthly (7th of each month)
- **EITI**: Quarterly (1st of every 3 months)
- **LEI**: Weekly (Mondays)
- **UK Companies House**: Weekly (Tuesdays)
- **NUPRC**: Monthly (10th of each month)
- **GHGRP**: Quarterly (1st of every 3 months)
- **OpenSanctions**: Daily
- **AIS Hub**: Hourly

## 🧪 Testing

```bash
# Run all tests
pytest ingest_real/tests/

# Run specific connector tests
pytest ingest_real/tests/test_connectors_opec.py

# Run with coverage
pytest --cov=ingest_real ingest_real/tests/
```

## 📊 Monitoring

### Prometheus Metrics

The framework exposes Prometheus metrics:

- `ingestion_success_total{source}` - Successful ingestion count
- `ingestion_fail_total{source}` - Failed ingestion count
- `ingestion_duration_seconds{source}` - Ingestion duration
- `records_processed_total{source}` - Records processed count

### Structured Logging

All operations are logged with structured JSON:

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

## 🔒 Security & Compliance

### API Key Management
- Store API keys in environment variables
- Never commit keys to version control
- Use secure key management systems in production

### Rate Limiting
- Respect API rate limits
- Implement exponential backoff
- Use token bucket algorithm

### Data Privacy
- Log only necessary information
- Anonymize sensitive data
- Follow GDPR/privacy regulations

## 🚨 Error Handling

### Retry Logic
- Exponential backoff for transient failures
- Maximum retry attempts per source
- Circuit breaker pattern for persistent failures

### Graceful Degradation
- Continue processing other sources if one fails
- Cache successful results
- Alert on critical failures

## 📈 Performance

### Optimization
- Parallel processing where possible
- Efficient data structures
- Minimal memory footprint
- Connection pooling

### Scalability
- Horizontal scaling with Celery
- Database connection pooling
- Caching strategies
- Load balancing

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue on GitHub
- Contact: ops@voryn.ai
- Documentation: [Link to docs]

## 🔄 Changelog

### v1.0.0
- Initial release
- 9 data source connectors
- Celery task scheduling
- Comprehensive test suite
- CLI backfill utility
- Prometheus metrics
- Structured logging