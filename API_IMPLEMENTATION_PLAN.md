# 🔍 API Implementation Plan: Correct Public Data APIs

## Executive Summary

This document provides a comprehensive plan for implementing correct APIs from actual public data sources in the Voryn Backend system. The analysis identifies current implementation gaps, correct API endpoints, authentication requirements, and provides a step-by-step implementation roadmap.

---

## 📊 Current State Analysis

### ✅ **What's Working Well**

1. **Architecture**: Well-structured connector pattern with base classes
2. **Rate Limiting**: HTTP client with token bucket rate limiting
3. **Error Handling**: Retry logic with exponential backoff
4. **Data Normalization**: Standardized data format across connectors
5. **Provenance Tracking**: Data lineage and source tracking

### ⚠️ **Issues Identified**

#### 1. **EIA API Implementation Issues**
- **Current**: Uses `petroleum/pri/spt/data` endpoint with incorrect parameters
- **Problem**: EIA v2 API structure is different - uses `/data/` endpoint with different query params
- **Test File Issue**: Test uses `petroleum/sum/sndw/data/` but connector uses different endpoint
- **Authentication**: Correctly uses API key in query params

#### 2. **UN Comtrade API Inconsistencies**
- **Current Config**: Uses `https://comtradeapi.un.org/public/v1` (correct for public API)
- **Problem**: Some files reference old endpoints (`/data/get`, `/data/v1/public`)
- **Status**: Public API endpoint is correct, but implementation needs verification
- **Authentication**: No API key needed (correctly configured)

#### 3. **SEC EDGAR Implementation**
- **Current**: Correctly uses `https://data.sec.gov` base URL
- **Problem**: User-Agent header format may need standardization
- **Status**: Mostly correct, needs minor refinement

#### 4. **Other Data Sources**
- **UK Companies House**: API endpoint structure needs verification
- **AISHub**: API endpoint may be incorrect (documentation needed)
- **OPEC/JODI/NUPRC**: May require web scraping vs API access

---

## 🎯 Correct API Endpoints & Implementation

### **1. EIA (Energy Information Administration)**

#### **Current Implementation Issues**
```python
# Current (ingest_real/connectors/eia.py:83)
url = f"{self.source_config.base_url}/petroleum/pri/spt/data"
params = {
    "api_key": self.api_key,
    "series_id": series_id,
    "sort": [{"column": "period", "direction": "desc"}],
    ...
}
```

#### **Correct EIA v2 API Format**
```
Base URL: https://api.eia.gov/v2
Endpoint: /petroleum/sum/sndw/data/
Method: GET
Authentication: api_key query parameter

Correct Request Format:
GET https://api.eia.gov/v2/petroleum/sum/sndw/data/?api_key={KEY}&frequency=monthly&data[0]=value&facets[series][]=EPC0&sort[0][column]=period&sort[0][direction]=desc&length=5000
```

#### **Key Series IDs for Oil/Gas Pricing**
- `PET.RWTC.D` - WTI Cushing, OK (Daily)
- `PET.RBRTE.D` - Brent Europe (Daily)
- `PET.RNGWHHD.D` - Henry Hub Natural Gas (Daily)
- `PET.EER_EPJK_PF4_Y35NY_DPG.D` - Gasoline Regular
- `PET.EER_EPD2DXL0_PF4_Y35NY_DPG.D` - Diesel

#### **EIA v2 API Response Structure**
```json
{
  "response": {
    "data": [
      ["period", "value", "series_id", ...],
      ["2024-01", 75.5, "PET.RWTC.D", ...]
    ],
    "total": 1000,
    "dateFormat": "YYYY-MM"
  }
}
```

#### **Implementation Plan for EIA**
1. Update endpoint to `/petroleum/sum/sndw/data/`
2. Fix query parameter structure (use `facets[series][]` for series filtering)
3. Update response parsing to handle v2 format
4. Add proper date range filtering
5. Test with actual API key

---

### **2. UN Comtrade**

#### **Current Implementation Status**
```python
# Current (ingest_real/config.py:87)
base_url="https://comtradeapi.un.org/public/v1"
# Connector uses /getDA endpoint (correct)
```

#### **Correct Comtrade Public API**
```
Base URL: https://comtradeapi.un.org/public/v1
Endpoint: /getDA
Method: GET
Authentication: None required (public API)

Correct Request Format:
GET https://comtradeapi.un.org/public/v1/getDA?type=C&freq=A&px=HS&ps=2022,2023&r=842&p=all&cc=2709&flow=X&fmt=json

Parameters:
- type: C (commodities)
- freq: A (annual), M (monthly)
- px: HS (Harmonized System)
- ps: Period (year range or month)
- r: Reporter country code (ISO 3-letter)
- p: Partner country code (ISO 3-letter or "all")
- cc: Commodity code (HS code)
- flow: X (exports), M (imports), B (both)
- fmt: json, csv
```

#### **Commodity Codes for Oil**
- `2709` - Crude petroleum oils
- `2710` - Refined petroleum products

#### **Country Codes**
- `NGA` - Nigeria
- `842` - United States
- `826` - United Kingdom
- `276` - Germany

#### **Implementation Plan for Comtrade**
1. ✅ Base URL is correct
2. ✅ Endpoint is correct (`/getDA`)
3. ⚠️ Need to verify parameter format and response parsing
4. Add proper error handling for rate limits (100 req/hour)
5. Test with actual requests

---

### **3. SEC EDGAR**

#### **Current Implementation Status**
```python
# Current (ingest_real/connectors/sec_edgar.py:158)
url = f"{self.source_config.base_url}/api/xbrl/companyfacts/CIK{company_cik.zfill(10)}.json"
```

#### **Correct SEC EDGAR API**
```
Base URL: https://data.sec.gov
Endpoints:
1. Company Facts: /api/xbrl/companyfacts/CIK{10-digit}.json
2. Submissions: /submissions/CIK{10-digit}.json
3. Company Concept: /api/xbrl/companyconcept/CIK{10-digit}/us-gaap/{concept}.json

Authentication: User-Agent header with email
Headers Required:
  User-Agent: "Voryn TRUE Revenue Pipeline {email}"
  Accept: "application/json"

Rate Limit: 10 requests per second
```

#### **Key Revenue Concepts**
- `Revenues` - Total revenues
- `RevenueFromContractWithCustomerExcludingAssessedTax`
- `SalesRevenueNet` - Net sales revenue
- `RevenueFromContractWithCustomerIncludingAssessedTax`

#### **Implementation Plan for SEC EDGAR**
1. ✅ Base URL correct
2. ✅ Endpoint format correct
3. ⚠️ Standardize User-Agent header format
4. Add company search functionality (ticker/name → CIK)
5. Implement proper rate limiting (10 req/sec)
6. Add caching for CIK lookups

---

### **4. UK Companies House**

#### **Current Implementation Issues**
```python
# Current (ingest_real/connectors/companies_house.py:43)
api_url = f"{REGISTRY['UKCH'].base_url}/company/{company_number}"
```

#### **Correct UK Companies House API**
```
Base URL: https://api.company-information.service.gov.uk
Authentication: Basic Auth with API key as username (password empty)

Endpoints:
1. Company Profile: /company/{company-number}
2. Company Search: /search/companies?q={query}
3. Officers: /company/{company-number}/officers
4. Filing History: /company/{company-number}/filing-history

Headers:
  Authorization: Basic {base64(api_key:)}
  Accept: application/json

Rate Limit: 600 requests per 5 minutes
```

#### **Implementation Plan for UKCH**
1. ⚠️ Fix authentication (use Basic Auth, not API key in query)
2. Update endpoint structure
3. Add proper error handling
4. Implement search functionality
5. Test with actual API key

---

### **5. AISHub**

#### **Current Implementation Status**
```python
# Current (ingest_real/connectors/aishub.py:43)
api_url = f"{REGISTRY['AISHUB'].base_url}/api/v1/vessels"
```

#### **AISHub API (Needs Verification)**
```
Base URL: https://api.aishub.net
Authentication: API key in query parameter or header

Endpoints (need verification):
- /vessels - Vessel tracking
- /ports - Port information
- /routes - Route information

Rate Limit: 10,000 requests per day
```

#### **Implementation Plan for AISHub**
1. ⚠️ Verify actual API endpoint structure
2. Check authentication method (query param vs header)
3. Update connector implementation
4. Test with actual API key

---

### **6. Other Data Sources**

#### **OPEC**
- **Type**: Web scraping (no official API)
- **URL**: https://www.opec.org/opec_web/en/data_graphs/
- **Approach**: Web scraping with rate limiting

#### **JODI**
- **Type**: Web scraping or data downloads
- **URL**: https://www.jodidata.org/
- **Approach**: CSV downloads or web scraping

#### **NUPRC (Nigerian Upstream Petroleum Regulatory Commission)**
- **Type**: Web scraping (no official API)
- **URL**: https://www.nuprc.gov.ng
- **Approach**: Web scraping with rate limiting

#### **EITI**
- **Type**: API (may require authentication)
- **URL**: https://api.eiti.org/api/v2
- **Approach**: Verify endpoint structure and authentication

#### **GHGRP (EPA)**
- **Type**: Data download or API
- **URL**: https://ghgdata.epa.gov/ghgp/service
- **Approach**: Verify if REST API exists or use data downloads

#### **LEI (GLEIF)**
- **Type**: REST API (no authentication required)
- **URL**: https://api.gleif.org/api/v1/lei-records
- **Approach**: Verify endpoint structure

---

## 📋 Implementation Roadmap

### **Phase 1: Critical APIs (1-2 Days)**

#### **1.1 EIA API Fix**
- [ ] Update endpoint to `/petroleum/sum/sndw/data/`
- [ ] Fix query parameter structure
- [ ] Update response parsing for v2 format
- [ ] Test with actual API key
- [ ] Update test file to match implementation

**Files to Modify:**
- `ingest_real/connectors/eia.py`
- `test_eia_api.py`

**Estimated Time**: 1-2 hours

#### **1.2 UK Companies House Fix**
- [ ] Implement Basic Auth authentication
- [ ] Update endpoint usage
- [ ] Add proper error handling
- [ ] Test with actual API key

**Files to Modify:**
- `ingest_real/connectors/companies_house.py`
- `ingest_real/http_client.py` (add Basic Auth support)
- `test_ukch_api.py`

**Estimated Time**: 1-2 hours

---

### **Phase 2: Verification & Enhancement (1 Day)**

#### **2.1 Comtrade Verification**
- [ ] Test public API endpoint with real requests
- [ ] Verify response format parsing
- [ ] Test with multiple country/commodity combinations
- [ ] Add comprehensive error handling

**Files to Modify:**
- `ingest_real/connectors/comtrade.py`
- `test_comtrade_api.py`

**Estimated Time**: 30-60 minutes

#### **2.2 SEC EDGAR Enhancement**
- [ ] Standardize User-Agent header format
- [ ] Add company search (name/ticker → CIK)
- [ ] Implement proper rate limiting
- [ ] Add caching for CIK lookups

**Files to Modify:**
- `ingest_real/connectors/sec_edgar.py`
- `ingest_real/discoverers/sec.py`
- `test_sec_edgar.py`

**Estimated Time**: 2-3 hours

---

### **Phase 3: Other APIs (1 Day)**

#### **3.1 AISHub Verification**
- [ ] Research actual API documentation
- [ ] Verify endpoint structure
- [ ] Update connector implementation
- [ ] Test with actual API key

**Files to Modify:**
- `ingest_real/connectors/aishub.py`

**Estimated Time**: 1-2 hours

#### **3.2 EITI API**
- [ ] Verify API endpoint structure
- [ ] Check authentication requirements
- [ ] Update connector if needed
- [ ] Test implementation

**Files to Modify:**
- `ingest_real/connectors/eiti.py`

**Estimated Time**: 30-60 minutes

#### **3.3 LEI (GLEIF) API**
- [ ] Verify endpoint structure
- [ ] Update connector if needed
- [ ] Test implementation

**Files to Modify:**
- `ingest_real/connectors/lei_gleif.py`

**Estimated Time**: 30-60 minutes

---

### **Phase 4: Web Scraping Sources (2-3 Days)**

#### **4.1 OPEC Scraper**
- [ ] Analyze website structure
- [ ] Implement web scraper
- [ ] Add rate limiting
- [ ] Add error handling

**Files to Create/Modify:**
- `ingest_real/connectors/opec.py`

**Estimated Time**: 4-6 hours

#### **4.2 JODI Scraper**
- [ ] Analyze data download structure
- [ ] Implement data downloader
- [ ] Add CSV parsing
- [ ] Add error handling

**Files to Create/Modify:**
- `ingest_real/connectors/jodi.py`

**Estimated Time**: 3-4 hours

#### **4.3 NUPRC Scraper**
- [ ] Analyze website structure
- [ ] Implement web scraper
- [ ] Add rate limiting
- [ ] Add error handling

**Files to Create/Modify:**
- `ingest_real/connectors/nuprc.py`

**Estimated Time**: 4-6 hours

---

## 🧪 Testing Strategy

### **Unit Tests**
1. **Test each connector independently**
   - Mock HTTP responses
   - Test data normalization
   - Test error handling

2. **Test API authentication**
   - Test with valid API keys
   - Test with invalid API keys
   - Test with missing API keys

3. **Test rate limiting**
   - Verify rate limiters work correctly
   - Test retry logic

### **Integration Tests**
1. **Test actual API calls** (with API keys)
   - EIA API
   - Comtrade API
   - SEC EDGAR
   - UK Companies House
   - AISHub

2. **Test data flow**
   - Data ingestion → normalization → storage
   - Verify provenance tracking

### **Test Files to Update**
- `test_eia_api.py` - Fix to match correct endpoint
- `test_comtrade_api.py` - Verify public API works
- `test_sec_edgar.py` - Enhance with more tests
- `test_ukch_api.py` - Fix authentication test
- `test_system.py` - Update to test all sources

---

## 🔧 Technical Implementation Details

### **1. EIA API v2 Implementation**

```python
# Correct implementation
async def _fetch_series(self, series_id: str, start_date: str = None, end_date: str = None):
    url = f"{self.source_config.base_url}/petroleum/sum/sndw/data/"
    
    params = {
        "api_key": self.api_key,
        "frequency": "monthly",  # or "daily", "weekly", "annual"
        "data[0]": "value",
        f"facets[series][]": series_id,
        "sort[0][column]": "period",
        "sort[0][direction]": "desc",
        "length": 5000
    }
    
    if start_date:
        params["start"] = start_date
    if end_date:
        params["end"] = end_date
    
    # Make request and parse v2 response format
```

### **2. UK Companies House Basic Auth**

```python
# Add to http_client.py
def _get_auth_headers(self, api_key: str) -> Dict[str, str]:
    """Generate Basic Auth headers for UK Companies House."""
    import base64
    credentials = f"{api_key}:"
    encoded = base64.b64encode(credentials.encode()).decode()
    return {"Authorization": f"Basic {encoded}"}

# In companies_house.py connector
headers = self._get_auth_headers(api_key)
response = await self.make_request("GET", url, headers=headers)
```

### **3. Comtrade Public API**

```python
# Already correct, but verify response parsing
async def _fetch_trade_data(self, ...):
    url = f"{self.source_config.base_url}/getDA"
    params = {
        "type": "C",
        "freq": "A",
        "px": "HS",
        "ps": f"{start_year},{end_year}",
        "r": ",".join(reporter_codes),
        "p": ",".join(partner_codes) if partner_codes else "all",
        "cc": ",".join(commodity_codes),
        "flow": trade_flow,
        "fmt": "json"
    }
    # No API key needed for public API
```

---

## 📝 Documentation Updates Needed

1. **API_KEYS_SETUP_GUIDE.md**
   - Update EIA endpoint information
   - Clarify UK Companies House authentication
   - Add AISHub verification steps

2. **COMTRADE_ENDPOINTS_GUIDE.md**
   - Verify current documentation is accurate
   - Add more examples

3. **SEC_EDGAR_SETUP.md**
   - Verify current documentation is accurate
   - Add company search examples

4. **Create new documentation**
   - `EIA_API_IMPLEMENTATION.md` - Detailed EIA v2 API guide
   - `UKCH_API_IMPLEMENTATION.md` - UK Companies House guide
   - `WEB_SCRAPING_SOURCES.md` - Guide for OPEC/JODI/NUPRC

---

## ⚠️ Risks & Considerations

### **1. API Rate Limits**
- **EIA**: 5,000 requests/day
- **Comtrade**: 100 requests/hour
- **SEC EDGAR**: 10 requests/second
- **UK Companies House**: 600 requests/5 minutes
- **AISHub**: 10,000 requests/day

**Mitigation**: Current rate limiting infrastructure should handle this, but needs verification.

### **2. API Changes**
- APIs may change without notice
- Need monitoring and alerting for API failures
- Implement fallback mechanisms

### **3. Web Scraping Reliability**
- Websites may change structure
- Need robust error handling
- Consider using headless browsers for complex sites

### **4. Data Quality**
- Different sources may have different data quality
- Need data validation and confidence scoring
- Implement data quality checks

---

## 🎯 Success Criteria

### **Phase 1 Success (1-2 days)**
- [ ] EIA API returns correct data
- [ ] UK Companies House authentication works
- [ ] All tests pass

### **Phase 2 Success (1 day)**
- [ ] Comtrade API verified and working
- [ ] SEC EDGAR enhanced with search
- [ ] All integration tests pass

### **Phase 3 Success (1 day)**
- [ ] All APIs verified and working
- [ ] Comprehensive test coverage
- [ ] Documentation updated

### **Final Success (5-7 days total)**
- [ ] All data sources integrated and tested
- [ ] Production-ready implementation
- [ ] Monitoring and alerting in place
- [ ] Documentation complete

**Note**: Phases 1-3 (standard API fixes) can realistically be completed in **3-4 days** or even **1-2 days** if working full-time. Phase 4 (web scraping) is the more time-consuming part.

---

## 📊 Estimated Timeline

| Phase | Duration | Tasks |
|-------|----------|-------|
| Phase 1 | 1-2 days | EIA & UKCH fixes (2-4 hours) |
| Phase 2 | 1 day | Verification & SEC enhancements (3-4 hours) |
| Phase 3 | 1 day | Other APIs (2-4 hours) |
| Phase 4 | 2-3 days | Web scraping sources (12-16 hours) |
| **Total** | **5-7 days** | **Complete implementation** |

### **Quick Wins (Can be done in parallel):**
- **EIA Fix**: 1-2 hours
- **UKCH Fix**: 1-2 hours  
- **Comtrade Verification**: 30-60 minutes
- **SEC Enhancement**: 2-3 hours
- **Other APIs**: 2-4 hours total

**Total for API fixes: ~6-12 hours of focused work**

---

## 🚀 Next Steps

1. **Review and approve this plan**
2. **Set up development environment**
3. **Begin Phase 1 implementation**
4. **Set up testing infrastructure**
5. **Implement monitoring and alerting**

---

## 📚 References

- [EIA API Documentation](https://www.eia.gov/opendata/)
- [UN Comtrade API](https://comtrade.un.org/data/doc/api/)
- [SEC EDGAR API](https://www.sec.gov/edgar/sec-api-documentation)
- [UK Companies House API](https://developer.company-information.service.gov.uk/)
- [AISHub API](https://www.aishub.net/api)

---

**Document Version**: 1.0  
**Last Updated**: 2024  
**Status**: Planning Phase

