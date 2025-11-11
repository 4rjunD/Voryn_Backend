#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Performance Benchmark Suite
Measures and reports key performance metrics for the Voryn TRUE Revenue Pipeline
"""

import asyncio
import time
import statistics
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
import os
import sys

# Load .env
env_file = Path('.env')
if env_file.exists():
    with open(env_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                value = value.strip().strip('"').strip("'")
                os.environ[key.strip()] = value

from ingest_real.config import get_source_registry
from ingest_real.connectors.eia import EIAConnector
from ingest_real.connectors.companies_house import CompaniesHouseConnector
from ingest_real.connectors.comtrade import ComtradeConnector
from ingest_real.connectors.sec_edgar import SECEdgarConnector
from ingest_real.connectors.lei_gleif import LEIConnector

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

class PerformanceMetrics:
    """Collect and analyze performance metrics."""
    
    def __init__(self):
        self.metrics = {
            "response_times": [],
            "throughput": [],
            "error_rates": [],
            "concurrent_requests": [],
            "data_quality": [],
            "resource_usage": [],
            "cache_hit_rates": []
        }
        self.start_time = None
        self.end_time = None
        
    def record_response_time(self, duration: float):
        """Record API response time."""
        self.metrics["response_times"].append(duration)
    
    def record_throughput(self, records_per_second: float):
        """Record throughput metric."""
        self.metrics["throughput"].append(records_per_second)
    
    def record_error(self, error_type: str):
        """Record error occurrence."""
        self.metrics["error_rates"].append(error_type)
    
    def record_concurrent_request(self, count: int, duration: float):
        """Record concurrent request performance."""
        self.metrics["concurrent_requests"].append({
            "count": count,
            "duration": duration
        })
    
    def record_data_quality(self, total_records: int, valid_records: int):
        """Record data quality metrics."""
        quality_score = (valid_records / total_records * 100) if total_records > 0 else 0
        self.metrics["data_quality"].append(quality_score)
    
    def record_resource_usage(self, cpu_percent: float, memory_mb: float):
        """Record resource usage."""
        self.metrics["resource_usage"].append({
            "cpu": cpu_percent,
            "memory": memory_mb
        })
    
    def get_statistics(self) -> Dict[str, Any]:
        """Calculate performance statistics."""
        stats = {}
        
        # Response Time Statistics
        if self.metrics["response_times"]:
            times = self.metrics["response_times"]
            stats["response_time"] = {
                "mean": statistics.mean(times),
                "median": statistics.median(times),
                "min": min(times),
                "max": max(times),
                "p95": self._percentile(times, 95),
                "p99": self._percentile(times, 99),
                "std_dev": statistics.stdev(times) if len(times) > 1 else 0
            }
        
        # Throughput Statistics
        if self.metrics["throughput"]:
            throughput = self.metrics["throughput"]
            stats["throughput"] = {
                "mean": statistics.mean(throughput),
                "max": max(throughput),
                "min": min(throughput)
            }
        
        # Error Rate
        total_requests = len(self.metrics["response_times"]) + len(self.metrics["error_rates"])
        error_count = len(self.metrics["error_rates"])
        stats["error_rate"] = {
            "total_requests": total_requests,
            "errors": error_count,
            "error_percentage": (error_count / total_requests * 100) if total_requests > 0 else 0,
            "success_rate": ((total_requests - error_count) / total_requests * 100) if total_requests > 0 else 0
        }
        
        # Data Quality
        if self.metrics["data_quality"]:
            quality = self.metrics["data_quality"]
            stats["data_quality"] = {
                "mean": statistics.mean(quality),
                "min": min(quality),
                "max": max(quality)
            }
        
        # Resource Usage
        if self.metrics["resource_usage"]:
            cpu_values = [r["cpu"] for r in self.metrics["resource_usage"]]
            memory_values = [r["memory"] for r in self.metrics["resource_usage"]]
            stats["resource_usage"] = {
                "cpu": {
                    "mean": statistics.mean(cpu_values),
                    "max": max(cpu_values),
                    "min": min(cpu_values)
                },
                "memory": {
                    "mean": statistics.mean(memory_values),
                    "max": max(memory_values),
                    "min": min(memory_values)
                }
            }
        
        # Concurrent Request Performance
        if self.metrics["concurrent_requests"]:
            concurrent = self.metrics["concurrent_requests"]
            stats["concurrency"] = {
                "max_concurrent": max(c["count"] for c in concurrent),
                "avg_duration": statistics.mean([c["duration"] for c in concurrent])
            }
        
        return stats
    
    def _percentile(self, data: List[float], percentile: float) -> float:
        """Calculate percentile."""
        sorted_data = sorted(data)
        index = (percentile / 100) * (len(sorted_data) - 1)
        if index.is_integer():
            return sorted_data[int(index)]
        else:
            lower = sorted_data[int(index)]
            upper = sorted_data[int(index) + 1]
            return lower + (upper - lower) * (index - int(index))

class PerformanceBenchmark:
    """Run comprehensive performance benchmarks."""
    
    def __init__(self):
        self.metrics = PerformanceMetrics()
        self.results = {}
        
    async def benchmark_connector(self, name: str, connector_class, test_func, iterations: int = 5):
        """Benchmark a single connector."""
        print(f"\n{'='*70}")
        print(f"Benchmarking {name}")
        print(f"{'='*70}")
        
        registry = get_source_registry()
        config = registry.get_source(name)
        
        if not config:
            print(f"❌ Config not found for {name}")
            return None
        
        response_times = []
        throughputs = []
        errors = 0
        total_records = 0
        valid_records = 0
        
        for i in range(iterations):
            try:
                connector = connector_class(config)
                
                # Measure response time
                start = time.time()
                result = await test_func(connector)
                duration = time.time() - start
                
                response_times.append(duration)
                self.metrics.record_response_time(duration)
                
                if result.success:
                    records = len(result.data) if result.data else 0
                    total_records += records
                    valid_records += records
                    
                    if duration > 0:
                        throughput = records / duration
                        throughputs.append(throughput)
                        self.metrics.record_throughput(throughput)
                else:
                    errors += 1
                    self.metrics.record_error("api_error")
                
                await connector.close()
                
                print(f"  Iteration {i+1}/{iterations}: {duration:.3f}s, "
                      f"Records: {len(result.data) if result.data else 0}, "
                      f"Success: {result.success}")
                
            except Exception as e:
                errors += 1
                self.metrics.record_error(str(type(e).__name__))
                print(f"  Iteration {i+1}/{iterations}: ERROR - {e}")
        
        # Calculate statistics
        stats = {
            "name": name,
            "iterations": iterations,
            "response_time": {
                "mean": statistics.mean(response_times) if response_times else 0,
                "median": statistics.median(response_times) if response_times else 0,
                "min": min(response_times) if response_times else 0,
                "max": max(response_times) if response_times else 0,
                "p95": self.metrics._percentile(response_times, 95) if response_times else 0
            },
            "throughput": {
                "mean": statistics.mean(throughputs) if throughputs else 0,
                "max": max(throughputs) if throughputs else 0
            },
            "reliability": {
                "success_rate": ((iterations - errors) / iterations * 100) if iterations > 0 else 0,
                "error_count": errors
            },
            "data_volume": {
                "total_records": total_records,
                "avg_per_request": total_records / iterations if iterations > 0 else 0
            }
        }
        
        self.results[name] = stats
        return stats
    
    async def benchmark_concurrency(self, connector_class, test_func, max_concurrent: int = 10):
        """Benchmark concurrent request handling."""
        print(f"\n{'='*70}")
        print(f"Concurrency Benchmark (up to {max_concurrent} concurrent requests)")
        print(f"{'='*70}")
        
        registry = get_source_registry()
        config = registry.get_source("EIA")  # Use EIA as test case
        
        concurrent_levels = [1, 2, 5, 10, max_concurrent]
        concurrency_results = []
        connectors_to_close = []
        
        for level in concurrent_levels:
            print(f"\n  Testing {level} concurrent requests...")
            
            start = time.time()
            tasks = []
            connectors = []
            
            for i in range(level):
                connector = connector_class(config)
                connectors.append(connector)
                tasks.append(test_func(connector))
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Close all connectors properly
            for connector in connectors:
                try:
                    await connector.close()
                except:
                    pass
            
            duration = time.time() - start
            
            success_count = sum(1 for r in results if not isinstance(r, Exception) and (hasattr(r, 'success') and r.success))
            
            concurrency_results.append({
                "concurrent": level,
                "duration": duration,
                "success_rate": (success_count / level * 100) if level > 0 else 0,
                "throughput": level / duration if duration > 0 else 0
            })
            
            self.metrics.record_concurrent_request(level, duration)
            
            print(f"    Duration: {duration:.3f}s, Success: {success_count}/{level}, "
                  f"Throughput: {level/duration:.2f} req/s")
        
        return concurrency_results
    
    async def benchmark_resource_usage(self, connector_class, test_func, duration_seconds: int = 30):
        """Benchmark resource usage over time."""
        print(f"\n{'='*70}")
        print(f"Resource Usage Benchmark ({duration_seconds}s)")
        print(f"{'='*70}")
        
        if not HAS_PSUTIL:
            print("  ⚠️  psutil not available, skipping resource monitoring")
            return None
        
        registry = get_source_registry()
        config = registry.get_source("EIA")
        
        process = psutil.Process()
        start_time = time.time()
        sample_count = 0
        
        while time.time() - start_time < duration_seconds:
            # Run a request
            connector = connector_class(config)
            await test_func(connector)
            await connector.close()
            
            # Sample resource usage
            cpu_percent = process.cpu_percent(interval=0.1)
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            
            self.metrics.record_resource_usage(cpu_percent, memory_mb)
            sample_count += 1
            
            if sample_count % 5 == 0:
                print(f"  Sample {sample_count}: CPU: {cpu_percent:.1f}%, Memory: {memory_mb:.1f} MB")
        
        return {
            "samples": sample_count,
            "duration": duration_seconds
        }
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        overall_stats = self.metrics.get_statistics()
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "summary": {
                "total_connectors_tested": len(self.results),
                "overall_success_rate": overall_stats.get("error_rate", {}).get("success_rate", 0),
                "average_response_time": overall_stats.get("response_time", {}).get("mean", 0),
                "peak_throughput": overall_stats.get("throughput", {}).get("max", 0)
            },
            "connector_metrics": self.results,
            "system_metrics": {
                "response_time": overall_stats.get("response_time", {}),
                "throughput": overall_stats.get("throughput", {}),
                "error_rate": overall_stats.get("error_rate", {}),
                "data_quality": overall_stats.get("data_quality", {}),
                "resource_usage": overall_stats.get("resource_usage", {}),
                "concurrency": overall_stats.get("concurrency", {})
            },
            "performance_grade": self._calculate_grade(overall_stats)
        }
        
        return report
    
    def _calculate_grade(self, stats: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate performance grade."""
        grade_points = 0
        max_points = 100
        
        # Response Time (30 points)
        mean_response = stats.get("response_time", {}).get("mean", 10)
        if mean_response < 0.5:
            grade_points += 30
        elif mean_response < 1.0:
            grade_points += 25
        elif mean_response < 2.0:
            grade_points += 20
        else:
            grade_points += 10
        
        # Success Rate (30 points)
        success_rate = stats.get("error_rate", {}).get("success_rate", 0)
        grade_points += (success_rate / 100) * 30
        
        # Throughput (20 points)
        max_throughput = stats.get("throughput", {}).get("max", 0)
        if max_throughput > 100:
            grade_points += 20
        elif max_throughput > 50:
            grade_points += 15
        elif max_throughput > 10:
            grade_points += 10
        else:
            grade_points += 5
        
        # Data Quality (20 points)
        data_quality = stats.get("data_quality", {}).get("mean", 0)
        grade_points += (data_quality / 100) * 20
        
        grade_letter = "A+" if grade_points >= 95 else \
                      "A" if grade_points >= 90 else \
                      "B+" if grade_points >= 85 else \
                      "B" if grade_points >= 80 else \
                      "C+" if grade_points >= 75 else \
                      "C" if grade_points >= 70 else "D"
        
        return {
            "score": grade_points,
            "letter": grade_letter,
            "max_score": max_points
        }
    
    def print_report(self, report: Dict[str, Any]):
        """Print formatted performance report."""
        print("\n" + "="*70)
        print("PERFORMANCE ANALYSIS REPORT")
        print("="*70)
        
        print(f"\n📊 SUMMARY")
        print(f"  Timestamp: {report['timestamp']}")
        print(f"  Connectors Tested: {report['summary']['total_connectors_tested']}")
        print(f"  Overall Success Rate: {report['summary']['overall_success_rate']:.2f}%")
        print(f"  Average Response Time: {report['summary']['average_response_time']:.3f}s")
        print(f"  Peak Throughput: {report['summary']['peak_throughput']:.2f} records/sec")
        
        grade = report['performance_grade']
        print(f"\n  Performance Grade: {grade['letter']} ({grade['score']:.1f}/{grade['max_score']})")
        
        print(f"\n📈 SYSTEM METRICS")
        sys_metrics = report['system_metrics']
        
        if 'response_time' in sys_metrics:
            rt = sys_metrics['response_time']
            print(f"  Response Time:")
            print(f"    Mean: {rt.get('mean', 0):.3f}s")
            print(f"    Median: {rt.get('median', 0):.3f}s")
            print(f"    P95: {rt.get('p95', 0):.3f}s")
            print(f"    P99: {rt.get('p99', 0):.3f}s")
        
        if 'error_rate' in sys_metrics:
            er = sys_metrics['error_rate']
            print(f"  Error Rate:")
            print(f"    Success Rate: {er.get('success_rate', 0):.2f}%")
            print(f"    Error Rate: {er.get('error_percentage', 0):.2f}%")
        
        if 'data_quality' in sys_metrics:
            dq = sys_metrics['data_quality']
            print(f"  Data Quality: {dq.get('mean', 0):.2f}%")
        
        if 'resource_usage' in sys_metrics and sys_metrics['resource_usage']:
            ru = sys_metrics['resource_usage']
            if 'cpu' in ru and 'memory' in ru:
                print(f"  Resource Usage:")
                print(f"    CPU: {ru['cpu'].get('mean', 0):.1f}% (max: {ru['cpu'].get('max', 0):.1f}%)")
                print(f"    Memory: {ru['memory'].get('mean', 0):.1f} MB (max: {ru['memory'].get('max', 0):.1f} MB)")
        
        print(f"\n🔌 CONNECTOR METRICS")
        for name, metrics in report['connector_metrics'].items():
            print(f"\n  {name}:")
            print(f"    Response Time: {metrics['response_time']['mean']:.3f}s (P95: {metrics['response_time']['p95']:.3f}s)")
            print(f"    Throughput: {metrics['throughput']['mean']:.2f} records/sec")
            print(f"    Success Rate: {metrics['reliability']['success_rate']:.2f}%")
            print(f"    Avg Records/Request: {metrics['data_volume']['avg_per_request']:.1f}")

async def main():
    """Run comprehensive performance benchmarks."""
    benchmark = PerformanceBenchmark()
    
    print("="*70)
    print("VORYN TRUE REVENUE PIPELINE - PERFORMANCE BENCHMARK")
    print("="*70)
    
    # Test functions
    async def test_eia(connector):
        return await connector.fetch_data(
            series_ids=['PET.RWTC.D'],
            start_date='2024-01',
            end_date='2024-12'
        )
    
    async def test_ukch(connector):
        return await connector.fetch_data(search_term="Shell", limit=10)
    
    async def test_comtrade(connector):
        return await connector.fetch_data(
            reporter_codes=["566"],
            commodity_codes=["2709"],
            trade_flow="X",
            start_year=2022,
            end_year=2022
        )
    
    async def test_sec_edgar(connector):
        return await connector.fetch_data(
            company_ticker="XOM",
            form_types=["10-K"],
            start_date="2022-01-01",
            end_date="2023-12-31"
        )
    
    async def test_lei(connector):
        return await connector.fetch_data(country="NG", limit=10)
    
    # Run benchmarks
    await benchmark.benchmark_connector("EIA", EIAConnector, test_eia, iterations=5)
    await benchmark.benchmark_connector("UKCH", CompaniesHouseConnector, test_ukch, iterations=5)
    await benchmark.benchmark_connector("UN_COMTRADE", ComtradeConnector, test_comtrade, iterations=3)
    await benchmark.benchmark_connector("SEC_EDGAR", SECEdgarConnector, test_sec_edgar, iterations=3)
    await benchmark.benchmark_connector("LEI", LEIConnector, test_lei, iterations=5)
    
    # Concurrency benchmark
    await benchmark.benchmark_concurrency(EIAConnector, test_eia, max_concurrent=10)
    
    # Resource usage benchmark
    if HAS_PSUTIL:
        await benchmark.benchmark_resource_usage(EIAConnector, test_eia, duration_seconds=20)
    
    # Generate and print report
    report = benchmark.generate_report()
    benchmark.print_report(report)
    
    # Save report to file
    report_file = Path("performance_report.json")
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"\n✅ Performance report saved to: {report_file}")
    
    return report

if __name__ == "__main__":
    report = asyncio.run(main())
    sys.exit(0)

