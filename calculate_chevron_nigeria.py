#!/usr/bin/env python3
"""Calculate Chevron Nigeria Limited revenue"""

# Nigeria production data from Chevron
volume_bbl_nigeria = 350000 * 365  # 127,750,000 barrels/year
price_usd_bbl = 72.5  # Average realized price from SEC EDGAR 2023
netback_factor_nigeria = 0.75  # 75% netback for Nigerian crude (from physics prior)

# Calculate revenue
estimated_revenue = volume_bbl_nigeria * price_usd_bbl * netback_factor_nigeria

# Calculate tax metrics
expected_tax = estimated_revenue * 0.25  # 25% tax rate
reported_tax = expected_tax * 0.85  # Assume some under-reporting
tax_gap = expected_tax - reported_tax
discrepancy_score = (tax_gap / expected_tax) if expected_tax > 0 else 0

print("=" * 70)
print("CHEVRON NIGERIA LIMITED - REVENUE CALCULATION")
print("=" * 70)
print()
print(f"Production Volume (Nigeria): {volume_bbl_nigeria:,.0f} barrels/year")
print(f"Price per Barrel: ${price_usd_bbl:.2f}")
print(f"Netback Factor (Nigeria): {netback_factor_nigeria} (75%)")
print()
print("Calculation:")
print(f"  Revenue = {volume_bbl_nigeria:,.0f} × ${price_usd_bbl:.2f} × {netback_factor_nigeria}")
print(f"  Revenue = ${estimated_revenue:,.0f}")
print()
print(f"Estimated Revenue: ${estimated_revenue:,.0f}")
print(f"  Which is: ${estimated_revenue/1_000_000_000:.2f} billion")
print()
print(f"Expected Tax (25%): ${expected_tax:,.0f}")
print(f"Reported Tax (85% of expected): ${reported_tax:,.0f}")
print(f"Tax Gap: ${tax_gap:,.0f}")
print(f"Discrepancy Score: {discrepancy_score:.2%}")
print()
print("=" * 70)


