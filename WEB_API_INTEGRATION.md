# 🌐 Voryn Web API Integration Guide

## Overview

The Voryn MVP now has a complete web API integration that allows:
- ✅ Frontend-to-backend communication
- ✅ External API access
- ✅ RESTful endpoints
- ✅ OpenAPI/Swagger documentation
- ✅ CORS support for cross-origin requests

---

## 🚀 Quick Start

### 1. Start the Server

```powershell
python app_mvp_fixed.py
```

### 2. Access APIs

- **Frontend**: http://localhost:8000
- **API Docs (Swagger)**: http://localhost:8000/docs
- **API Docs (ReDoc)**: http://localhost:8000/redoc
- **API Base URL**: http://localhost:8000/api/v1

---

## 📋 Available API Endpoints

### **Health & Status**

#### `GET /api/v1/health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00",
  "version": "2.0.0",
  "components": {
    "source_registry": "healthy",
    "physics_prior": "healthy",
    "metrics_collector": "healthy"
  }
}
```

#### `GET /api/v1/sources`
Get status of all data sources.

**Response:**
```json
{
  "total_sources": 17,
  "sources": {
    "EIA": {
      "enabled": true,
      "role": "FEATURE",
      "rate_limit": 0.1,
      "api_key_configured": true,
      "description": "U.S. Energy Information Administration"
    }
  },
  "timestamp": "2024-01-01T12:00:00"
}
```

---

### **Revenue Prediction**

#### `POST /api/v1/predict/{company_id}`
Predict revenue for a company.

**Request:**
```json
{
  "volume_bbl": 1000000,
  "price_usd_bbl": 80.0,
  "product_type": "crude",
  "country": "Nigeria",
  "company_type": "international"
}
```

**Response:**
```json
{
  "company_id": "Shell",
  "estimated_revenue": 60000000.0,
  "confidence": 0.85,
  "uncertainty": 0.15,
  "timestamp": "2024-01-01T12:00:00"
}
```

---

### **Company Data**

#### `GET /api/v1/companies/{company_id}/revenue`
Get revenue data for a company.

**Query Parameters:**
- `year` (optional): Filter by year
- `quarter` (optional): Filter by quarter (1-4)

**Response:**
```json
{
  "company_id": "Shell",
  "data": [
    {
      "company_id": "Shell",
      "estimated_revenue": 60000000,
      "expected_tax": 15000000,
      "reported_tax": 10500000,
      "tax_gap": 4500000,
      "confidence_score": 0.85
    }
  ],
  "count": 1,
  "timestamp": "2024-01-01T12:00:00"
}
```

---

### **Analyses**

#### `GET /api/v1/analyses`
List all analyses.

**Query Parameters:**
- `status` (optional): Filter by status (`running`, `completed`, `failed`)
- `limit` (optional): Maximum results (default: 50, max: 100)

**Response:**
```json
{
  "analyses": [
    {
      "analysis_id": "uuid-here",
      "status": "completed",
      "started_at": "2024-01-01T12:00:00",
      "completed_at": "2024-01-01T12:05:00",
      "companies": ["Shell", "ExxonMobil"],
      "time_window": ["2024-01-01", "2024-12-31"]
    }
  ],
  "total": 1,
  "limit": 50,
  "timestamp": "2024-01-01T12:00:00"
}
```

---

## 🔗 Frontend Integration

The frontend (`frontend/api.js`) is already configured to use these APIs.

### Frontend API Client

```javascript
// The frontend automatically uses:
const api = new VorynAPI();
api.baseURL = 'http://localhost:8000';

// Available methods:
await api.startAnalysis(companyList, timeWindow);
await api.getAnalysisResults(analysisId);
await api.getRealData();
await api.getCompanyMetrics(analysisId);
```

### Updating Frontend Base URL

Edit `frontend/api.js`:
```javascript
constructor() {
    // Change this for production:
    this.baseURL = 'http://localhost:8000';
    // Or use environment variable:
    // this.baseURL = process.env.API_BASE_URL || 'http://localhost:8000';
}
```

---

## 🌍 External API Access

### CORS Configuration

The API has CORS enabled for all origins:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins
    allow_credentials=True,
    allow_methods=["*"],  # All HTTP methods
    allow_headers=["*"],   # All headers
)
```

### Making API Calls from External Applications

**JavaScript (fetch):**
```javascript
const response = await fetch('http://localhost:8000/api/v1/health');
const data = await response.json();
console.log(data);
```

**Python (requests):**
```python
import requests
response = requests.get('http://localhost:8000/api/v1/health')
print(response.json())
```

**cURL:**
```bash
curl http://localhost:8000/api/v1/health
```

---

## 📚 API Documentation

### Interactive Swagger UI

Visit: **http://localhost:8000/docs**

Features:
- ✅ All endpoints listed
- ✅ Try it out directly in browser
- ✅ Request/response schemas
- ✅ Parameter descriptions

### ReDoc Documentation

Visit: **http://localhost:8000/redoc**

Features:
- ✅ Clean, readable documentation
- ✅ All endpoints with examples
- ✅ Schema definitions

### JSON API Docs

Visit: **http://localhost:8000/api/v1/docs**

Returns API documentation in JSON format.

---

## 🔐 Authentication (Future)

Currently, the API has no authentication. For production, you may want to add:

1. **API Keys**: Simple header-based authentication
2. **JWT Tokens**: For user sessions
3. **OAuth2**: For third-party integrations

---

## 📊 Rate Limiting

Currently no rate limiting is implemented. For production, consider:

1. **Token Bucket**: Limit requests per user/IP
2. **Per-Endpoint Limits**: Different limits for different endpoints
3. **Throttling**: Delay responses when limits exceeded

---

## 🧪 Testing the APIs

### Test Health Endpoint

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/health" | Select-Object -ExpandProperty Content
```

### Test Revenue Prediction

```powershell
$body = @{
    volume_bbl = 1000000
    price_usd_bbl = 80.0
    product_type = "crude"
    country = "Nigeria"
    company_type = "international"
} | ConvertTo-Json

Invoke-WebRequest -Uri "http://localhost:8000/api/v1/predict/Shell" -Method POST -Body $body -ContentType "application/json"
```

### Test Sources Status

```powershell
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/sources" | Select-Object -ExpandProperty Content
```

---

## 🔄 API Versioning

The API uses `/api/v1/` prefix for versioning:

- **Current Version**: v1 (`/api/v1/`)
- **Future Versions**: `/api/v2/`, `/api/v3/`, etc.

This allows breaking changes in future versions without affecting v1.

---

## ✅ Integration Checklist

- [x] API router created (`api/router.py`)
- [x] All endpoints defined
- [x] CORS configured
- [x] OpenAPI/Swagger docs available
- [x] Frontend API client configured
- [x] Health check endpoint
- [x] Error handling
- [ ] API authentication (future)
- [ ] Rate limiting (future)
- [ ] API keys management (future)

---

## 🚀 Next Steps

1. **Test the APIs**: Use Swagger UI or curl to test all endpoints
2. **Update Frontend**: Ensure frontend calls the new `/api/v1/` endpoints
3. **Add Authentication**: Implement API keys or JWT tokens
4. **Add Rate Limiting**: Prevent abuse
5. **Deploy**: Configure for production environment

---

**The web APIs are now fully integrated and ready to use!** 🎉


