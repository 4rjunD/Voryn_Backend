# 🔑 API Keys Setup - Step-by-Step Guide

## 🎯 **Priority Order: Get These First**

### **Tier 1: Essential (Get These Now)**
1. **EIA** - Oil production & pricing data
2. **UN Comtrade** - ✅ Already done (free, no key needed)
3. **SEC EDGAR** - Revenue labels (just needs email)

### **Tier 2: Important (Get These Next)**
4. **UK Companies House** - Company registry data
5. **AISHub** - Vessel tracking
6. **Alpha Vantage** - Financial data

### **Tier 3: Optional (Later)**
7. **ICE** - Paid subscription
8. **Platts** - Paid subscription

---

## 📋 **Step 1: EIA API Key**

### **Quick Steps:**
1. Go to: https://www.eia.gov/opendata/
2. Click "Register for API Key" (top right or in the API section)
3. Fill form:
   - Email address
   - First Name
   - Last Name
   - Organization
   - Phone
   - Use: Select "Research" or "Commercial"
4. Submit and check email
5. Copy your API key (long string of letters/numbers)

### **Add to .env:**
```bash
EIA_API_KEY=your_actual_eia_key_here
```

### **Test it:**
```bash
python test_eia_api.py
```

---

## 📋 **Step 2: SEC EDGAR (Email Only - Easiest!)**

### **Quick Steps:**
1. Go to: https://www.sec.gov/edgar/sec-api-documentation
2. No registration needed!
3. Just use a valid email address
4. That's it!

### **Add to .env:**
```bash
SEC_EMAIL=your_email@company.com
```

### **Note:** SEC requires you to identify yourself with an email in the User-Agent header when making requests.

---

## 📋 **Step 3: UK Companies House API Key**

### **Quick Steps:**
1. Go to: https://developer.company-information.service.gov.uk/
2. Click "Get Started" or "Create Account"
3. Register with:
   - Email
   - Password
   - Name
4. Create an Application:
   - Name: "Voryn TRUE Revenue Pipeline"
   - Generate API key
5. Copy your API key

### **Add to .env:**
```bash
UKCH_API_KEY=your_actual_ukch_key_here
```

### **Test it:**
```bash
python test_ukch_api.py
```

---

## 📋 **Step 4: AISHub API Key**

### **Quick Steps:**
1. Go to: https://www.aishub.net/api
2. Click "Get API Key"
3. Register with email
4. Check email for API key
5. Copy your API key

### **Add to .env:**
```bash
AISHUB_API_KEY=your_actual_aishub_key_here
```

---

## 📋 **Step 5: Alpha Vantage API Key**

### **Quick Steps:**
1. Go to: https://www.alphavantage.co/support/#api-key
2. Enter your email
3. Click "Get Free API Key"
4. Check email for the key
5. Copy your API key

### **Add to .env:**
```bash
ALPHA_VANTAGE_API_KEY=your_actual_alpha_vantage_key_here
```

---

## 🚀 **Quick Setup Commands**

### **Create .env file (if you don't have one):**
```bash
cp env_template.txt .env
```

### **Edit .env file and add your keys:**
```bash
# Essential APIs
EIA_API_KEY=your_eia_key_here
SEC_EMAIL=your_email@company.com

# Important APIs
UKCH_API_KEY=your_ukch_key_here
AISHUB_API_KEY=your_aishub_key_here
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here

# Optional (leave as false for now)
LICENSED_ICE=false
LICENSED_PLATTS=false
```

### **Test all keys:**
```bash
python test_system.py
```

### **Restart the server:**
```bash
python app_with_true_revenue.py
```

---

## ✅ **Checklist:**

- [ ] EIA API Key obtained and added to .env
- [ ] SEC Email configured (SEC_EMAIL in .env)
- [ ] UK Companies House API Key obtained and added to .env
- [ ] AISHub API Key obtained and added to .env
- [ ] Alpha Vantage API Key obtained and added to .env
- [ ] Tested all keys with test scripts
- [ ] Restarted server and verified no "API key not found" warnings

---

## 🎉 **Once Complete:**

You'll have:
- ✅ Real oil production data
- ✅ Real trade flow data
- ✅ Real company information
- ✅ Real revenue labels for training
- ✅ Company-specific revenue predictions

**Total Cost: $0** (all essential APIs are free!)


