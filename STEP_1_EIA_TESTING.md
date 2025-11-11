# Step 1: EIA API Fix - Testing Guide

## ✅ What We Fixed

1. **Endpoint**: Changed from `/petroleum/pri/spt/data` → `/petroleum/sum/sndw/data/`
2. **Parameters**: Updated to EIA v2 API format with `facets[series][]` 
3. **Response Parsing**: Updated to handle v2 response format (YYYY-MM dates)

## 🧪 How to Test

### **Prerequisites**

1. **Get your EIA API key** (if you don't have one):
   - Go to: https://www.eia.gov/opendata/
   - Click "Register for API Key"
   - Fill out the form
   - Check your email for the API key

2. **Set the API key**:
   ```bash
   export EIA_API_KEY=C5WXAKhU1Kv76wRulH0zzFqLuofDeKg6m1oXofTB

   ```
   
   Or add it to your `.env` file:
   ```
   EIA_API_KEY=C5WXAKhU1Kv76wRulH0zzFqLuofDeKg6m1oXofTB

   ```

---

### **Test 1: Simple API Test (Quick Check)**

This tests the API endpoint directly:

```bash
python test_eia_api.py
```

**Expected Output:**
```
🔑 Testing EIA API with key: abc123...
   Status Code: 200
   ✅ API key is working!
   Sample data retrieved: 1 record(s)
   Latest value: ['2024-12', 75.5, 'PET.RWTC.D', ...]
```

**If it fails:**
- Check your API key is correct
- Check you have internet connection
- Check EIA API status (sometimes they have outages)

---

### **Test 2: Full Connector Test (Recommended)**

This tests the actual connector implementation we just fixed:

```bash
python test_eia_connector.py
```

**Expected Output:**
```
======================================================================
EIA CONNECTOR TEST
======================================================================

🔑 Testing EIA Connector with key: abc123...
✅ Connector created successfully

📊 Test 1: Fetching WTI Crude Oil prices (PET.RWTC.D)...
   ✅ Success! Retrieved 12 records
   📅 Latest record: 2024-12-01T00:00:00+00:00
   💰 Value: $75.50 USD/bbl
   🏷️  Series ID: PET.RWTC.D

📊 Test 2: Fetching multiple series...
   ✅ Success! Retrieved 24 total records
   📊 Series count: 2
   ✅ Successful series: 2

📊 Test 3: Getting current prices...
   ✅ Success! Retrieved 60 records
   📊 Series retrieved: 6
      - PET.RWTC.D: $75.50 (2024-12-01T00:00:00+00:00)
      - PET.RBRTE.D: $78.20 (2024-12-01T00:00:00+00:00)
      - PET.RNGWHHD.D: $3.25 (2024-12-01T00:00:00+00:00)

======================================================================
✅ All EIA Connector tests passed!
======================================================================
```

---

### **Test 3: Integration Test (Optional)**

Test if the connector works within the full system:

```python
# Create a test script: test_eia_integration.py
import asyncio
from ingest_real.config import get_source_registry
from ingest_real.connectors.eia import EIAConnector

async def test():
    registry = get_source_registry()
    config = registry.get_source("EIA")
    connector = EIAConnector(config)
    
    result = await connector.fetch_data(
        series_ids=["PET.RWTC.D"],
        start_date="2024-01",
        end_date="2024-12"
    )
    
    print(f"Success: {result.success}")
    print(f"Records: {len(result.data) if result.data else 0}")
    if result.data:
        print(f"First record: {result.data[0]}")

asyncio.run(test())
```

---

## 🔍 Troubleshooting

### **Issue: "EIA_API_KEY not found"**
**Solution:**
```bash
# Check if key is set
echo $EIA_API_KEY

# Set it if missing
export EIA_API_KEY=your_key_here

# Or load from .env file
source .env  # if using python-dotenv
```

---

### **Issue: "HTTP 401 Unauthorized"**
**Solution:**
- Verify your API key is correct
- Check for extra spaces or quotes
- Re-generate key from EIA website if needed

---

### **Issue: "HTTP 403 Forbidden"**
**Solution:**
- You may have hit rate limits (5,000 requests/day)
- Wait a few minutes and try again
- Check if your API key is activated

---

### **Issue: "HTTP 429 Too Many Requests"**
**Solution:**
- You've hit the rate limit
- EIA allows 5,000 requests per day
- Wait 24 hours or use a different API key

---

### **Issue: "No data returned"**
**Solution:**
- Check if the series ID is correct
- Verify date range is valid
- Try a different series ID (e.g., "PET.RWTC.D")
- Check EIA API documentation for available series

---

### **Issue: "Unexpected response format"**
**Solution:**
- EIA API might have changed
- Check the response with: `print(response.json())`
- Update the normalize_data function if needed

---

## ✅ Success Criteria

Your EIA API fix is working if:

1. ✅ `test_eia_api.py` returns status 200
2. ✅ `test_eia_connector.py` passes all 3 tests
3. ✅ Data is returned in the expected format
4. ✅ Dates are parsed correctly (YYYY-MM format)
5. ✅ Values are numeric (not strings)

---

## 📝 Next Steps

Once EIA is working:

1. ✅ **Mark this step complete**
2. ➡️ **Move to Step 2: UK Companies House API Fix**
3. 📊 **Document any issues you encountered**

---

## 🐛 Found a Bug?

If you find an issue:

1. **Check the error message** - What exactly failed?
2. **Check the API response** - Add `print(response.json())` to see raw data
3. **Check the logs** - Look for error messages
4. **Report the issue** - Include:
   - Error message
   - API key status (working/not working)
   - Response format (if available)

---

**Good luck! 🚀**




