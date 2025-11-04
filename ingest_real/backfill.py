"""
CLI utility for backfilling data ingestion
"""

import argparse
import sys
import logging
from typing import Dict, Any, Optional
from .tasks import (
    run_opec_ingest, run_jodi_ingest, run_eiti_ingest, run_lei_ingest,
    run_companies_house_ingest, run_nuprc_ingest, run_ghgrp_ingest,
    run_opensanctions_ingest, run_aishub_ingest
)

logger = logging.getLogger(__name__)

# Task mapping
TASK_MAPPING = {
    "OPEC": run_opec_ingest,
    "JODI": run_jodi_ingest,
    "EITI": run_eiti_ingest,
    "LEI": run_lei_ingest,
    "UKCH": run_companies_house_ingest,
    "NUPRC": run_nuprc_ingest,
    "GHGRP": run_ghgrp_ingest,
    "OSAN": run_opensanctions_ingest,
    "AISHUB": run_aishub_ingest
}

def run_backfill(source: str, **kwargs) -> Dict[str, Any]:
    """
    Run backfill for a specific source
    
    Args:
        source: Data source name
        **kwargs: Source-specific parameters
        
    Returns:
        Backfill results
    """
    if source not in TASK_MAPPING:
        raise ValueError(f"Unknown source: {source}. Available sources: {list(TASK_MAPPING.keys())}")
    
    task = TASK_MAPPING[source]
    logger.info(f"Starting backfill for {source} with parameters: {kwargs}")
    
    try:
        result = task.delay(**kwargs)
        logger.info(f"Backfill task {source} queued with ID: {result.id}")
        return {
            "source": source,
            "task_id": result.id,
            "status": "queued",
            "parameters": kwargs
        }
    except Exception as e:
        logger.error(f"Failed to queue backfill task for {source}: {e}")
        return {
            "source": source,
            "status": "failed",
            "error": str(e),
            "parameters": kwargs
        }

def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(description="Voryn Data Ingestion Backfill Utility")
    
    # Source selection
    parser.add_argument(
        "--source", 
        required=True, 
        choices=list(TASK_MAPPING.keys()),
        help="Data source to backfill"
    )
    
    # Common parameters
    parser.add_argument("--start-date", help="Start date (YYYY-MM format)")
    parser.add_argument("--end-date", help="End date (YYYY-MM format)")
    parser.add_argument("--start-year", type=int, help="Start year")
    parser.add_argument("--end-year", type=int, help="End year")
    parser.add_argument("--country", help="Country code or name")
    parser.add_argument("--search-term", help="Search term")
    parser.add_argument("--report-type", help="Report type")
    parser.add_argument("--facility-type", help="Facility type")
    parser.add_argument("--vessel-type", help="Vessel type")
    parser.add_argument("--port-code", help="Port code")
    parser.add_argument("--state", help="US state filter")
    parser.add_argument("--company-number", help="UK company number")
    parser.add_argument("--lei-codes", nargs="+", help="LEI codes")
    parser.add_argument("--report-url", help="Report URL")
    parser.add_argument("--entity-type", help="Entity type")
    parser.add_argument("--company-status", help="Company status")
    
    # Execution options
    parser.add_argument("--sync", action="store_true", help="Run synchronously (blocking)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be executed without running")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    # Set up logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Build parameters based on source
    params = {}
    
    if args.start_date:
        params["start_date"] = args.start_date
    if args.end_date:
        params["end_date"] = args.end_date
    if args.start_year:
        params["start_year"] = args.start_year
    if args.end_year:
        params["end_year"] = args.end_year
    if args.country:
        params["country"] = args.country
    if args.search_term:
        params["search_term"] = args.search_term
    if args.report_type:
        params["report_type"] = args.report_type
    if args.facility_type:
        params["facility_type"] = args.facility_type
    if args.vessel_type:
        params["vessel_type"] = args.vessel_type
    if args.port_code:
        params["port_code"] = args.port_code
    if args.state:
        params["state"] = args.state
    if args.company_number:
        params["company_number"] = args.company_number
    if args.lei_codes:
        params["lei_codes"] = args.lei_codes
    if args.report_url:
        params["report_url"] = args.report_url
    if args.entity_type:
        params["entity_type"] = args.entity_type
    if args.company_status:
        params["company_status"] = args.company_status
    
    # Dry run mode
    if args.dry_run:
        print(f"Dry run: Would execute {args.source} backfill with parameters:")
        for key, value in params.items():
            print(f"  {key}: {value}")
        return
    
    # Execute backfill
    try:
        if args.sync:
            # Synchronous execution
            task = TASK_MAPPING[args.source]
            result = task(**params)
            print(f"Synchronous execution completed: {result}")
        else:
            # Asynchronous execution
            result = run_backfill(args.source, **params)
            print(f"Backfill queued: {result}")
            
    except Exception as e:
        logger.error(f"Backfill execution failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()



