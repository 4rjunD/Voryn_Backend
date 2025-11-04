#!/usr/bin/env python3
"""Test Chevron real data integration"""

from data.company_real_data import get_company_data

print("=" * 70)
print("CHEVRON REAL DATA TEST")
print("=" * 70)
print()

# Get Chevron 2023 data
chevron = get_company_data("Chevron", 2023)

if chevron:
    print(f"✅ Found real Chevron data for 2023")
    print()
    print(f"Company: {chevron['company_name']}")
    print(f"Ticker: {chevron.get('ticker', 'N/A')}")
    print(f"CIK: {chevron.get('cik', 'N/A')}")
    print()
    print(f"Revenue: ${chevron['revenue_usd']:,.0f}")
    print(f"Production: {chevron['production_bbl_annual']:,.0f} barrels/year")
    print(f"Daily Production: {chevron['production_bbl_daily']:,.0f} bbl/day")
    print(f"Price: ${chevron['price_realized_usd_bbl']:.2f}/bbl")
    print()
    print(f"Data Source: {chevron['data_source']}")
    print(f"Year: {chevron['year']}")
    print()
    
    # Calculate revenue using physics prior
    volume = chevron['production_bbl_annual']
    price = chevron['price_realized_usd_bbl']
    netback = 0.80  # International crude
    
    calculated_revenue = volume * price * netback
    actual_revenue = chevron['revenue_usd']
    
    print("=" * 70)
    print("CALCULATION COMPARISON")
    print("=" * 70)
    print(f"Calculated (Volume × Price × Netback):")
    print(f"  {volume:,.0f} × ${price:.2f} × {netback} = ${calculated_revenue:,.0f}")
    print()
    print(f"Actual Reported Revenue: ${actual_revenue:,.0f}")
    print()
    print(f"Difference: ${abs(calculated_revenue - actual_revenue):,.0f}")
    print(f"Difference %: {abs(calculated_revenue - actual_revenue) / actual_revenue * 100:.2f}%")
else:
    print("❌ No Chevron data found")


