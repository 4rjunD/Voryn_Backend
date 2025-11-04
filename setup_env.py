#!/usr/bin/env python3
"""
Quick script to set up .env file for MVP
"""

import os
from pathlib import Path

def setup_env_file():
    """Create or update .env file with SEC_EMAIL."""
    
    env_file = Path(".env")
    
    # Check if .env exists
    existing_vars = {}
    if env_file.exists():
        print("📄 Found existing .env file")
        with open(env_file, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    existing_vars[key.strip()] = value.strip()
    
    # Set SEC_EMAIL if not set
    if 'SEC_EMAIL' not in existing_vars or not existing_vars.get('SEC_EMAIL') or existing_vars.get('SEC_EMAIL').startswith('your_'):
        email = input("\n📧 Enter your email for SEC EDGAR (or press Enter to use: tejash.gupta045@gmail.com): ").strip()
        if not email:
            email = "tejash.gupta045@gmail.com"
        
        existing_vars['SEC_EMAIL'] = email
        print(f"✅ SEC_EMAIL set to: {email}")
    else:
        print(f"✅ SEC_EMAIL already set: {existing_vars['SEC_EMAIL']}")
    
    # Write .env file
    with open(env_file, "w") as f:
        f.write("# Voryn MVP Configuration\n")
        f.write("# SEC EDGAR - Email identification (no API key needed)\n")
        f.write(f"SEC_EMAIL={existing_vars.get('SEC_EMAIL', 'tejash.gupta045@gmail.com')}\n\n")
        
        # Add other optional keys
        f.write("# Optional API Keys (add when you get them)\n")
        f.write("# EIA_API_KEY=your_eia_key_here\n")
        f.write("# UKCH_API_KEY=your_ukch_key_here\n")
        f.write("# ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here\n")
        f.write("# AISHUB_API_KEY=your_aishub_key_here\n\n")
        
        f.write("# Licensed Data Sources (set to 'true' if you have licenses)\n")
        f.write("LICENSED_ICE=false\n")
        f.write("LICENSED_PLATTS=false\n")
    
    print(f"\n✅ .env file created/updated: {env_file.absolute()}")
    print("\n💡 You can now run: python app_mvp.py")

if __name__ == "__main__":
    setup_env_file()


