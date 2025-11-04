# Voryn — Under-Reporting Detection Agent

Voryn is an AI-powered agent that ingests heterogeneous evidence about companies, estimates true revenue and expected tax liabilities, and flags likely under-reporting with auditable, plain-English explanations.

## 🎯 Complete System Overview

Voryn consists of two main components:
- **Backend API**: Python-based analysis engine with FastAPI
- **Frontend UI**: Interactive web interface with HTML/CSS/JavaScript

## 🚀 Quick Start

### Option 1: Complete System (Recommended)
```bash
# Start both backend and frontend
python start_voryn.py
```

### Option 2: Individual Components
```bash
# Terminal 1: Start Backend API
python app.py

# Terminal 2: Start Frontend
python serve_frontend.py
```

### Option 3: Demo Only
```bash
# Run demo analysis
python run_demo.py
```

## 🌐 Access Points

- **Frontend UI**: http://localhost:3001
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **No Login Required**: Direct access to dashboard

## Features

- **Multi-format Data Ingestion**: Supports CSV, Excel, JSON, PDF, and ZIP files
- **Advanced Data Cleaning**: Standardization, deduplication, validation, and entity resolution
- **Feature Engineering**: Activity proxies, financial metrics, seasonality, and sector baselines
- **Ensemble Modeling**: XGBoost, LightGBM, Random Forest, Elastic Net, SVR, and MLP
- **Tax Computation**: Jurisdiction-specific tax rules and discrepancy scoring
- **Anomaly Detection**: Isolation Forest and One-Class SVM for outlier detection
- **Conformal Prediction**: Uncertainty quantification with prediction intervals
- **English Reports**: Human-readable explanations with confidence levels
- **REST API**: FastAPI-based web service for easy integration

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd vorynbackend
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create necessary directories:
```bash
mkdir -p data output models templates audit logs
```

## Quick Start

### Command Line Usage

```python
from voryn_agent import VorynAgent

# Initialize agent
agent = VorynAgent(jurisdiction="US", tax_rules_version="2024")

# Run analysis
results = agent.analyze_companies(
    company_list=["Acme Corporation", "Beta Industries"],
    time_window=("2023-01", "2023-12"),
    sector="Technology",
    currency="USD"
)

# Get summary
summary = agent.get_analysis_summary()
print(summary)
```

### Web API Usage

1. Start the web server:
```bash
python app.py
```

2. Access the API at `http://localhost:8000`

3. Use the interactive documentation at `http://localhost:8000/docs`

### Example API Request

```bash
curl -X POST "http://localhost:8000/analyze" \
     -H "Content-Type: application/json" \
     -d '{
       "company_list": ["Acme Corporation", "Beta Industries"],
       "time_window": ["2023-01", "2023-12"],
       "sector": "Technology",
       "currency": "USD",
       "jurisdiction": "US",
       "tax_rules_version": "2024"
     }'
```

## Architecture

### Core Components

1. **Data Ingestion** (`data_ingestion.py`)
   - File type detection and parsing
   - Schema detection and validation
   - Multi-format support (CSV, Excel, JSON, PDF, ZIP)

2. **Data Cleaning** (`data_cleaning.py`)
   - Column standardization
   - Type coercion and validation
   - Duplicate removal
   - Missing value imputation
   - Unit normalization
   - Currency conversion
   - Outlier clipping

3. **Entity Resolution** (`entity_resolution.py`)
   - Fuzzy matching for company identification
   - Time series alignment
   - Registry integration

4. **Feature Engineering** (`feature_engineering.py`)
   - Activity proxies (night lights, mobility, web traffic)
   - Financial metrics and ratios
   - Seasonality features
   - Sector baselines

5. **Modeling** (`modeling.py`)
   - Ensemble revenue estimation
   - Anomaly detection
   - Conformal prediction
   - Model explanation

6. **Tax Computation** (`tax_computation.py`)
   - Jurisdiction-specific tax rules
   - Expected tax calculation
   - Discrepancy scoring
   - Risk assessment

7. **Reporting** (`reporting.py`)
   - English report generation
   - Data export (CSV, JSON, PDF)
   - Audit logging

### Data Flow

```
Raw Data → Ingestion → Cleaning → Entity Resolution → Feature Engineering → Modeling → Tax Computation → Reporting
```

## Configuration

Edit `config.py` to customize:

- Supported file formats
- Model parameters
- Tax rates and rules
- Output formats
- Logging settings

## API Endpoints

### Core Endpoints

- `POST /analyze` - Start analysis
- `GET /analysis/{analysis_id}` - Get results
- `POST /upload` - Upload data files
- `GET /download/{analysis_id}/{format}` - Download results
- `GET /reports/{analysis_id}/{company}` - Get company report

### Utility Endpoints

- `GET /` - API documentation
- `GET /health` - Health check
- `GET /analyses` - List all analyses
- `GET /metrics/{analysis_id}` - Get company metrics

## Output Formats

### Tabular Data
- **CSV**: `company_period_metrics.csv`
- **JSON**: `machine_readable_report.json`
- **Parquet**: `company_period_metrics.parquet`

### Reports
- **HTML**: Individual company reports
- **PDF**: Summary reports (when matplotlib is available)

### Audit Information
- **JSON**: Complete audit log
- **Data Dictionary**: Column descriptions and metadata

## Example Analysis Results

```json
{
  "analysis_metadata": {
    "jurisdiction": "US",
    "tax_rules_version": "2024",
    "time_window": ["2023-01", "2023-12"],
    "companies_analyzed": 2,
    "analysis_date": "2024-01-15T10:30:00"
  },
  "model_results": {
    "predictions": [1200000, 850000],
    "prediction_intervals": [50000, 40000],
    "anomaly_results": {...}
  },
  "tax_results": {
    "estimated_revenue": [1200000, 850000],
    "expected_tax": [252000, 178500],
    "reported_tax": [200000, 150000],
    "tax_gap": [52000, 28500],
    "discrepancy_score": [0.75, 0.45]
  }
}
```

## Advanced Features

### Custom Tax Rules

```python
# Modify tax rules in tax_computation.py
tax_rates = {
    "US": {
        "corporate": 0.21,
        "technology": 0.19,  # R&D credits
        "manufacturing": 0.21
    }
}
```

### Model Customization

```python
# Add custom models in modeling.py
def _get_model_instance(self, model_name: str):
    if model_name == 'custom_model':
        return CustomModel()
    # ... existing models
```

### Feature Engineering

```python
# Add custom features in feature_engineering.py
def _create_custom_features(self, table: pd.DataFrame):
    # Your custom feature logic
    pass
```

## Monitoring and Logging

- **Logs**: Stored in `logs/voryn.log`
- **Audit Trail**: Complete transformation history
- **Performance Metrics**: Model accuracy and processing times
- **Error Handling**: Comprehensive exception management

## Security Considerations

- Input validation for all file uploads
- Size limits on uploaded files
- Secure file handling and cleanup
- Audit logging for compliance

## Performance Optimization

- Parallel processing for large datasets
- Memory-efficient data handling
- Model caching and persistence
- Incremental processing support

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed
2. **File Format Issues**: Check file encoding and format
3. **Memory Issues**: Process data in chunks for large files
4. **Model Errors**: Verify training data quality

### Debug Mode

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For questions and support, please open an issue on GitHub or contact the development team.

## Roadmap

- [ ] Real-time data integration
- [ ] Advanced visualization dashboard
- [ ] Machine learning model versioning
- [ ] Multi-tenant support
- [ ] Cloud deployment templates
- [ ] Integration with tax authorities' systems
