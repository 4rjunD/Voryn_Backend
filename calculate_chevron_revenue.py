#!/usr/bin/env python3
"""Calculate Chevron's estimated revenue using physics prior"""

# Chevron 2023 Real Data (from SEC EDGAR 10-K)
volume_bbl = 3_065_000 * 365  # 1,118,725,000 barrels/year
price_usd_bbl = 72.50  # Average realized price
netback_factor = 0.80  # 80% for international companies

# Physics Prior Calculation
estimated_revenue = volume_bbl * price_usd_bbl * netback_factor

# Actual Total Revenue from SEC
actual_total_revenue = 200_949_000_000

print("=" * 70)
print("CHEVRON 2023 ESTIMATED REVENUE")
print("=" * 70)
print()
print(f"Production Volume: {volume_bbl:,.0f} barrels/year")
print(f"Price per Barrel: ${price_usd_bbl:.2f}")
print(f"Netback Factor: {netback_factor} (80%)")
print()
print("Calculation:")
print(f"  Revenue = {volume_bbl:,.0f} × ${price_usd_bbl:.2f} × {netback_factor}")
print(f"  Revenue = ${estimated_revenue:,.0f}")
print()
print(f"Estimated Revenue: ${estimated_revenue:,.0f}")
print(f"  Which is: ${estimated_revenue/1_000_000_000:.2f} billion")
print()
print("=" * 70)
print("COMPARISON WITH ACTUAL SEC DATA")
print("=" * 70)
print()
print(f"Physics Prior (Production Revenue Only): ${estimated_revenue:,.0f}")
print(f"Actual Total Revenue (SEC EDGAR):       ${actual_total_revenue:,.0f}")
print(f"Difference:                              ${actual_total_revenue - estimated_revenue:,.0f}")
print()
print("Why the difference?")
print("  • Physics prior estimates OIL PRODUCTION revenue only")
print("  • Actual total includes: refining, chemicals, other operations")
print("  • For tax gap analysis, we focus on production revenue")
print()
print("=" * 70)
print("WHAT SHOULD BE DISPLAYED IN FRONTEND")
print("=" * 70)
print()
print(f"Estimated Revenue: ${estimated_revenue:,.0f}")
print(f"Data Year: 2023")
print(f"Data Source: SEC EDGAR 10-K Filing 2023")
print(f"Volume Used: {volume_bbl/1_000_000:.2f} million barrels")
print(f"Price Used: ${price_usd_bbl:.2f}/bbl")
print()


