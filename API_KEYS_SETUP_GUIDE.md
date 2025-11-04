# 🔑 API Keys Setup Guide for Voryn TRUE Revenue Pipeline

## 📋 **REQUIRED API KEYS**

### **1. EIA (Energy Information Administration) - FREE**
- **URL**: https://www.eia.gov/opendata/
- **Steps**:
  1. Go to https://www.eia.gov/opendata/
  2. Click "Register for API Key"
  3. Fill out the form with your email
  4. Check your email for the API key
- **Rate Limit**: 5,000 requests per day
- **Key**: `EIA_API_KEY=your_eia_key_here`

### **2. UN Comtrade - FREE**
- **URL**: https://comtrade.un.org/data/
- **Steps**:
  1. Go to https://comtrade.un.org/data/
  2. Click "Register" in the top right
  3. Fill out the registration form
  4. Check your email for the API key
- **Rate Limit**: 100 requests per hour
- **Key**: `COMTRADE_API_KEY=your_comtrade_key_here`

### **3. UK Companies House - FREE**
- **URL**: https://developer.company-information.service.gov.uk/
- **Steps**:
  1. Go to https://developer.company-information.service.gov.uk/
  2. Click "Get started"
  3. Create an account
  4. Generate an API key
- **Rate Limit**: 600 requests per 5 minutes
- **Key**: `UKCH_API_KEY=your_ukch_key_here`

### **4. AISHub - FREE**
- **URL**: https://www.aishub.net/api
- **Steps**:
  1. Go to https://www.aishub.net/api
  2. Click "Get API Key"
  3. Register with email
  4. Get your API key
- **Rate Limit**: 10,000 requests per day
- **Key**: `AISHUB_API_KEY=your_aishub_key_here`

### **5. Alpha Vantage - FREE**
- **URL**: https://www.alphavantage.co/support/#api-key
- **Steps**:
  1. Go to https://www.alphavantage.co/support/#api-key
  2. Enter your email
  3. Click "Get Free API Key"
  4. Check your email for the key
- **Rate Limit**: 5 requests per minute, 500 per day
- **Key**: `ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here`

### **6. SEC EDGAR - FREE (Email Required)**
- **URL**: https://www.sec.gov/edgar/sec-api-documentation
- **Steps**:
  1. No registration needed
  2. Just provide a valid email for identification
  3. Use your company email
- **Rate Limit**: 10 requests per second
- **Key**: `SEC_EMAIL=your_email@company.com`

## 🔒 **LICENSED DATA SOURCES (Optional)**

### **7. ICE (Intercontinental Exchange) - PAID**
- **URL**: https://www.theice.com/marketdata
- **Cost**: Contact for pricing
- **Key**: `LICENSED_ICE=true` (if you have a license)

### **8. Platts - PAID**
- **URL**: https://www.spglobal.com/commodityinsights/en/market-insights/platts-data
- **Cost**: Contact for pricing
- **Key**: `LICENSED_PLATTS=true` (if you have a license)

## 🚀 **QUICK SETUP**

### **Step 1: Create .env file**
```bash
# Copy the template
cp env_template.txt .env
```

### **Step 2: Fill in your API keys**
```bash
# Edit the .env file with your actual keys
EIA_API_KEY=eia_1234567890abcdef
COMTRADE_API_KEY=comtrade_abcdef123456
UKCH_API_KEY=ukch_12345678-1234-1234-1234-123456789012
AISHUB_API_KEY=aishub_1234567890abcdef
ALPHA_VANTAGE_API_KEY=alpha_vantage_1234567890abcdef
SEC_EMAIL=your_email@company.com
```

### **Step 3: Test the setup**
```bash
python test_system.py
```

## 📊 **API KEY STATUS CHECK**

The system will show you which API keys are missing:
```
API key not found for UN_COMTRADE (env: COMTRADE_API_KEY)
API key not found for EIA (env: EIA_API_KEY)
Licensed access not enabled for ICE (env: LICENSED_ICE)
Licensed access not enabled for PLATTS (env: LICENSED_PLATTS)
API key not found for AISHUB (env: AISHUB_API_KEY)
API key not found for UKCH (env: UKCH_API_KEY)
API key not found for ALPHA_VANTAGE (env: ALPHA_VANTAGE_API_KEY)
```

## 🎯 **PRIORITY ORDER**

### **Essential (Get These First):**
1. **EIA** - Oil production data
2. **COMTRADE** - Trade data
3. **SEC_EMAIL** - Revenue labels

### **Important (Get These Next):**
4. **UKCH** - Company data
5. **AISHUB** - Vessel tracking
6. **ALPHA_VANTAGE** - Financial data

### **Optional (Only if You Have Licenses):**
7. **ICE** - Commodity prices
8. **PLATTS** - Price assessments

## 🔧 **TROUBLESHOOTING**

### **Common Issues:**
1. **API Key Not Working**: Check for typos, ensure no extra spaces
2. **Rate Limited**: Wait for the rate limit to reset
3. **Invalid Key**: Re-generate the key from the provider
4. **Email Not Verified**: Check your email and verify the account

### **Test Individual Sources:**
```bash
# Test EIA
curl "https://api.eia.gov/v2/petroleum/sum/sndw/data/?api_key=YOUR_KEY"

# Test Comtrade
curl "https://comtrade.un.org/api/v1/odata/Codelists?api_key=YOUR_KEY"

# Test UK Companies House
curl "https://api.company-information.service.gov.uk/company/00000006" -H "Authorization: YOUR_KEY"
```

## 📈 **EXPECTED RESULTS**

Once all API keys are set up, you should see:
```
✅ EIA: Connected
✅ COMTRADE: Connected  
✅ UKCH: Connected
✅ AISHUB: Connected
✅ ALPHA_VANTAGE: Connected
✅ SEC_EDGAR: Connected
⚠️ ICE: Licensed access required
⚠️ PLATTS: Licensed access required
```

## 🎉 **SUCCESS!**

With all API keys configured, your TRUE Revenue Pipeline will have access to:
- **17 data sources** for comprehensive analysis
- **Real-time data** from multiple APIs
- **Enhanced accuracy** in revenue estimation
- **Production-grade** monitoring and logging

**Total Cost: $0 (all essential APIs are free!)**


