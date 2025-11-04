# 📊 Current Input Values Used in Revenue Calculation

## ✅ **Exact Input Values Currently Used**

This document shows the **exact input values** the system uses to calculate revenue for Chevron.

---

## 🌍 **Chevron Corporation (Global Operations)**

### **Input Values:**

| Input Parameter | Value | Source | Location in Code |
|----------------|-------|--------|------------------|
| **Production Volume** | **1,118,725,000** barrels/year | SEC EDGAR 10-K Filing 2023 | `data/company_real_data.py` line 19 |
| **Production Daily** | **3,065,000** barrels/day | SEC EDGAR 10-K Filing 2023 | `data/company_real_data.py` line 18 |
| **Price per Barrel** | **$72.50** USD/bbl | SEC EDGAR (average realized price) | `data/company_real_data.py` line 20 |
| **Netback Factor** | **0.80** (80%) | Physics prior (international companies) | `app_mvp_fixed.py` line 584 |
| **Year** | **2023** | SEC filing year | `data/company_real_data.py` line 16 |
| **Data Source** | SEC EDGAR 10-K Filing 2023 | Official SEC filing | `data/company_real_data.py` line 24 |

### **Code Location:**
- **File:** `app_mvp_fixed.py`
- **Lines:** 579-585

```python
chevron_data = get_company_data("Chevron", 2023)
volume_bbl = chevron_data.get("production_bbl_annual", 0)  # = 1,118,725,000
price_usd_bbl = chevron_data.get("price_realized_usd_bbl", 72.5)  # = 72.5
netback_factor = 0.80  # = 0.80 (80%)
estimated_revenue = volume_bbl * price_usd_bbl * netback_factor
```

### **Calculation:**
```
Estimated Revenue = 1,118,725,000 × $72.50 × 0.80
Estimated Revenue = $64,886,050,000
Estimated Revenue ≈ $64.9 billion ✅
```

---

## 🇳🇬 **Chevron Nigeria Limited (Nigeria Operations Only)**

### **Input Values:**

| Input Parameter | Value | Source | Location in Code |
|----------------|-------|--------|------------------|
| **Production Volume** | **127,750,000** barrels/year | Company disclosures | `data/company_real_data.py` line 54 |
| **Production Daily** | **350,000** barrels/day | Company disclosures | `data/company_real_data.py` line 53 |
| **Percentage of Total** | **11.4%** | Calculated | `data/company_real_data.py` line 55 |
| **Price per Barrel** | **$72.50** USD/bbl | Same as global (SEC EDGAR) | `app_mvp_fixed.py` line 656 |
| **Netback Factor** | **0.75** (75%) | Physics prior (Nigerian crude) | `app_mvp_fixed.py` line 655 |
| **Year** | **2023** | Same as global | Inherited |
| **Data Source** | Company disclosures, industry reports | Regional data | `data/company_real_data.py` line 56 |

### **Code Location:**
- **File:** `app_mvp_fixed.py`
- **Lines:** 651-656

```python
chevron_base = COMPANY_DATABASE.get("Chevron", {})
nigeria_region_data = chevron_base.get("regions", {}).get("nigeria", {})
nigeria_volume = nigeria_region_data.get("production_bbl_annual", ...)  # = 127,750,000
nigeria_netback_factor = 0.75  # = 0.75 (75%)
nigeria_revenue = nigeria_volume * price_usd_bbl * nigeria_netback_factor
```

### **Calculation:**
```
Estimated Revenue = 127,750,000 × $72.50 × 0.75
Estimated Revenue = $6,946,406,250
Estimated Revenue ≈ $6.95 billion ✅
```

---

## 📋 **Complete Input Values Summary**

### **For Chevron Corporation (Global):**
```
Volume:     1,118,725,000 bbl/year
Price:      $72.50/bbl
Netback:    0.80 (80%)
Formula:    Revenue = Volume × Price × Netback
Result:     $64.9 billion
```

### **For Chevron Nigeria Limited:**
```
Volume:     127,750,000 bbl/year (11.4% of global)
Price:      $72.50/bbl (same as global)
Netback:    0.75 (75% - Nigeria-specific)
Formula:    Revenue = Volume × Price × Netback
Result:     $6.95 billion
```

---

## 📍 **Where These Values Come From**

### **1. Production Volume**
- **Source File:** `data/company_real_data.py`
- **Global:** Line 18-19 (calculated: 3,065,000 × 365)
- **Nigeria:** Line 53-54 (calculated: 350,000 × 365)
- **Original Source:** SEC EDGAR 10-K Filing 2023

### **2. Price per Barrel**
- **Source File:** `data/company_real_data.py`
- **Line:** 20
- **Value:** `price_realized_usd_bbl = 72.5`
- **Original Source:** SEC EDGAR 10-K Filing 2023 (reported as "average realized price")

### **3. Netback Factor**
- **Global:** Hardcoded in `app_mvp_fixed.py` line 584: `0.80`
- **Nigeria:** Hardcoded in `app_mvp_fixed.py` line 655: `0.75`
- **Source:** Physics prior model (industry standard netback factors)

---

## 🔍 **Code Execution Flow**

### **Step 1: Retrieve Data**
```python
# app_mvp_fixed.py line 579
chevron_data = get_company_data("Chevron", 2023)
```
**Returns:**
```python
{
    "production_bbl_annual": 1118725000,  # From data/company_real_data.py line 19
    "production_bbl_daily": 3065000,      # From data/company_real_data.py line 18
    "price_realized_usd_bbl": 72.5,       # From data/company_real_data.py line 20
    "data_source": "SEC EDGAR 10-K Filing 2023",
    "year": 2023
}
```

### **Step 2: Extract Values**
```python
# app_mvp_fixed.py lines 582-584
volume_bbl = chevron_data.get("production_bbl_annual", 0)      # = 1,118,725,000
price_usd_bbl = chevron_data.get("price_realized_usd_bbl", 72.5)  # = 72.5
netback_factor = 0.80  # Hardcoded = 0.80
```

### **Step 3: Calculate**
```python
# app_mvp_fixed.py line 585
estimated_revenue = volume_bbl * price_usd_bbl * netback_factor
# = 1,118,725,000 × 72.5 × 0.80
# = $64,886,050,000
```

### **Step 4: Nigeria Calculation**
```python
# app_mvp_fixed.py lines 652-656
nigeria_volume = 127,750,000  # From regions.nigeria.production_bbl_annual
price_usd_bbl = 72.5          # Same as global
nigeria_netback_factor = 0.75  # Hardcoded for Nigeria
nigeria_revenue = nigeria_volume * price_usd_bbl * nigeria_netback_factor
# = 127,750,000 × 72.5 × 0.75
# = $6,946,406,250
```

---

## 📊 **Input Values Table**

| Component | Global Value | Nigeria Value | Source |
|-----------|-------------|--------------|--------|
| **Production Volume (bbl/year)** | 1,118,725,000 | 127,750,000 | SEC EDGAR / Company disclosures |
| **Production Volume (bbl/day)** | 3,065,000 | 350,000 | SEC EDGAR / Company disclosures |
| **Price per Barrel (USD/bbl)** | $72.50 | $72.50 | SEC EDGAR 10-K Filing 2023 |
| **Netback Factor** | 0.80 (80%) | 0.75 (75%) | Physics prior model |
| **Year** | 2023 | 2023 | SEC filing year |
| **Data Source** | SEC EDGAR 10-K | Company disclosures | Official filings |

---

## ✅ **Summary**

**Current Input Values:**
1. **Volume (Global):** 1,118,725,000 bbl/year
2. **Volume (Nigeria):** 127,750,000 bbl/year
3. **Price:** $72.50/bbl (both)
4. **Netback (Global):** 0.80 (80%)
5. **Netback (Nigeria):** 0.75 (75%)
6. **Year:** 2023

**All values come from:**
- SEC EDGAR 10-K Filing 2023 (for global production and price)
- Company disclosures (for Nigeria regional production)
- Physics prior model (for netback factors)

**These are the exact values currently used in the calculation!** ✅


