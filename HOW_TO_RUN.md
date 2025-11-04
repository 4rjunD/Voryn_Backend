# 🚀 How to Run the TRUE Revenue Pipeline

## Quick Start (5 minutes)

### 1. Start the Server
```bash
python start_server.py
```

### 2. Access the System
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health
- **Metrics**: http://localhost:9090

## Detailed Setup (Production)

### Prerequisites
- Python 3.8+
- Redis (for Celery tasks)
- All dependencies installed

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
# Copy the template
cp env_template.txt .env

# Edit with your API keys
nano .env
```

### 3. Start Services

#### Option A: Simple Mode (Development)
```bash
# Start just the FastAPI server
python start_server.py
```

#### Option B: Full Mode (Production)
```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Celery worker
celery -A ingest_real.tasks worker --loglevel=info

# Terminal 3: Start Celery beat (scheduler)
celery -A ingest_real.tasks beat --loglevel=info

# Terminal 4: Start FastAPI server
python start_server.py
```

## Testing the System

### 1. Health Check
```bash
curl http://localhost:8000/api/v1/health
```

### 2. Start Training
```bash
curl -X POST http://localhost:8000/api/v1/ml/train \
  -H "Content-Type: application/json" \
  -d '{"start_date": "2023-01-01", "end_date": "2023-12-31"}'
```

### 3. Make Prediction
```bash
curl -X POST http://localhost:8000/api/v1/ml/predict/Shell \
  -H "Content-Type: application/json" \
  -d '{"start_date": "2024-01-01", "end_date": "2024-12-31"}'
```

### 4. Get Explanation
```bash
curl http://localhost:8000/api/v1/ml/explain/Shell?start_date=2024-01-01&end_date=2024-12-31
```

## API Endpoints

### Core Endpoints
- `POST /api/v1/ml/train` - Train ML models
- `POST /api/v1/ml/predict/{company_id}` - Predict revenue
- `GET /api/v1/ml/explain/{company_id}` - Explain prediction
- `GET /api/v1/ml/models/registry` - List available models

### Data Endpoints
- `GET /api/v1/sources/status` - Check data source status
- `GET /api/v1/features/manifest` - Get feature definitions
- `GET /api/v1/health` - System health check

### Monitoring Endpoints
- `GET /api/v1/metrics` - System metrics
- `GET /api/v1/logs` - Recent logs

## Troubleshooting

### Common Issues

#### 1. Port Already in Use
```bash
# Kill process using port 8000
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

#### 2. Missing Dependencies
```bash
pip install -r requirements.txt
```

#### 3. Redis Connection Error
```bash
# Start Redis
redis-server
```

#### 4. API Key Errors
- Check your `.env` file
- Some sources work without API keys (they'll use mock data)

### Logs
- Server logs: Console output
- Application logs: `logs/` directory
- Metrics: http://localhost:9090

## Development Mode

### Run Tests
```bash
python test_system.py
```

### Run Live Data Scraper
```bash
python live_data_scraper.py
```

### Run Enhanced Demo
```bash
python demo_enhanced_scraper.py
```

## Production Deployment

### Docker (Recommended)
```bash
# Build image
docker build -t voryn-revenue .

# Run container
docker run -p 8000:8000 -p 9090:9090 voryn-revenue
```

### Manual Deployment
1. Set up reverse proxy (nginx)
2. Configure SSL certificates
3. Set up monitoring (Prometheus + Grafana)
4. Configure log aggregation
5. Set up backup procedures

## Support

- **Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/v1/health
- **System Test**: `python test_system.py`

## Next Steps

1. **Configure API Keys**: Edit `.env` file with your API keys
2. **Train Models**: Use the training endpoint
3. **Make Predictions**: Use the prediction endpoint
4. **Monitor System**: Check metrics and logs
5. **Scale Up**: Add more data sources and features


