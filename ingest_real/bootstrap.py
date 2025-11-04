"""
Bootstrap script for Voryn real data ingestion pipeline.
Sets up the system and runs initial data ingestion.
"""

import argparse
import asyncio
import logging
from datetime import datetime, timedelta
from pathlib import Path

from .config import IngestionConfig
from .provenance import ProvenanceTracker
from .discoverers.comtrade import ComtradeDiscoverer
from .mappers.trade_data import TradeDataMapper

logger = logging.getLogger(__name__)


async def bootstrap_comtrade(sources: list, start_date: str, end_date: str):
    """Bootstrap Comtrade data ingestion."""
    
    if 'comtrade' not in sources:
        return
    
    print("🌍 Bootstrapping UN Comtrade data...")
    
    # Initialize components
    config = IngestionConfig()
    provenance_tracker = ProvenanceTracker()
    mapper = TradeDataMapper()
    
    # Start ingestion run
    run_id = provenance_tracker.start_run(
        source='comtrade',
        notes=f'Bootstrap: {start_date} to {end_date}'
    )
    
    try:
        # Get Comtrade configuration
        comtrade_config = config.get_source_config('comtrade')
        
        # Initialize discoverer
        discoverer = ComtradeDiscoverer(
            config=comtrade_config.__dict__,
            provenance_tracker=provenance_tracker
        )
        
        # Define African countries for oil & gas trade
        reporter_countries = ['NGA', 'GHA', 'KEN', 'ZAF', 'EGY', 'MAR', 'TZA', 'UGA']
        hs_codes = ['270900', '271000']  # Crude and refined petroleum
        
        print(f"   Countries: {', '.join(reporter_countries)}")
        print(f"   HS Codes: {', '.join(hs_codes)}")
        print(f"   Date Range: {start_date} to {end_date}")
        
        # Discover trade flows
        trade_flows = await discoverer.discover_trade_flows(
            reporter_countries=reporter_countries,
            hs_codes=hs_codes,
            start_date=start_date,
            end_date=end_date
        )
        
        print(f"   Discovered {len(trade_flows)} trade flows")
        
        if trade_flows:
            # Create provenance record
            provenance = discoverer.create_provenance(
                run_id=run_id,
                source_url='https://comtradeapi.un.org/data/get',
                raw_blob_path=None
            )
            
            # Map to Voryn schema
            mapped_records = mapper.map_comtrade_data(trade_flows, provenance.to_dict())
            
            print(f"   Mapped {len(mapped_records)} records to Voryn schema")
            
            # TODO: Save to database
            # This would typically involve database operations
            
            # Complete the run
            provenance_tracker.complete_run(
                run_id=run_id,
                records_processed=len(mapped_records),
                records_failed=0
            )
            
            print(f"   ✅ Comtrade bootstrap completed: {len(mapped_records)} records")
        
        else:
            print("   ⚠️  No Comtrade data found")
            provenance_tracker.fail_run(run_id, "No data found")
    
    except Exception as e:
        logger.error(f"Comtrade bootstrap failed: {e}")
        provenance_tracker.fail_run(run_id, str(e))
        print(f"   ❌ Comtrade bootstrap failed: {e}")


async def bootstrap_system(sources: list, start_date: str, end_date: str):
    """Bootstrap the entire ingestion system."""
    
    print("🚀 Voryn Real Data Ingestion Bootstrap")
    print("=" * 50)
    print(f"Sources: {', '.join(sources)}")
    print(f"Date Range: {start_date} to {end_date}")
    print()
    
    # Create necessary directories
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/cache").mkdir(parents=True, exist_ok=True)
    Path("data/provenance").mkdir(parents=True, exist_ok=True)
    
    print("📁 Created data directories")
    print()
    
    # Bootstrap each source
    if 'comtrade' in sources:
        await bootstrap_comtrade(sources, start_date, end_date)
        print()
    
    # TODO: Add other sources as they are implemented
    if 'sec' in sources:
        print("📊 SEC EDGAR bootstrap not yet implemented")
        print()
    
    if 'eia' in sources:
        print("⚡ EIA Open Data bootstrap not yet implemented")
        print()
    
    if 'eiti' in sources:
        print("💰 EITI Open Data bootstrap not yet implemented")
        print()
    
    if 'viirs' in sources:
        print("🛰️  NASA VIIRS bootstrap not yet implemented")
        print()
    
    if 'opencorporates' in sources:
        print("🏢 OpenCorporates bootstrap not yet implemented")
        print()
    
    print("✅ Bootstrap completed!")
    print()
    print("Next steps:")
    print("1. Check the data/provenance directory for run logs")
    print("2. Start Celery workers: celery -A ingest_real.tasks worker")
    print("3. Start Celery Beat: celery -A ingest_real.tasks beat")
    print("4. Use the CLI for manual operations")


def main():
    """Main bootstrap function."""
    
    parser = argparse.ArgumentParser(description='Bootstrap Voryn data ingestion')
    parser.add_argument('--sources', nargs='+', 
                       choices=['comtrade', 'sec', 'eia', 'eiti', 'viirs', 'opencorporates'],
                       default=['comtrade'],
                       help='Data sources to bootstrap')
    parser.add_argument('--start-date', default='2023-01',
                       help='Start date (YYYY-MM)')
    parser.add_argument('--end-date', default='2024-01',
                       help='End date (YYYY-MM)')
    parser.add_argument('--all', action='store_true',
                       help='Bootstrap all available sources')
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Determine sources
    if args.all:
        sources = ['comtrade', 'sec', 'eia', 'eiti', 'viirs', 'opencorporates']
    else:
        sources = args.sources
    
    # Run bootstrap
    asyncio.run(bootstrap_system(sources, args.start_date, args.end_date))


if __name__ == '__main__':
    main()
