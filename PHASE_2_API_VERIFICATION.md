# Phase 2: API Endpoint Verification Results

## Summary

Verified API endpoints for AISHub, EITI, and LEI connectors. Results show that LEI (GLEIF) API works, while AISHub and EITI need further investigation.

---

## ✅ LEI (GLEIF) API - VERIFIED AND WORKING

### **Test Results**
```
✅ Status: 200 OK
✅ Endpoint: https://api.gleif.org/api/v1/lei-records
✅ Authentication: None required (public API)
✅ Response Format: JSON:API format
```

### **Verified Endpoint Structure**
- **Base URL**: `https://api.gleif.org`
- **Endpoint**: `/api/v1/lei-records`
- **Headers Required**: `Accept: application/vnd.api+json`
- **Parameters**: 
  - `filter[lei]` - Filter by LEI code
  - `filter[entity.legalAddress.country]` - Filter by country (ISO 2-letter)
  - `filter[entity.legalName.name]` - Search by company name
  - `page[size]` - Results per page
  - `page[number]` - Page number

### **Fixes Applied**
- ✅ Updated base_url in config from `https://api.gleif.org/api/v1/lei-records` to `https://api.gleif.org`
- ✅ Added proper Accept header for JSON:API format
- ✅ Updated filter parameter format

### **Test Results**
- ✅ API accessible via sync requests
- ✅ Returns LEI data correctly
- ⚠️ Async requests have connection issues (same as other connectors - async HTTP client issue)

**Status**: ✅ **VERIFIED AND WORKING** (sync works, async needs fix)

---

## ⚠️ AISHub API - NEEDS VERIFICATION

### **Test Results**
```
❌ api.aishub.net: DNS resolution failed
✅ www.aishub.net: Status 200 (website accessible)
⚠️  API endpoint structure unknown
```

### **Issues Found**
1. **Domain Resolution**: `api.aishub.net` does not resolve
2. **Website Accessible**: `www.aishub.net` works (Status 200)
3. **API Endpoint**: Actual API endpoint structure needs verification

### **Possible Solutions**
1. **Check Documentation**: Verify actual API endpoint from https://www.aishub.net/api
2. **Alternative Endpoint**: May use different subdomain or path
3. **Data Download**: May use file download instead of REST API

### **Current Configuration**
- **Base URL**: `https://www.aishub.net` (updated from api.aishub.net)
- **Endpoint**: `/api/v1/vessels` (needs verification)
- **Authentication**: API key required (needs to be obtained)

### **Next Steps**
1. Visit https://www.aishub.net/api to get actual API documentation
2. Verify endpoint structure
3. Test with actual API key
4. Update connector if needed

**Status**: ⚠️ **NEEDS API KEY AND ENDPOINT VERIFICATION**

---

## ⚠️ EITI API - NEEDS ALTERNATIVE APPROACH

### **Test Results**
```
❌ All tested endpoints: 404 Not Found
⚠️  No REST API endpoints found
```

### **Issues Found**
1. **No REST API**: All tested endpoint combinations return 404
2. **Website Structure**: EITI website accessible but no API endpoints
3. **Data Format**: EITI likely uses data downloads instead of REST API

### **Possible Solutions**
1. **Data Downloads**: EITI may provide data as CSV/Excel downloads
2. **Web Scraping**: May need to scrape data from EITI website
3. **Different Service**: May use different service for API access

### **Current Configuration**
- **Base URL**: `https://api.eiti.org/api/v2` (may be incorrect)
- **Endpoint**: `/payments` (not found)
- **Authentication**: Unknown

### **Recommendation**
EITI connector may need to be converted to:
1. **Data Downloader**: Download CSV/Excel files from EITI website
2. **Web Scraper**: Scrape data from EITI data portal
3. **Alternative API**: Find if EITI uses different API service

**Status**: ⚠️ **NEEDS ALTERNATIVE APPROACH** (likely data download or web scraping)

---

## 📝 Test Scripts Created

1. **`test_aishub_api.py`** - Tests AISHub API endpoints
2. **`test_eiti_api.py`** - Tests EITI API endpoints
3. **`test_lei_api.py`** - Tests LEI (GLEIF) API endpoints ✅

---

## ✅ Fixes Applied

### **1. LEI Connector**
- ✅ Updated base_url in config
- ✅ Added Accept header for JSON:API format
- ✅ Fixed filter parameter format
- ✅ Tested and verified working

### **2. AISHub Connector**
- ✅ Updated base_url to www.aishub.net
- ⚠️ Endpoint structure still needs verification

### **3. EITI Connector**
- ⚠️ No changes - endpoint not found
- ⚠️ May need complete redesign (data download/scraping)

---

## 🎯 Next Steps

### **Immediate Actions**
1. ✅ **LEI**: Connector updated and verified (sync works)
2. ⚠️ **AISHub**: Get API key and verify endpoint structure
3. ⚠️ **EITI**: Research data download/scraping approach

### **Recommended Actions**
1. **Get AISHub API Key**: Visit https://www.aishub.net/api
2. **Research EITI Data**: Check https://eiti.org/data for download options
3. **Fix Async HTTP Client**: Address connection issues for all connectors

---

## 📊 Verification Status

| Connector | Status | Endpoint | Auth | Notes |
|-----------|--------|----------|------|-------|
| LEI (GLEIF) | ✅ Working | Verified | None | Sync works, async needs fix |
| AISHub | ⚠️ Unknown | Needs verification | API Key | Domain issue, need docs |
| EITI | ❌ No API | Not found | Unknown | May need download/scraping |

---

## ✅ Phase 2 Summary

**Completed:**
- ✅ Created test scripts for all three APIs
- ✅ Verified LEI (GLEIF) API endpoint
- ✅ Fixed LEI connector configuration
- ✅ Updated AISHub base URL
- ✅ Documented findings

**Remaining:**
- ⚠️ AISHub needs API key and endpoint verification
- ⚠️ EITI needs alternative approach (download/scraping)
- ⚠️ Async HTTP client connection issues need addressing

**Status**: Phase 2 partially complete - LEI verified, AISHub and EITI need further work



