#!/usr/bin/env python3
"""Test real Chevron data calculation"""

from data.company_real_data import get_company_data

chevron_data = get_company_data('Chevron', 2023)

if chevron_data:
    volume_bbl = chevron_data.get("production_bbl_annual", 0)
    price_usd_bbl = chevron_data.get("price_realized_usd_bbl", 72.5)
    netback_factor = 0.80
    estimated_revenue = volume_bbl * price_usd_bbl * netback_factor
    
    print("=" * 70)
    print("REAL CHEVRON DATA (2023)")
    print("=" * 70)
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
    print(f"Data Source: {chevron_data.get('data_source', 'SEC EDGAR')}")
    print("=" * 70)
else:
    print("ERROR: Could not load Chevron data")


