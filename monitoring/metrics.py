"""
Monitoring and Metrics Module for TRUE Revenue Pipeline

Implements Prometheus metrics, logging, and observability features
for the revenue estimation pipeline.
"""

import time
import logging
from typing import Dict, Any, Optional, List
from functools import wraps
from datetime import datetime, timezone
import json

try:
    from prometheus_client import Counter, Histogram, Gauge, Summary, start_http_server
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    # Create dummy classes for when Prometheus is not available
    class Counter:
        def __init__(self, *args, **kwargs): pass
        def inc(self, *args, **kwargs): pass
        def labels(self, *args, **kwargs): return self
    class Histogram:
        def __init__(self, *args, **kwargs): pass
        def observe(self, *args, **kwargs): pass
        def time(self, *args, **kwargs): return self
    class Gauge:
        def __init__(self, *args, **kwargs): pass
        def set(self, *args, **kwargs): pass
        def inc(self, *args, **kwargs): pass
        def dec(self, *args, **kwargs): pass
        def labels(self, *args, **kwargs): return self
    class Summary:
        def __init__(self, *args, **kwargs): pass
        def observe(self, *args, **kwargs): pass
        def time(self, *args, **kwargs): return self

logger = logging.getLogger(__name__)

class MetricsCollector:
    """Collects and exposes metrics for the TRUE Revenue Pipeline."""
    
    def __init__(self, prometheus_enabled: bool = True, prometheus_port: int = 9090):
        self.prometheus_enabled = prometheus_enabled and PROMETHEUS_AVAILABLE
        self.prometheus_port = prometheus_port
        self._initialize_metrics()
        
        if self.prometheus_enabled:
            try:
                start_http_server(self.prometheus_port)
                logger.info(f"Prometheus metrics server started on port {self.prometheus_port}")
            except Exception as e:
                logger.error(f"Failed to start Prometheus server: {e}")
                self.prometheus_enabled = False
    
    def _initialize_metrics(self):
        """Initialize all Prometheus metrics."""
        
        # Data Ingestion Metrics
        self.ingestion_success_total = Counter(
            'ingestion_success_total',
            'Total successful data ingestion operations',
            ['source', 'data_type']
        )
        
        self.ingestion_fail_total = Counter(
            'ingestion_fail_total',
            'Total failed data ingestion operations',
            ['source', 'data_type', 'error_type']
        )
        
        self.ingestion_latency_seconds = Histogram(
            'ingestion_latency_seconds',
            'Data ingestion latency in seconds',
            ['source', 'data_type'],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0]
        )
        
        self.ingestion_records_total = Counter(
            'ingestion_records_total',
            'Total records ingested',
            ['source', 'data_type']
        )
        
        # ML Training Metrics
        self.ml_train_duration_seconds = Histogram(
            'ml_train_duration_seconds',
            'ML model training duration in seconds',
            ['model_type', 'dataset_size'],
            buckets=[60, 300, 600, 1800, 3600, 7200, 14400, 28800]
        )
        
        self.ml_train_success_total = Counter(
            'ml_train_success_total',
            'Total successful ML training operations',
            ['model_type']
        )
        
        self.ml_train_fail_total = Counter(
            'ml_train_fail_total',
            'Total failed ML training operations',
            ['model_type', 'error_type']
        )
        
        # ML Prediction Metrics
        self.ml_predict_duration_seconds = Histogram(
            'ml_predict_duration_seconds',
            'ML prediction duration in seconds',
            ['model_type', 'company_count'],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
        )
        
        self.ml_predict_success_total = Counter(
            'ml_predict_success_total',
            'Total successful ML predictions',
            ['model_type']
        )
        
        self.ml_predict_fail_total = Counter(
            'ml_predict_fail_total',
            'Total failed ML predictions',
            ['model_type', 'error_type']
        )
        
        # Constraint Validation Metrics
        self.constraints_hits_total = Counter(
            'constraints_hits_total',
            'Total constraint validation hits',
            ['constraint_type', 'violation_type']
        )
        
        self.constraints_warnings_total = Counter(
            'constraints_warnings_total',
            'Total constraint warnings',
            ['constraint_type']
        )
        
        # Anti-Leakage Metrics
        self.leakage_prevented_total = Counter(
            'leakage_prevented_total',
            'Total data leakage prevention events',
            ['leakage_type', 'source_role']
        )
        
        self.feature_matrix_validations_total = Counter(
            'feature_matrix_validations_total',
            'Total feature matrix validations',
            ['validation_result']
        )
        
        # Data Quality Metrics
        self.data_quality_score = Gauge(
            'data_quality_score',
            'Data quality score (0-1)',
            ['source', 'data_type']
        )
        
        self.feature_completeness = Gauge(
            'feature_completeness',
            'Feature completeness ratio (0-1)',
            ['feature_name', 'company_id']
        )
        
        self.confidence_score = Gauge(
            'confidence_score',
            'Confidence score (0-1)',
            ['metric_type', 'source']
        )
        
        # System Health Metrics
        self.active_connections = Gauge(
            'active_connections',
            'Number of active connections',
            ['connection_type']
        )
        
        self.memory_usage_bytes = Gauge(
            'memory_usage_bytes',
            'Memory usage in bytes',
            ['component']
        )
        
        self.cpu_usage_percent = Gauge(
            'cpu_usage_percent',
            'CPU usage percentage',
            ['component']
        )
        
        # Business Metrics
        self.revenue_estimates_total = Counter(
            'revenue_estimates_total',
            'Total revenue estimates generated',
            ['company_id', 'estimation_method']
        )
        
        self.revenue_estimate_value = Gauge(
            'revenue_estimate_value',
            'Revenue estimate value in USD',
            ['company_id', 'estimation_method']
        )
        
        self.prediction_intervals_coverage = Gauge(
            'prediction_intervals_coverage',
            'Prediction intervals coverage rate',
            ['confidence_level']
        )
    
    def record_ingestion_success(self, source: str, data_type: str, records_count: int, duration: float):
        """Record successful data ingestion."""
        if self.prometheus_enabled:
            self.ingestion_success_total.labels(source=source, data_type=data_type).inc()
            self.ingestion_latency_seconds.labels(source=source, data_type=data_type).observe(duration)
            self.ingestion_records_total.labels(source=source, data_type=data_type).inc(records_count)
        
        logger.info(f"Ingestion success: {source} ({data_type}) - {records_count} records in {duration:.2f}s")
    
    def record_ingestion_failure(self, source: str, data_type: str, error_type: str, duration: float):
        """Record failed data ingestion."""
        if self.prometheus_enabled:
            self.ingestion_fail_total.labels(source=source, data_type=data_type, error_type=error_type).inc()
            self.ingestion_latency_seconds.labels(source=source, data_type=data_type).observe(duration)
        
        logger.error(f"Ingestion failure: {source} ({data_type}) - {error_type} in {duration:.2f}s")
    
    def record_ml_training_success(self, model_type: str, duration: float, dataset_size: int):
        """Record successful ML training."""
        if self.prometheus_enabled:
            self.ml_train_success_total.labels(model_type=model_type).inc()
            self.ml_train_duration_seconds.labels(
                model_type=model_type, 
                dataset_size=str(dataset_size)
            ).observe(duration)
        
        logger.info(f"ML training success: {model_type} - {dataset_size} samples in {duration:.2f}s")
    
    def record_ml_training_failure(self, model_type: str, error_type: str, duration: float):
        """Record failed ML training."""
        if self.prometheus_enabled:
            self.ml_train_fail_total.labels(model_type=model_type, error_type=error_type).inc()
            self.ml_train_duration_seconds.labels(model_type=model_type, dataset_size="0").observe(duration)
        
        logger.error(f"ML training failure: {model_type} - {error_type} in {duration:.2f}s")
    
    def record_ml_prediction_success(self, model_type: str, duration: float, company_count: int):
        """Record successful ML prediction."""
        if self.prometheus_enabled:
            self.ml_predict_success_total.labels(model_type=model_type).inc()
            self.ml_predict_duration_seconds.labels(
                model_type=model_type,
                company_count=str(company_count)
            ).observe(duration)
        
        logger.info(f"ML prediction success: {model_type} - {company_count} companies in {duration:.2f}s")
    
    def record_ml_prediction_failure(self, model_type: str, error_type: str, duration: float):
        """Record failed ML prediction."""
        if self.prometheus_enabled:
            self.ml_predict_fail_total.labels(model_type=model_type, error_type=error_type).inc()
            self.ml_predict_duration_seconds.labels(model_type=model_type, company_count="0").observe(duration)
        
        logger.error(f"ML prediction failure: {model_type} - {error_type} in {duration:.2f}s")
    
    def record_constraint_hit(self, constraint_type: str, violation_type: str):
        """Record constraint validation hit."""
        if self.prometheus_enabled:
            self.constraints_hits_total.labels(
                constraint_type=constraint_type,
                violation_type=violation_type
            ).inc()
        
        logger.warning(f"Constraint hit: {constraint_type} - {violation_type}")
    
    def record_constraint_warning(self, constraint_type: str):
        """Record constraint warning."""
        if self.prometheus_enabled:
            self.constraints_warnings_total.labels(constraint_type=constraint_type).inc()
        
        logger.warning(f"Constraint warning: {constraint_type}")
    
    def record_leakage_prevented(self, leakage_type: str, source_role: str):
        """Record data leakage prevention."""
        if self.prometheus_enabled:
            self.leakage_prevented_total.labels(
                leakage_type=leakage_type,
                source_role=source_role
            ).inc()
        
        logger.warning(f"Leakage prevented: {leakage_type} from {source_role}")
    
    def record_feature_matrix_validation(self, validation_result: str):
        """Record feature matrix validation."""
        if self.prometheus_enabled:
            self.feature_matrix_validations_total.labels(validation_result=validation_result).inc()
        
        logger.info(f"Feature matrix validation: {validation_result}")
    
    def update_data_quality_score(self, source: str, data_type: str, score: float):
        """Update data quality score."""
        if self.prometheus_enabled:
            self.data_quality_score.labels(source=source, data_type=data_type).set(score)
        
        logger.debug(f"Data quality score updated: {source} ({data_type}) = {score:.3f}")
    
    def update_feature_completeness(self, feature_name: str, company_id: str, completeness: float):
        """Update feature completeness."""
        if self.prometheus_enabled:
            self.feature_completeness.labels(
                feature_name=feature_name,
                company_id=company_id
            ).set(completeness)
        
        logger.debug(f"Feature completeness updated: {feature_name} ({company_id}) = {completeness:.3f}")
    
    def update_confidence_score(self, metric_type: str, source: str, confidence: float):
        """Update confidence score."""
        if self.prometheus_enabled:
            self.confidence_score.labels(metric_type=metric_type, source=source).set(confidence)
        
        logger.debug(f"Confidence score updated: {metric_type} ({source}) = {confidence:.3f}")
    
    def update_system_health(self, active_connections: int, memory_usage: int, cpu_usage: float):
        """Update system health metrics."""
        if self.prometheus_enabled:
            self.active_connections.labels(connection_type="http").set(active_connections)
            self.memory_usage_bytes.labels(component="main").set(memory_usage)
            self.cpu_usage_percent.labels(component="main").set(cpu_usage)
        
        logger.debug(f"System health: connections={active_connections}, memory={memory_usage}, cpu={cpu_usage:.1f}%")
    
    def record_revenue_estimate(self, company_id: str, estimation_method: str, value: float):
        """Record revenue estimate."""
        if self.prometheus_enabled:
            self.revenue_estimates_total.labels(
                company_id=company_id,
                estimation_method=estimation_method
            ).inc()
            self.revenue_estimate_value.labels(
                company_id=company_id,
                estimation_method=estimation_method
            ).set(value)
        
        logger.info(f"Revenue estimate: {company_id} ({estimation_method}) = ${value:,.0f}")
    
    def update_prediction_intervals_coverage(self, confidence_level: str, coverage: float):
        """Update prediction intervals coverage."""
        if self.prometheus_enabled:
            self.prediction_intervals_coverage.labels(confidence_level=confidence_level).set(coverage)
        
        logger.info(f"Prediction intervals coverage: {confidence_level} = {coverage:.3f}")
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics."""
        if not self.prometheus_enabled:
            return {"prometheus_enabled": False}
        
        # This would typically query Prometheus API for current values
        # For now, return a placeholder
        return {
            "prometheus_enabled": True,
            "prometheus_port": self.prometheus_port,
            "metrics_available": True,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

# Global metrics collector instance
METRICS_COLLECTOR = MetricsCollector()

def monitor_ingestion(source: str, data_type: str):
    """Decorator to monitor data ingestion operations."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                if result.success:
                    records_count = len(result.data) if result.data else 0
                    METRICS_COLLECTOR.record_ingestion_success(
                        source, data_type, records_count, duration
                    )
                else:
                    error_type = type(result.error).__name__ if result.error else "unknown"
                    METRICS_COLLECTOR.record_ingestion_failure(
                        source, data_type, error_type, duration
                    )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                error_type = type(e).__name__
                METRICS_COLLECTOR.record_ingestion_failure(
                    source, data_type, error_type, duration
                )
                raise
        return wrapper
    return decorator

def monitor_ml_training(model_type: str):
    """Decorator to monitor ML training operations."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                dataset_size = result.get("dataset_size", 0) if isinstance(result, dict) else 0
                METRICS_COLLECTOR.record_ml_training_success(model_type, duration, dataset_size)
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                error_type = type(e).__name__
                METRICS_COLLECTOR.record_ml_training_failure(model_type, error_type, duration)
                raise
        return wrapper
    return decorator

def monitor_ml_prediction(model_type: str):
    """Decorator to monitor ML prediction operations."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                company_count = len(result.get("predictions", [])) if isinstance(result, dict) else 0
                METRICS_COLLECTOR.record_ml_prediction_success(model_type, duration, company_count)
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                error_type = type(e).__name__
                METRICS_COLLECTOR.record_ml_prediction_failure(model_type, error_type, duration)
                raise
        return wrapper
    return decorator

class StructuredLogger:
    """Structured logging for the TRUE Revenue Pipeline."""
    
    def __init__(self, name: str = "voryn_revenue"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        
        # Create structured formatter
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
    
    def log_ingestion(self, source: str, status: str, records: int, duration: float, error: str = None):
        """Log data ingestion event."""
        log_data = {
            "event_type": "ingestion",
            "source": source,
            "status": status,
            "records": records,
            "duration_seconds": duration,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        if error:
            log_data["error"] = error
            self.logger.error(json.dumps(log_data))
        else:
            self.logger.info(json.dumps(log_data))
    
    def log_ml_operation(self, operation: str, model_type: str, status: str, duration: float, error: str = None):
        """Log ML operation event."""
        log_data = {
            "event_type": "ml_operation",
            "operation": operation,
            "model_type": model_type,
            "status": status,
            "duration_seconds": duration,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        if error:
            log_data["error"] = error
            self.logger.error(json.dumps(log_data))
        else:
            self.logger.info(json.dumps(log_data))
    
    def log_constraint_validation(self, constraint_type: str, violation_type: str, company_id: str = None):
        """Log constraint validation event."""
        log_data = {
            "event_type": "constraint_validation",
            "constraint_type": constraint_type,
            "violation_type": violation_type,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        if company_id:
            log_data["company_id"] = company_id
        
        self.logger.warning(json.dumps(log_data))
    
    def log_leakage_prevention(self, leakage_type: str, source_role: str, details: str = None):
        """Log data leakage prevention event."""
        log_data = {
            "event_type": "leakage_prevention",
            "leakage_type": leakage_type,
            "source_role": source_role,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        if details:
            log_data["details"] = details
        
        self.logger.warning(json.dumps(log_data))
    
    def log_revenue_estimate(self, company_id: str, method: str, value: float, confidence: float):
        """Log revenue estimate event."""
        log_data = {
            "event_type": "revenue_estimate",
            "company_id": company_id,
            "method": method,
            "value_usd": value,
            "confidence": confidence,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.info(json.dumps(log_data))

# Global structured logger instance
STRUCTURED_LOGGER = StructuredLogger()

def get_metrics_collector() -> MetricsCollector:
    """Get the global metrics collector."""
    return METRICS_COLLECTOR

def get_structured_logger() -> StructuredLogger:
    """Get the global structured logger."""
    return STRUCTURED_LOGGER


