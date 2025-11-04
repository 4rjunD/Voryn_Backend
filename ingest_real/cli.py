"""
Command-line interface for Voryn data ingestion.
"""

import argparse
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional

from .config import IngestionConfig
from .provenance import ProvenanceTracker
from .discoverers.comtrade import ComtradeDiscoverer
from .mappers.trade_data import TradeDataMapper

logger = logging.getLogger(__name__)


async def run_comtrade_ingestion(reporter_countries: List[str],
                               partner_countries: Optional[List[str]] = None,
                               start_date: Optional[str] = None,
                               end_date: Optional[str] = None,
                               hs_codes: Optional[List[str]] = None,
                               output_file: Optional[str] = None):
    """Run Comtrade data ingestion."""
    
    # Initialize components
    config = IngestionConfig()
    provenance_tracker = ProvenanceTracker()
    mapper = TradeDataMapper()
    
    # Start ingestion run
    run_id = provenance_tracker.start_run(
        source='comtrade',
        notes=f'CLI ingestion for {len(reporter_countries)} countries'
    )
    
    try:
        # Get Comtrade configuration
        comtrade_config = config.get_source_config('comtrade')
        
        # Initialize discoverer
        discoverer = ComtradeDiscoverer(
            config=comtrade_config.__dict__,
            provenance_tracker=provenance_tracker
        )
        
        # Set default parameters
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m')
        if end_date is None:
            end_date = datetime.now().strftime('%Y-%m')
        if hs_codes is None:
            hs_codes = ['270900', '271000']  # Crude and refined petroleum
        
        logger.info(f"Starting Comtrade ingestion:")
        logger.info(f"  Countries: {reporter_countries}")
        logger.info(f"  Date range: {start_date} to {end_date}")
        logger.info(f"  HS codes: {hs_codes}")
        
        # Discover trade flows
        trade_flows = await discoverer.discover_trade_flows(
            reporter_countries=reporter_countries,
            partner_countries=partner_countries,
            start_date=start_date,
            end_date=end_date,
            hs_codes=hs_codes
        )
        
        logger.info(f"Discovered {len(trade_flows)} trade flows")
        
        # Create provenance record
        provenance = discoverer.create_provenance(
            run_id=run_id,
            source_url='https://comtradeapi.un.org/data/get',
            raw_blob_path=None
        )
        
        # Map to Voryn schema
        mapped_records = mapper.map_comtrade_data(trade_flows, provenance.to_dict())
        
        logger.info(f"Mapped {len(mapped_records)} records to Voryn schema")
        
        # Create summary statistics
        summary = mapper.create_summary_statistics(mapped_records)
        logger.info(f"Summary: {summary}")
        
        # Save to file if specified
        if output_file:
            import json
            with open(output_file, 'w') as f:
                json.dump(mapped_records, f, indent=2)
            logger.info(f"Saved {len(mapped_records)} records to {output_file}")
        
        # Complete the run
        provenance_tracker.complete_run(
            run_id=run_id,
            records_processed=len(mapped_records),
            records_failed=0
        )
        
        logger.info(f"Completed Comtrade ingestion: {len(mapped_records)} records")
        return mapped_records
    
    except Exception as e:
        logger.error(f"Comtrade ingestion failed: {e}")
        provenance_tracker.fail_run(run_id, str(e))
        raise


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description='Voryn Data Ingestion CLI')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Comtrade command
    comtrade_parser = subparsers.add_parser('comtrade', help='Ingest UN Comtrade data')
    comtrade_parser.add_argument('--countries', nargs='+', required=True,
                               help='Reporter country codes (ISO 3-letter)')
    comtrade_parser.add_argument('--partners', nargs='+',
                               help='Partner country codes (optional)')
    comtrade_parser.add_argument('--start-date', help='Start date (YYYY-MM)')
    comtrade_parser.add_argument('--end-date', help='End date (YYYY-MM)')
    comtrade_parser.add_argument('--hs-codes', nargs='+',
                               help='HS codes to query')
    comtrade_parser.add_argument('--output', help='Output file path')
    
    # Backfill command
    backfill_parser = subparsers.add_parser('backfill', help='Backfill data for date range')
    backfill_parser.add_argument('--source', required=True,
                               choices=['comtrade', 'sec', 'eia', 'eiti', 'viirs', 'opencorporates'],
                               help='Data source to backfill')
    backfill_parser.add_argument('--start-date', required=True,
                               help='Start date (YYYY-MM)')
    backfill_parser.add_argument('--end-date', required=True,
                               help='End date (YYYY-MM)')
    backfill_parser.add_argument('--chunk-months', type=int, default=12,
                               help='Months per chunk')
    
    # Health check command
    health_parser = subparsers.add_parser('health', help='Check system health')
    
    # List sources command
    sources_parser = subparsers.add_parser('sources', help='List available data sources')
    
    args = parser.parse_args()
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    if args.command == 'comtrade':
        # Run Comtrade ingestion
        asyncio.run(run_comtrade_ingestion(
            reporter_countries=args.countries,
            partner_countries=args.partners,
            start_date=args.start_date,
            end_date=args.end_date,
            hs_codes=args.hs_codes,
            output_file=args.output
        ))
    
    elif args.command == 'backfill':
        # Run backfill (this would typically use Celery tasks)
        logger.info(f"Backfill command not yet implemented for {args.source}")
        logger.info(f"Use Celery tasks for backfill operations")
    
    elif args.command == 'health':
        # Check system health
        config = IngestionConfig()
        active_sources = config.get_all_active_sources()
        
        print("Voryn Ingestion System Health Check")
        print("=" * 40)
        print(f"Active sources: {list(active_sources.keys())}")
        print(f"Timestamp: {datetime.utcnow().isoformat()}")
        
        for source_name, source_config in active_sources.items():
            print(f"\n{source_name}:")
            print(f"  Active: {source_config.active}")
            print(f"  Rate limit: {source_config.rate_limit} req/s")
            print(f"  Base URL: {source_config.base_url}")
    
    elif args.command == 'sources':
        # List available sources
        config = IngestionConfig()
        all_sources = config.sources
        
        print("Available Data Sources")
        print("=" * 30)
        
        for source_name, source_config in all_sources.items():
            status = "Active" if source_config.active else "Inactive"
            print(f"\n{source_name}:")
            print(f"  Status: {status}")
            print(f"  Base URL: {source_config.base_url}")
            print(f"  Rate limit: {source_config.rate_limit} req/s")
            print(f"  Legal terms: {source_config.legal_terms}")
    
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
