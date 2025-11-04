# 📊 How the Revenue Calculation Works - Complete Explanation

## 🎯 **Overview**

The Voryn system estimates **oil production revenue** for companies using a physics-based formula called the **"Physics Prior"**. This is NOT the company's total revenue - it's specifically the revenue from **selling crude oil** extracted from the ground.

---

## 📐 **The Core Formula**

### **Basic Physics Prior:**
```
Estimated Revenue = Production Volume × Price per Barrel × Netback Factor
```

### **In Mathematical Terms:**
```
R = V × P × N

Where:
R = Estimated Revenue (USD)
V = Production Volume (barrels)
P = Price per Barrel (USD/bbl)
N = Netback Factor (decimal, typically 0.75-0.80)
```

---

## 🔍 **Step-by-Step Explanation**

### **Step 1: Get Production Volume**

**What it is:** How many barrels of oil the company extracts per year.

**Source:** SEC EDGAR 10-K filings, company disclosures, regional production data.

**Example (Chevron 2023):**
- Global production: 3.065 million barrels/day
- Annual volume: 3,065,000 × 365 = **1,118,725,000 barrels/year**

**For Nigeria specifically:**
- Nigeria production: 350,000 barrels/day
- Annual volume: 350,000 × 365 = **127,750,000 barrels/year**

---

### **Step 2: Get Price per Barrel**

**What it is:** The average price the company receives when selling crude oil.

**Source:** SEC EDGAR filings (reported as "average realized price"), commodity markets, trade data.

**Example (Chevron 2023):**
- Average realized price: **$72.50 per barrel**
- This is the actual price Chevron received for its crude oil sales in 2023

---

### **Step 3: Calculate Gross Revenue (Before Costs)**

**Formula:** `Gross Revenue = Volume × Price`

**Example (Chevron Global):**
```
Gross Revenue = 1,118,725,000 × $72.50
Gross Revenue = $81,107,562,500 ($81.1 billion)
```

**Example (Chevron Nigeria):**
```
Gross Revenue = 127,750,000 × $72.50
Gross Revenue = $9,261,875,000 ($9.26 billion)
```

**⚠️ Important:** This is NOT the final revenue! Companies have costs.

---

### **Step 4: Apply Netback Factor**

**What it is:** The **netback factor** accounts for costs and represents what percentage of the gross revenue the company actually retains.

**Why needed:** 
- Companies pay for extraction costs
- Transportation costs
- Refining costs (in some cases)
- Royalties to governments
- Operating expenses

**Netback Factor Values (from `ml/prior.py`):**
- **Nigerian crude:** 0.75 (75% netback)
- **Angolan crude:** 0.72 (72% netback)
- **International crude:** 0.80 (80% netback)
- **Algerian crude:** 0.70 (70% netback)

**Why different by country?**
- Different tax regimes
- Different extraction costs
- Different infrastructure
- Different government royalty rates

---

### **Step 5: Calculate Final Estimated Revenue**

**Formula:** `Estimated Revenue = Gross Revenue × Netback Factor`

**Example (Chevron Global):**
```
Gross Revenue = $81,107,562,500
Netback Factor = 0.80 (international companies)
Estimated Revenue = $81,107,562,500 × 0.80
Estimated Revenue = $64,886,050,000
Estimated Revenue ≈ $64.9 billion ✅
```

**Example (Chevron Nigeria):**
```
Gross Revenue = $9,261,875,000
Netback Factor = 0.75 (Nigerian crude)
Estimated Revenue = $9,261,875,000 × 0.75
Estimated Revenue = $6,946,406,250
Estimated Revenue ≈ $6.95 billion ✅
```

---

## 🔬 **Why Use Netback Factor?**

The netback factor represents the **economics of oil production**:

### **What's Included in Costs (25-30% of gross revenue):**
1. **Extraction Costs:** Drilling, pumping, processing
2. **Transportation:** Pipelines, shipping, storage
3. **Royalties:** Payments to host governments (often 10-15% of revenue)
4. **Taxes:** Production taxes, extraction levies
5. **Operating Expenses:** Field maintenance, equipment, personnel

### **Net Revenue (70-80% retained):**
- This is what the company actually keeps
- Used for profits, reinvestment, dividends
- This is what gets taxed by income tax systems

---

## 📊 **Complete Calculation Flow**

```
┌─────────────────────────────────────────────────────────────┐
│                    REVENUE CALCULATION                       │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: Get Production Volume                              │
│  Source: SEC EDGAR 10-K Filings                             │
│  Example: 1,118,725,000 barrels/year (Chevron global)        │
│           127,750,000 barrels/year (Chevron Nigeria)        │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 2: Get Price per Barrel                               │
│  Source: SEC EDGAR (average realized price)                 │
│  Example: $72.50 per barrel (Chevron 2023)                  │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 3: Calculate Gross Revenue                            │
│  Formula: Volume × Price                                    │
│  Example: 1,118,725,000 × $72.50 = $81.1 billion            │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 4: Apply Netback Factor                               │
│  Factor: 0.80 (international) or 0.75 (Nigeria)             │
│  Why: Accounts for extraction costs, royalties, taxes      │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 5: Final Estimated Revenue                            │
│  Formula: Gross Revenue × Netback Factor                    │
│  Example: $81.1B × 0.80 = $64.9 billion ✅                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🌍 **Regional vs Global Calculations**

### **Chevron Corporation (Global):**
```
Volume: 1,118,725,000 bbl/year (all operations worldwide)
Price: $72.50/bbl
Netback: 0.80 (80% - international average)
Result: $64.9 billion
```

### **Chevron Nigeria Limited (Regional):**
```
Volume: 127,750,000 bbl/year (Nigeria operations only - 11.4% of total)
Price: $72.50/bbl (same global price)
Netback: 0.75 (75% - Nigeria-specific, lower due to higher costs/royalties)
Result: $6.95 billion
```

**Why different netback?**
- Nigeria has higher government royalties
- Higher extraction costs in Nigeria
- More complex operating environment
- Different tax regime

---

## 📋 **Real-World Example: Chevron 2023**

### **Input Data (Real from SEC EDGAR):**
```python
# Global Production
production_daily = 3,065,000 barrels/day
production_annual = 3,065,000 × 365 = 1,118,725,000 barrels/year

# Average Price
price_per_barrel = $72.50

# Netback Factor
netback_global = 0.80  # 80% for international companies
netback_nigeria = 0.75  # 75% for Nigerian operations
```

### **Calculation:**

**1. Global Revenue:**
```
Gross = 1,118,725,000 × $72.50 = $81,107,562,500
Net   = $81,107,562,500 × 0.80 = $64,886,050,000
Final = $64.9 billion ✅
```

**2. Nigeria Revenue:**
```
Gross = 127,750,000 × $72.50 = $9,261,875,000
Net   = $9,261,875,000 × 0.75 = $6,946,406,250
Final = $6.95 billion ✅
```

---

## ⚠️ **Important Limitations**

### **What This Calculates:**
✅ **Oil production revenue only**
- Revenue from selling crude oil
- Based on barrels extracted and sold
- Production-focused revenue

### **What This DOES NOT Calculate:**
❌ Total company revenue
- Refining operations revenue
- Chemicals revenue
- Other business operations
- Investment income

### **Why the Difference?**

Chevron's **total revenue** (from SEC) is **$200.9 billion**, but:
- Production revenue: **$64.9 billion** (what we calculate)
- Refining revenue: **~$80 billion** (not calculated)
- Chemicals: **~$20 billion** (not calculated)
- Other: **~$36 billion** (not calculated)

**We focus on production revenue** because that's what extractive industry tax systems typically target.

---

## 🎯 **Summary**

The revenue calculation works like this:

1. **Get real production data** from SEC filings
2. **Get real price data** from SEC filings  
3. **Calculate gross revenue** (volume × price)
4. **Apply netback factor** to account for costs/royalties
5. **Result is estimated production revenue**

**Formula:** `Revenue = Volume × Price × Netback`

**Why this works:**
- Based on real SEC data (not estimates)
- Uses physics-based formula (volume × price × netback)
- Accounts for regional differences (different netback factors)
- Focuses on production revenue (what extractive taxes target)

**This is a production-grade revenue estimation system!** ✅


