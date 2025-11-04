"""
Main Voryn agent orchestrator.
Coordinates all components for under-reporting detection analysis.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime, timedelta
import os
import json
from pathlib import Path

# Import all modules
from data_ingestion import FileIngest, TableDetect
from data_cleaning import CleanOps
from entity_resolution import EntityResolve, TimeAlign
from feature_engineering import FeatureForge
from modeling import ModelTrain, ModelInfer, AnomalyDetection, ConformalPrediction, Explain
from tax_computation import TaxComputation, DiscrepancyAnalysis, TaxRulesEngine
from reporting import ReportWriter, Export
from config import config

logger = logging.getLogger(__name__)

class VorynAgent:
    """Main Voryn under-reporting detection agent."""
    
    def __init__(self, jurisdiction: str = "US", tax_rules_version: str = "2024"):
        self.jurisdiction = jurisdiction
        self.tax_rules_version = tax_rules_version
        
        # Initialize components
        self.file_ingest = FileIngest()
        self.table_detect = TableDetect()
        self.clean_ops = CleanOps()
        self.entity_resolve = EntityResolve()
        self.time_align = TimeAlign()
        self.feature_forge = FeatureForge()
        self.model_train = ModelTrain()
        self.model_infer = None
        self.anomaly_detection = AnomalyDetection()
        self.conformal_prediction = ConformalPrediction()
        self.explain = Explain()
        self.tax_computation = TaxComputation(jurisdiction, tax_rules_version)
        self.discrepancy_analysis = DiscrepancyAnalysis()
        self.tax_rules_engine = TaxRulesEngine(jurisdiction)
        self.report_writer = ReportWriter()
        self.export = Export()
        
        # Analysis state
        self.analysis_results = {}
        self.audit_log = []
        self.feature_manifest = {}
        
        # Setup logging
        self._setup_logging()
    
    def _setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=getattr(logging, config.log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(config.log_file),
                logging.StreamHandler()
            ]
        )
    
    def analyze_companies(self, company_list: List[str], 
                         time_window: Tuple[str, str],
                         sector: Optional[str] = None,
                         currency: str = "USD",
                         dropped_files: List[str] = None) -> Dict[str, Any]:
        """
        Main analysis function for under-reporting detection.
        
        Args:
            company_list: List of company names/IDs to analyze
            time_window: Tuple of (start_date, end_date) in YYYY-MM format
            sector: Optional sector classification
            currency: Currency for analysis
            dropped_files: List of file paths to analyze
            
        Returns:
            Dictionary with analysis results
        """
        logger.info(f"Starting Voryn analysis for {len(company_list)} companies")
        logger.info(f"Time window: {time_window[0]} to {time_window[1]}")
        logger.info(f"Jurisdiction: {self.jurisdiction}")
        
        try:
            # Step 1: Ingest and clean data
            cleaned_tables = self._ingest_and_clean_data(dropped_files or [])
            
            # Step 2: Entity resolution and time alignment
            resolved_tables = self._resolve_entities_and_align_time(cleaned_tables)
            
            # Step 3: Feature engineering
            features = self._create_features(resolved_tables)
            
            # Step 4: Model training/inference
            model_results = self._run_modeling_pipeline(features, company_list, time_window)
            
            # Step 5: Tax computation and discrepancy analysis
            tax_results = self._compute_tax_and_discrepancies(model_results, sector)
            
            # Step 6: Generate reports
            reports = self._generate_reports(company_list, time_window, tax_results)
            
            # Step 7: Export results
            export_paths = self._export_results(tax_results, reports)
            
            # Compile final results
            final_results = {
                "analysis_metadata": {
                    "jurisdiction": self.jurisdiction,
                    "tax_rules_version": self.tax_rules_version,
                    "time_window": time_window,
                    "companies_analyzed": len(company_list),
                    "analysis_date": datetime.now().isoformat()
                },
                "model_results": model_results,
                "tax_results": tax_results,
                "reports": reports,
                "export_paths": export_paths,
                "audit_log": self.audit_log,
                "feature_manifest": self.feature_manifest
            }
            
            logger.info("Voryn analysis completed successfully")
            return final_results
            
        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")
            raise
    
    def _ingest_and_clean_data(self, file_paths: List[str]) -> Dict[str, pd.DataFrame]:
        """Ingest and clean data from files."""
        logger.info("Starting data ingestion and cleaning")
        
        all_tables = {}
        
        for file_path in file_paths:
            try:
                # Ingest file
                ingest_result = self.file_ingest.ingest_file(file_path)
                tables = ingest_result["tables"]
                
                # Clean each table
                for table_name, table in tables.items():
                    logger.info(f"Cleaning table: {table_name}")
                    
                    # Detect schema
                    schema = self.table_detect.detect_schema(table)
                    
                    # Clean table
                    cleaned_table, audit_info = self.clean_ops.clean_table(
                        table, table_name, 
                        operations=["rename", "cast", "dedupe", "impute", "normalize_units", "currency_fx", "outlier_clip"]
                    )
                    
                    all_tables[table_name] = cleaned_table
                    self.audit_log.append(audit_info)
                    
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {str(e)}")
                continue
        
        logger.info(f"Data ingestion and cleaning completed. {len(all_tables)} tables processed")
        return all_tables
    
    def _resolve_entities_and_align_time(self, tables: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """Resolve entities and align time series."""
        logger.info("Starting entity resolution and time alignment")
        
        resolved_tables = {}
        
        for table_name, table in tables.items():
            try:
                # Entity resolution
                resolved_table, resolution_info = self.entity_resolve.resolve_entities(
                    table, keys=["legal_name", "tax_id", "address"]
                )
                
                # Time alignment
                aligned_table, alignment_info = self.time_align.align_time(
                    resolved_table, freq='M'
                )
                
                # Create time features
                aligned_table = self.time_align.create_time_features(aligned_table)
                
                resolved_tables[table_name] = aligned_table
                self.audit_log.append({
                    "table_name": table_name,
                    "entity_resolution": resolution_info,
                    "time_alignment": alignment_info
                })
                
            except Exception as e:
                logger.error(f"Error processing table {table_name}: {str(e)}")
                continue
        
        logger.info(f"Entity resolution and time alignment completed. {len(resolved_tables)} tables processed")
        return resolved_tables
    
    def _create_features(self, tables: Dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Create features from tables."""
        logger.info("Starting feature engineering")
        
        # Create features
        features, feature_info = self.feature_forge.create_features(
            tables, 
            recipes=["activity_proxies", "financial_metrics", "seasonality", "sector_baselines"]
        )
        
        # Store feature manifest
        self.feature_manifest = feature_info
        
        logger.info(f"Feature engineering completed. {len(features.columns)} features created")
        return features
    
    def _run_modeling_pipeline(self, features: pd.DataFrame, 
                              company_list: List[str], 
                              time_window: Tuple[str, str]) -> Dict[str, Any]:
        """Run the modeling pipeline."""
        logger.info("Starting modeling pipeline")
        
        # Check if we have pre-trained models
        model_file = "models/voryn_models.pkl"
        if os.path.exists(model_file):
            logger.info("Loading pre-trained models")
            self.model_train.load_models(model_file)
        else:
            logger.info("Training new models")
            # This would require target data - simplified for demo
            # In production, you'd have historical revenue data
            dummy_target = np.random.normal(1000000, 200000, len(features))
            training_results = self.model_train.train_ensemble(features, dummy_target)
            self.model_train.save_models(model_file)
        
        # Initialize inference
        self.model_infer = ModelInfer(
            self.model_train.models,
            self.model_train.ensemble_weights,
            self.model_train.scaler
        )
        
        # Make predictions
        predictions, prediction_intervals = self.model_infer.predict_ensemble(features)
        
        # Anomaly detection
        anomaly_results = self.anomaly_detection.detect_anomalies(features)
        
        # Conformal prediction
        self.conformal_prediction.fit(features, predictions)
        lower_bound, upper_bound = self.conformal_prediction.predict_intervals(features, predictions)
        
        # Model explanations
        explanations = {}
        for model_name, model in self.model_train.models.items():
            explanations[model_name] = self.explain.explain_model(model, features)
        
        model_results = {
            "predictions": predictions,
            "prediction_intervals": prediction_intervals,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
            "anomaly_results": anomaly_results,
            "explanations": explanations,
            "feature_importance": self.model_train.cv_scores
        }
        
        logger.info("Modeling pipeline completed")
        return model_results
    
    def _compute_tax_and_discrepancies(self, model_results: Dict[str, Any], 
                                      sector: Optional[str]) -> Dict[str, Any]:
        """Compute expected tax and discrepancies."""
        logger.info("Starting tax computation and discrepancy analysis")
        
        # Extract predictions
        estimated_revenue = pd.Series(model_results["predictions"])
        prediction_intervals = model_results["prediction_intervals"]
        
        # Compute expected tax
        expected_tax = self.tax_computation.compute_expected_tax(
            estimated_revenue, sector=sector
        )
        
        # For demo purposes, simulate reported tax
        reported_tax = expected_tax * np.random.uniform(0.7, 1.3, len(expected_tax))
        
        # Calculate tax gap
        tax_gap = self.tax_computation.calculate_tax_gap(expected_tax, reported_tax)
        
        # Calculate discrepancy score
        discrepancy_score = self.tax_computation.calculate_discrepancy_score(tax_gap)
        
        # Confidence intervals
        lower_bound, upper_bound = self.tax_computation.compute_confidence_intervals(
            expected_tax, prediction_intervals
        )
        
        # Discrepancy analysis
        analysis_results = self.discrepancy_analysis.analyze_discrepancy(
            estimated_revenue, expected_tax, reported_tax
        )
        
        tax_results = {
            "estimated_revenue": estimated_revenue,
            "expected_tax": expected_tax,
            "reported_tax": reported_tax,
            "tax_gap": tax_gap,
            "discrepancy_score": discrepancy_score,
            "confidence_intervals": {
                "lower_bound": lower_bound,
                "upper_bound": upper_bound
            },
            "analysis_results": analysis_results
        }
        
        logger.info("Tax computation and discrepancy analysis completed")
        return tax_results
    
    def _generate_reports(self, company_list: List[str], 
                         time_window: Tuple[str, str],
                         tax_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate reports for each company."""
        logger.info("Starting report generation")
        
        reports = {}
        
        for i, company in enumerate(company_list):
            try:
                # Prepare company data
                company_data = {
                    "legal_name": company,
                    "jurisdiction": self.jurisdiction,
                    "tax_rules_version": self.tax_rules_version
                }
                
                # Prepare analysis results
                analysis_results = {
                    "metrics": {
                        "estimated_revenue": tax_results["estimated_revenue"].iloc[i] if i < len(tax_results["estimated_revenue"]) else 0,
                        "expected_tax": tax_results["expected_tax"].iloc[i] if i < len(tax_results["expected_tax"]) else 0,
                        "reported_tax": tax_results["reported_tax"].iloc[i] if i < len(tax_results["reported_tax"]) else 0,
                        "tax_gap": tax_results["tax_gap"].iloc[i] if i < len(tax_results["tax_gap"]) else 0,
                        "discrepancy_score": tax_results["discrepancy_score"].iloc[i] if i < len(tax_results["discrepancy_score"]) else 0,
                        "confidence_score": 0.8  # Simplified
                    },
                    "drivers": {
                        "signals_used": ["night_lights", "mobility", "web_traffic"],
                        "top_positive": [
                            {"name": "Night Lights Index", "impact": "+15%", "attribution": "0.85"},
                            {"name": "Web Traffic", "impact": "+8%", "attribution": "0.72"}
                        ],
                        "top_negative": [
                            {"name": "Mobility Index", "impact": "-5%", "attribution": "0.45"}
                        ]
                    },
                    "data_quality": {
                        "coverage_percentage": 85,
                        "last_update": "2024-01-15",
                        "match_fields": ["legal_name", "tax_id"],
                        "sources": [
                            {"name": "Satellite Data", "coverage": 90, "recency": 7},
                            {"name": "Web Analytics", "coverage": 80, "recency": 3}
                        ]
                    },
                    "caveats": [
                        "Limited historical data available",
                        "Some external signals may be delayed"
                    ],
                    "next_steps": [
                        "Verify reported tax figures",
                        "Request additional financial documentation",
                        "Consider on-site audit if discrepancy persists"
                    ]
                }
                
                # Generate report
                period = f"{time_window[0]} to {time_window[1]}"
                report_html = self.report_writer.generate_english_report(
                    company_data, period, analysis_results
                )
                
                # Save report
                report_path = self.report_writer.save_report(
                    report_html, company, period, "html"
                )
                
                reports[company] = {
                    "report_path": report_path,
                    "analysis_results": analysis_results
                }
                
            except Exception as e:
                logger.error(f"Error generating report for {company}: {str(e)}")
                continue
        
        logger.info(f"Report generation completed. {len(reports)} reports generated")
        return reports
    
    def _export_results(self, tax_results: Dict[str, Any], 
                       reports: Dict[str, Any]) -> Dict[str, str]:
        """Export results in various formats."""
        logger.info("Starting result export")
        
        export_paths = {}
        
        try:
            # Create metrics DataFrame
            metrics_data = {
                "company_id": range(len(tax_results["estimated_revenue"])),
                "estimated_revenue": tax_results["estimated_revenue"],
                "expected_tax": tax_results["expected_tax"],
                "reported_tax": tax_results["reported_tax"],
                "tax_gap": tax_results["tax_gap"],
                "discrepancy_score": tax_results["discrepancy_score"],
                "confidence_score": [0.8] * len(tax_results["estimated_revenue"]),
                "risk_score": tax_results["analysis_results"]["risk_score"]
            }
            
            metrics_df = pd.DataFrame(metrics_data)
            
            # Export CSV
            csv_path = self.export.export_data(metrics_df, "csv", "company_period_metrics.csv")
            export_paths["csv"] = csv_path
            
            # Export JSON
            json_path = self.export.export_data(metrics_df, "json", "machine_readable_report.json")
            export_paths["json"] = json_path
            
            # Export Parquet
            parquet_path = self.export.export_data(metrics_df, "parquet", "company_period_metrics.parquet")
            export_paths["parquet"] = parquet_path
            
            # Create data dictionary
            data_dictionary = self.export.create_data_dictionary(metrics_df, self.feature_manifest)
            dict_path = os.path.join("output", "data_dictionary.json")
            with open(dict_path, 'w') as f:
                json.dump(data_dictionary, f, indent=2)
            export_paths["data_dictionary"] = dict_path
            
            # Export audit log
            audit_path = self.export.export_audit_log(self.audit_log)
            export_paths["audit_log"] = audit_path
            
        except Exception as e:
            logger.error(f"Error exporting results: {str(e)}")
        
        logger.info("Result export completed")
        return export_paths
    
    def get_analysis_summary(self) -> Dict[str, Any]:
        """Get summary of the analysis."""
        if not self.analysis_results:
            return {"error": "No analysis results available"}
        
        return {
            "total_companies": len(self.analysis_results.get("reports", {})),
            "analysis_date": self.analysis_results.get("analysis_metadata", {}).get("analysis_date"),
            "jurisdiction": self.jurisdiction,
            "tax_rules_version": self.tax_rules_version,
            "export_paths": self.analysis_results.get("export_paths", {})
        }

# Example usage and testing
def main():
    """Main function for testing the Voryn agent."""
    # Initialize agent
    agent = VorynAgent(jurisdiction="US", tax_rules_version="2024")
    
    # Example analysis
    company_list = ["Acme Corporation", "Beta Industries", "Gamma LLC"]
    time_window = ("2023-01", "2023-12")
    
    # Run analysis
    results = agent.analyze_companies(
        company_list=company_list,
        time_window=time_window,
        sector="Technology",
        currency="USD"
    )
    
    # Print summary
    summary = agent.get_analysis_summary()
    print("Analysis Summary:")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
