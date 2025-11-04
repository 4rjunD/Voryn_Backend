"""
Demo script for Voryn real data ingestion pipeline.
Shows how to use the UN Comtrade connector to fetch real trade data.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path

from .config import IngestionConfig
from .provenance import ProvenanceTracker
from .discoverers.comtrade import ComtradeDiscoverer
from .mappers.trade_data import TradeDataMapper

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def demo_comtrade_ingestion():
    """Demonstrate Comtrade data ingestion for African oil & gas trade."""
    
    print("🌍 Voryn Real Data Ingestion Demo")
    print("=" * 50)
    print("Fetching real trade data from UN Comtrade API...")
    print()
    
    # Initialize components
    config = IngestionConfig()
    provenance_tracker = ProvenanceTracker()
    mapper = TradeDataMapper()
    
    # Start ingestion run
    run_id = provenance_tracker.start_run(
        source='comtrade',
        notes='Demo: African oil & gas trade data'
    )
    
    print(f"📊 Ingestion Run ID: {run_id}")
    print()
    
    try:
        # Get Comtrade configuration
        comtrade_config = config.get_source_config('comtrade')
        print(f"🔧 Comtrade Configuration:")
        print(f"   Base URL: {comtrade_config.base_url}")
        print(f"   Rate Limit: {comtrade_config.rate_limit} req/s")
        print(f"   Active: {comtrade_config.active}")
        print()
        
        # Initialize discoverer
        discoverer = ComtradeDiscoverer(
            config=comtrade_config.__dict__,
            provenance_tracker=provenance_tracker
        )
        
        # Define parameters for African oil & gas trade
        reporter_countries = ['NGA', 'GHA', 'KEN', 'ZAF', 'EGY', 'MAR']  # African countries
        hs_codes = ['270900', '271000']  # Crude and refined petroleum
        start_date = '2023-01'
        end_date = '2023-12'
        
        print(f"🎯 Target Countries: {', '.join(reporter_countries)}")
        print(f"🛢️  HS Codes: {', '.join(hs_codes)}")
        print(f"📅 Date Range: {start_date} to {end_date}")
        print()
        
        # Discover trade flows
        print("🔍 Discovering trade flows...")
        trade_flows = await discoverer.discover_trade_flows(
            reporter_countries=reporter_countries,
            hs_codes=hs_codes,
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"✅ Discovered {len(trade_flows)} trade flows")
        print()
        
        if trade_flows:
            # Show sample data
            print("📋 Sample Trade Flows:")
            for i, flow in enumerate(trade_flows[:3]):  # Show first 3
                print(f"   {i+1}. {flow['reporter_country']} -> {flow['partner_country']}")
                print(f"      {flow['trade_flow']} {flow['hs_code']}: ${flow['trade_value_usd']:,.0f}")
                print(f"      Quantity: {flow['quantity_kg']:,.0f} kg")
                print()
            
            if len(trade_flows) > 3:
                print(f"   ... and {len(trade_flows) - 3} more records")
                print()
            
            # Create provenance record
            provenance = discoverer.create_provenance(
                run_id=run_id,
                source_url='https://comtradeapi.un.org/data/get',
                raw_blob_path=None
            )
            
            # Map to Voryn schema
            print("🔄 Mapping to Voryn schema...")
            mapped_records = mapper.map_comtrade_data(trade_flows, provenance.to_dict())
            
            print(f"✅ Mapped {len(mapped_records)} records to Voryn schema")
            print()
            
            # Create summary statistics
            summary = mapper.create_summary_statistics(mapped_records)
            
            print("📊 Summary Statistics:")
            print(f"   Total Records: {summary['total_records']:,}")
            print(f"   Total Value: ${summary['total_value_usd']:,.0f}")
            print(f"   Total Quantity: {summary['total_quantity_kg']:,.0f} kg")
            print(f"   Import Records: {summary['import_records']:,}")
            print(f"   Export Records: {summary['export_records']:,}")
            print()
            
            print("🌍 Country Distribution:")
            for country, count in summary['country_distribution'].items():
                print(f"   {country}: {count:,} records")
            print()
            
            print("🛢️  HS Code Distribution:")
            for hs_code, count in summary['hs_code_distribution'].items():
                product_name = discoverer.OIL_HS_CODES.get(hs_code, 'Unknown')
                print(f"   {hs_code} ({product_name}): {count:,} records")
            print()
            
            # Save sample data to file
            output_file = Path("demo_trade_data.json")
            with open(output_file, 'w') as f:
                json.dump(mapped_records[:10], f, indent=2, default=str)  # Save first 10 records
            
            print(f"💾 Saved sample data to: {output_file}")
            print()
            
            # Complete the run
            provenance_tracker.complete_run(
                run_id=run_id,
                records_processed=len(mapped_records),
                records_failed=0
            )
            
            print("✅ Demo completed successfully!")
            print(f"📈 Processed {len(mapped_records)} records")
            print(f"🆔 Run ID: {run_id}")
            
        else:
            print("⚠️  No trade flows found for the specified parameters")
            print("   This might be due to:")
            print("   - API rate limits")
            print("   - No data available for the date range")
            print("   - Network connectivity issues")
            
            # Fail the run
            provenance_tracker.fail_run(run_id, "No data found")
    
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        provenance_tracker.fail_run(run_id, str(e))
        print(f"❌ Demo failed: {e}")
        raise


async def demo_available_sources():
    """Demonstrate checking available data sources."""
    
    print("🔍 Available Data Sources Demo")
    print("=" * 40)
    
    config = IngestionConfig()
    
    # Check Comtrade configuration
    comtrade_config = config.get_source_config('comtrade')
    print(f"📊 UN Comtrade:")
    print(f"   Active: {comtrade_config.active}")
    print(f"   Rate Limit: {comtrade_config.rate_limit} req/s")
    print(f"   Legal Terms: {comtrade_config.legal_terms}")
    print()
    
    # Check all active sources
    active_sources = config.get_all_active_sources()
    print(f"✅ Active Sources: {list(active_sources.keys())}")
    print()
    
    # Show configuration summary
    print("⚙️  Configuration Summary:")
    print(f"   Total Sources: {len(config.sources)}")
    print(f"   Active Sources: {len(active_sources)}")
    print(f"   Storage Path: {config.storage_config['raw_data_path']}")
    print(f"   Cache Path: {config.storage_config['cache_path']}")
    print()


async def main():
    """Main demo function."""
    
    print("🚀 Voryn Real Data Ingestion Pipeline Demo")
    print("=" * 60)
    print()
    
    try:
        # Demo 1: Check available sources
        await demo_available_sources()
        
        # Demo 2: Run Comtrade ingestion
        await demo_comtrade_ingestion()
        
        print("🎉 All demos completed successfully!")
        print()
        print("Next steps:")
        print("1. Set up your API keys in .env file")
        print("2. Run: python -m ingest_real.cli comtrade --countries NGA")
        print("3. Start Celery workers for scheduled ingestion")
        print("4. Check the README.md for more examples")
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        print("Check the logs above for details")


if __name__ == '__main__':
    asyncio.run(main())
