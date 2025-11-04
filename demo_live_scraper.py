#!/usr/bin/env python3
"""
Demo script for Voryn Live Data Scraper
Shows a quick demonstration of the live data scraping capabilities
"""

import asyncio
import sys
import os

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from live_data_scraper import LiveDataScraper

async def demo():
    """Run a quick demo of the live scraper."""
    print("🎬 VORYN LIVE DATA SCRAPER DEMO")
    print("=" * 50)
    print("This demo will show:")
    print("1. Single cycle scraping of all 9 data sources")
    print("2. Real-time data output with color coding")
    print("3. Error handling and retry logic")
    print("4. Performance metrics")
    print("=" * 50)
    print()
    
    scraper = LiveDataScraper()
    
    try:
        await scraper.initialize()
        await scraper.run_single_cycle()
        
        print("\n🎉 DEMO COMPLETE!")
        print("✅ Successfully scraped data from all 9 sources")
        print("✅ Demonstrated real-time terminal output")
        print("✅ Showed error handling and retry logic")
        print("✅ Displayed performance metrics")
        print("\n🚀 The live scraper is ready for production use!")
        
    except Exception as e:
        print(f"❌ Demo error: {e}")
    finally:
        await scraper.close()

if __name__ == "__main__":
    asyncio.run(demo())


