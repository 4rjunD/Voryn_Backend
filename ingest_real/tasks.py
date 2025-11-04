"""
Celery Tasks for TRUE Revenue Pipeline

Implements scheduled data ingestion tasks with proper error handling,
retry logic, and monitoring.
"""

from celery import Celery
from celery.schedules import crontab
from typing import Dict, Any, List, Optional
import logging
import asyncio
from datetime import datetime, timedelta

from .config import get_source_registry
from .provenance import get_provenance_manager
from .connectors.eia import EIAConnector
from .connectors.comtrade import ComtradeConnector
from .connectors.eiti import EITIConnector
from .connectors.sec_edgar import SECEdgarConnector

logger = logging.getLogger(__name__)

# Initialize Celery
celery_app = Celery('voryn_revenue')

# Configuration
celery_app.conf.update(
    broker_url='redis://localhost:6379/0',
    result_backend='redis://localhost:6379/0',
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour
    task_soft_time_limit=3300,  # 55 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    worker_disable_rate_limits=False
)

@celery_app.task(bind=True, max_retries=3)
def ingest_eia_data(self, start_date: str = None, end_date: str = None):
    """Ingest EIA pricing data."""
    try:
        source_registry = get_source_registry()
        provenance_manager = get_provenance_manager()
        
        # Get EIA source config
        eia_config = source_registry.get_source("EIA")
        if not eia_config or not eia_config.enabled:
            logger.warning("EIA source not enabled")
            return {"status": "skipped", "reason": "source_disabled"}
        
        # Create connector
        connector = EIAConnector(eia_config)
        
        # Create ingestion run
        run_id = provenance_manager.create_ingestion_run("EIA data ingestion")
        connector.set_run_id(run_id)
        
        # Fetch data
        result = asyncio.run(connector.fetch_data(
            start_date=start_date,
            end_date=end_date
        ))
        
        if result.success:
            logger.info(f"EIA ingestion successful: {len(result.data)} records")
            provenance_manager.complete_ingestion_run(run_id, {
                "records_ingested": len(result.data),
                "status": "success"
            })
            return {"status": "success", "records": len(result.data)}
        else:
            logger.error(f"EIA ingestion failed: {result.error}")
            return {"status": "failed", "error": result.error}
    
    except Exception as e:
        logger.error(f"EIA ingestion error: {e}")
        raise self.retry(countdown=60, exc=e)

@celery_app.task(bind=True, max_retries=3)
def ingest_comtrade_data(self, countries: List[str] = None, years: List[int] = None):
    """Ingest UN Comtrade trade data."""
    try:
        source_registry = get_source_registry()
        provenance_manager = get_provenance_manager()
        
        # Get Comtrade source config
        comtrade_config = source_registry.get_source("UN_COMTRADE")
        if not comtrade_config or not comtrade_config.enabled:
            logger.warning("Comtrade source not enabled")
            return {"status": "skipped", "reason": "source_disabled"}
        
        # Create connector
        connector = ComtradeConnector(comtrade_config)
        
        # Create ingestion run
        run_id = provenance_manager.create_ingestion_run("Comtrade data ingestion")
        connector.set_run_id(run_id)
        
        # Fetch data
        result = asyncio.run(connector.fetch_data(
            reporter_codes=countries,
            start_year=min(years) if years else None,
            end_year=max(years) if years else None
        ))
        
        if result.success:
            logger.info(f"Comtrade ingestion successful: {len(result.data)} records")
            provenance_manager.complete_ingestion_run(run_id, {
                "records_ingested": len(result.data),
                "status": "success"
            })
            return {"status": "success", "records": len(result.data)}
        else:
            logger.error(f"Comtrade ingestion failed: {result.error}")
            return {"status": "failed", "error": result.error}
    
    except Exception as e:
        logger.error(f"Comtrade ingestion error: {e}")
        raise self.retry(countdown=60, exc=e)

@celery_app.task(bind=True, max_retries=3)
def ingest_eiti_data(self, countries: List[str] = None, years: List[int] = None):
    """Ingest EITI payment data."""
    try:
        source_registry = get_source_registry()
        provenance_manager = get_provenance_manager()
        
        # Get EITI source config
        eiti_config = source_registry.get_source("EITI")
        if not eiti_config or not eiti_config.enabled:
            logger.warning("EITI source not enabled")
            return {"status": "skipped", "reason": "source_disabled"}
        
        # Create connector
        connector = EITIConnector(eiti_config)
        
        # Create ingestion run
        run_id = provenance_manager.create_ingestion_run("EITI data ingestion")
        connector.set_run_id(run_id)
        
        # Fetch data
        result = asyncio.run(connector.fetch_data(
            countries=countries,
            years=years
        ))
        
        if result.success:
            logger.info(f"EITI ingestion successful: {len(result.data)} records")
            provenance_manager.complete_ingestion_run(run_id, {
                "records_ingested": len(result.data),
                "status": "success"
            })
            return {"status": "success", "records": len(result.data)}
        else:
            logger.error(f"EITI ingestion failed: {result.error}")
            return {"status": "failed", "error": result.error}
    
    except Exception as e:
        logger.error(f"EITI ingestion error: {e}")
        raise self.retry(countdown=60, exc=e)

@celery_app.task(bind=True, max_retries=3)
def ingest_sec_edgar_data(self, company_ciks: List[str] = None):
    """Ingest SEC EDGAR financial data."""
    try:
        source_registry = get_source_registry()
        provenance_manager = get_provenance_manager()
        
        # Get SEC source config
        sec_config = source_registry.get_source("SEC_EDGAR")
        if not sec_config or not sec_config.enabled:
            logger.warning("SEC EDGAR source not enabled")
            return {"status": "skipped", "reason": "source_disabled"}
        
        # Create connector
        connector = SECEdgarConnector(sec_config)
        
        # Create ingestion run
        run_id = provenance_manager.create_ingestion_run("SEC EDGAR data ingestion")
        connector.set_run_id(run_id)
        
        all_results = []
        for cik in company_ciks or []:
            result = asyncio.run(connector.fetch_data(company_cik=cik))
            if result.success:
                all_results.extend(result.data or [])
        
        if all_results:
            logger.info(f"SEC EDGAR ingestion successful: {len(all_results)} records")
            provenance_manager.complete_ingestion_run(run_id, {
                "records_ingested": len(all_results),
                "status": "success"
            })
            return {"status": "success", "records": len(all_results)}
        else:
            logger.error("SEC EDGAR ingestion failed: No data retrieved")
            return {"status": "failed", "error": "No data retrieved"}
    
    except Exception as e:
        logger.error(f"SEC EDGAR ingestion error: {e}")
        raise self.retry(countdown=60, exc=e)

@celery_app.task(bind=True, max_retries=2)
def ingest_all_sources(self):
    """Ingest data from all enabled sources."""
    try:
        source_registry = get_source_registry()
        provenance_manager = get_provenance_manager()
        
        # Create master ingestion run
        run_id = provenance_manager.create_ingestion_run("Full data ingestion")
        
        # Get current date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        # Ingest feature sources
        feature_sources = source_registry.get_feature_sources()
        results = {}
        
        for source in feature_sources:
            if source.name == "EIA":
                result = ingest_eia_data.delay(
                    start_date=start_date.strftime("%Y-%m"),
                    end_date=end_date.strftime("%Y-%m")
                )
                results[source.name] = result
            elif source.name == "UN_COMTRADE":
                result = ingest_comtrade_data.delay(
                    countries=["NGA", "AGO", "DZA"],
                    years=[end_date.year - 1, end_date.year]
                )
                results[source.name] = result
        
        # Ingest constraint sources
        constraint_sources = source_registry.get_constraint_sources()
        for source in constraint_sources:
            if source.name == "EITI":
                result = ingest_eiti_data.delay(
                    countries=["NGA", "AGO", "DZA"],
                    years=[end_date.year - 2, end_date.year]
                )
                results[source.name] = result
        
        # Ingest label sources
        label_sources = source_registry.get_label_sources()
        for source in label_sources:
            if source.name == "SEC_EDGAR":
                # Get major energy company CIKs
                energy_ciks = [
                    "34088",  # ExxonMobil
                    "93410",  # Chevron
                    "7789",   # Shell
                    "313807", # BP
                    "4281"    # Total
                ]
                result = ingest_sec_edgar_data.delay(company_ciks=energy_ciks)
                results[source.name] = result
        
        # Wait for all tasks to complete
        completed_results = {}
        for source_name, task in results.items():
            try:
                result = task.get(timeout=300)  # 5 minute timeout
                completed_results[source_name] = result
            except Exception as e:
                logger.error(f"Task failed for {source_name}: {e}")
                completed_results[source_name] = {"status": "failed", "error": str(e)}
        
        # Complete master run
        provenance_manager.complete_ingestion_run(run_id, {
            "sources_processed": len(completed_results),
            "successful_sources": len([r for r in completed_results.values() if r.get("status") == "success"]),
            "results": completed_results
        })
        
        return completed_results
    
    except Exception as e:
        logger.error(f"Full ingestion error: {e}")
        raise self.retry(countdown=300, exc=e)

@celery_app.task
def retrain_model():
    """Retrain the revenue estimation model."""
    try:
        from ml.train import TrainingPipeline
        
        # Create training pipeline
        training_pipeline = TrainingPipeline()
        
        # Get date range for training
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365 * 2)  # 2 years of data
        
        # Start training
        run_id = asyncio.run(training_pipeline.start_training(
            start_date=start_date.date(),
            end_date=end_date.date()
        ))
        
        logger.info(f"Model retraining started: {run_id}")
        return {"status": "started", "run_id": run_id}
    
    except Exception as e:
        logger.error(f"Model retraining error: {e}")
        return {"status": "failed", "error": str(e)}

# Celery Beat Schedule
celery_app.conf.beat_schedule = {
    # Daily EIA data ingestion (prices change daily)
    'ingest-eia-daily': {
        'task': 'ingest_real.tasks.ingest_eia_data',
        'schedule': crontab(hour=6, minute=0),  # 6 AM UTC daily
        'args': ()
    },
    
    # Weekly Comtrade data ingestion (trade data updates weekly)
    'ingest-comtrade-weekly': {
        'task': 'ingest_real.tasks.ingest_comtrade_data',
        'schedule': crontab(hour=7, minute=0, day_of_week=1),  # Monday 7 AM UTC
        'args': (["NGA", "AGO", "DZA"], None)
    },
    
    # Monthly EITI data ingestion (payment data updates monthly)
    'ingest-eiti-monthly': {
        'task': 'ingest_real.tasks.ingest_eiti_data',
        'schedule': crontab(hour=8, minute=0, day=1),  # 1st of month 8 AM UTC
        'args': (["NGA", "AGO", "DZA"], None)
    },
    
    # Quarterly SEC EDGAR data ingestion (financial filings quarterly)
    'ingest-sec-quarterly': {
        'task': 'ingest_real.tasks.ingest_sec_edgar_data',
        'schedule': crontab(hour=9, minute=0, day=1, month='*/3'),  # Quarterly
        'args': (None,)
    },
    
    # Full data ingestion weekly
    'ingest-all-weekly': {
        'task': 'ingest_real.tasks.ingest_all_sources',
        'schedule': crontab(hour=10, minute=0, day_of_week=0),  # Sunday 10 AM UTC
        'args': ()
    },
    
    # Model retraining monthly
    'retrain-model-monthly': {
        'task': 'ingest_real.tasks.retrain_model',
        'schedule': crontab(hour=11, minute=0, day=1),  # 1st of month 11 AM UTC
        'args': ()
    }
}

# Task routing
celery_app.conf.task_routes = {
    'ingest_real.tasks.ingest_eia_data': {'queue': 'eia'},
    'ingest_real.tasks.ingest_comtrade_data': {'queue': 'comtrade'},
    'ingest_real.tasks.ingest_eiti_data': {'queue': 'eiti'},
    'ingest_real.tasks.ingest_sec_edgar_data': {'queue': 'sec'},
    'ingest_real.tasks.ingest_all_sources': {'queue': 'master'},
    'ingest_real.tasks.retrain_model': {'queue': 'ml'}
}

# Error handling
@celery_app.task(bind=True)
def debug_task(self):
    """Debug task for testing."""
    print(f'Request: {self.request!r}')
    return "Debug task completed"

# Health check task
@celery_app.task
def health_check():
    """Health check task."""
    try:
        source_registry = get_source_registry()
        enabled_sources = source_registry.get_enabled_sources()
        
        return {
            "status": "healthy",
            "enabled_sources": len(enabled_sources),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }