"""
Reporting module for Voryn agent.
Handles English report generation and export functionality.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
import logging
from datetime import datetime
import json
import os
from jinja2 import Template
from config import config

logger = logging.getLogger(__name__)

class ReportWriter:
    """Report generation and writing."""
    
    def __init__(self):
        self.template_dir = "templates"
        self.output_dir = "output"
        self.report_templates = {}
        self._load_templates()
    
    def _load_templates(self):
        """Load report templates."""
        # English report template
        self.report_templates["english_report"] = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>{{ company_name }} — {{ period }} Discrepancy Analysis</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
                .summary { background-color: #e8f4fd; padding: 15px; margin: 20px 0; border-left: 4px solid #2196F3; }
                .metrics { background-color: #f9f9f9; padding: 15px; margin: 20px 0; }
                .drivers { background-color: #fff3cd; padding: 15px; margin: 20px 0; border-left: 4px solid #ffc107; }
                .data-quality { background-color: #d1ecf1; padding: 15px; margin: 20px 0; border-left: 4px solid #17a2b8; }
                .caveats { background-color: #f8d7da; padding: 15px; margin: 20px 0; border-left: 4px solid #dc3545; }
                .next-steps { background-color: #d4edda; padding: 15px; margin: 20px 0; border-left: 4px solid #28a745; }
                table { width: 100%; border-collapse: collapse; margin: 10px 0; }
                th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
                th { background-color: #f2f2f2; }
                .metric-value { font-weight: bold; color: #2c3e50; }
                .high-risk { color: #e74c3c; font-weight: bold; }
                .medium-risk { color: #f39c12; font-weight: bold; }
                .low-risk { color: #27ae60; font-weight: bold; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>{{ company_name }} — {{ period }} Discrepancy Analysis</h1>
                <p><strong>Generated:</strong> {{ generation_date }}</p>
                <p><strong>Jurisdiction:</strong> {{ jurisdiction }}</p>
                <p><strong>Tax Rules Version:</strong> {{ tax_rules_version }}</p>
            </div>
            
            <div class="summary">
                <h2>Executive Summary</h2>
                <p>In {{ period }}, we estimate revenue of <span class="metric-value">{{ estimated_revenue }}</span> ± {{ prediction_interval }}. 
                Applying {{ jurisdiction }} rules version {{ tax_rules_version }}, expected tax is <span class="metric-value">{{ expected_tax }}</span>. 
                Reported tax was <span class="metric-value">{{ reported_tax }}</span>. 
                The estimated tax gap is <span class="metric-value">{{ tax_gap }}</span> ({{ gap_direction }}). 
                Confidence is <span class="confidence-level">{{ confidence_level }}</span> because {{ confidence_reason }}.</p>
            </div>
            
            <div class="metrics">
                <h2>Key Metrics</h2>
                <table>
                    <tr><th>Metric</th><th>Value</th><th>Confidence</th></tr>
                    <tr><td>Estimated Revenue</td><td class="metric-value">{{ estimated_revenue }}</td><td>{{ revenue_confidence }}</td></tr>
                    <tr><td>Expected Tax</td><td class="metric-value">{{ expected_tax }}</td><td>{{ tax_confidence }}</td></tr>
                    <tr><td>Reported Tax</td><td class="metric-value">{{ reported_tax }}</td><td>{{ reported_confidence }}</td></tr>
                    <tr><td>Tax Gap</td><td class="metric-value">{{ tax_gap }}</td><td>{{ gap_confidence }}</td></tr>
                    <tr><td>Discrepancy Score</td><td class="metric-value">{{ discrepancy_score }}</td><td>{{ score_confidence }}</td></tr>
                </table>
            </div>
            
            <div class="drivers">
                <h2>How it was calculated</h2>
                <p>We combined sector-specific models with external activity signals including {{ signal_list }}. 
                The largest drivers that increased the estimate were {{ positive_drivers }}. 
                The largest drivers that decreased it were {{ negative_drivers }}.</p>
                
                <h3>Top Positive Drivers</h3>
                <ul>
                {% for driver in top_positive_drivers %}
                    <li>{{ driver.name }}: {{ driver.impact }} ({{ driver.attribution }})</li>
                {% endfor %}
                </ul>
                
                <h3>Top Negative Drivers</h3>
                <ul>
                {% for driver in top_negative_drivers %}
                    <li>{{ driver.name }}: {{ driver.impact }} ({{ driver.attribution }})</li>
                {% endfor %}
                </ul>
            </div>
            
            <div class="data-quality">
                <h2>Data Quality</h2>
                <p>Coverage {{ data_coverage }}%; last update {{ last_update }}; entity matched via {{ entity_match_fields }}.</p>
                
                <h3>Data Sources Used</h3>
                <ul>
                {% for source in data_sources %}
                    <li>{{ source.name }}: {{ source.coverage }}% coverage, {{ source.recency }} days old</li>
                {% endfor %}
                </ul>
            </div>
            
            <div class="caveats">
                <h2>Caveats</h2>
                <ul>
                {% for caveat in caveats %}
                    <li>{{ caveat }}</li>
                {% endfor %}
                </ul>
            </div>
            
            <div class="next-steps">
                <h2>Next Steps</h2>
                <ul>
                {% for step in next_steps %}
                    <li>{{ step }}</li>
                {% endfor %}
                </ul>
            </div>
        </body>
        </html>
        """
    
    def generate_english_report(self, company_data: Dict[str, Any], 
                              period: str, 
                              analysis_results: Dict[str, Any]) -> str:
        """
        Generate English report for a company and period.
        
        Args:
            company_data: Company information
            period: Analysis period
            analysis_results: Analysis results
            
        Returns:
            HTML report string
        """
        template = Template(self.report_templates["english_report"])
        
        # Prepare template data
        template_data = self._prepare_template_data(company_data, period, analysis_results)
        
        # Render template
        html_report = template.render(**template_data)
        
        return html_report
    
    def _prepare_template_data(self, company_data: Dict[str, Any], 
                              period: str, 
                              analysis_results: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare data for template rendering."""
        # Extract key metrics
        metrics = analysis_results.get("metrics", {})
        drivers = analysis_results.get("drivers", {})
        data_quality = analysis_results.get("data_quality", {})
        
        # Format currency values
        def format_currency(value):
            if pd.isna(value):
                return "N/A"
            return f"${value:,.2f}"
        
        def format_percentage(value):
            if pd.isna(value):
                return "N/A"
            return f"{value:.1%}"
        
        # Determine confidence level and risk
        confidence_level = self._determine_confidence_level(metrics.get("confidence_score", 0.5))
        risk_level = self._determine_risk_level(metrics.get("discrepancy_score", 0.0))
        
        return {
            "company_name": company_data.get("legal_name", "Unknown Company"),
            "period": period,
            "generation_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "jurisdiction": company_data.get("jurisdiction", "US"),
            "tax_rules_version": company_data.get("tax_rules_version", "2024"),
            
            # Metrics
            "estimated_revenue": format_currency(metrics.get("estimated_revenue", 0)),
            "expected_tax": format_currency(metrics.get("expected_tax", 0)),
            "reported_tax": format_currency(metrics.get("reported_tax", 0)),
            "tax_gap": format_currency(metrics.get("tax_gap", 0)),
            "discrepancy_score": format_percentage(metrics.get("discrepancy_score", 0)),
            "prediction_interval": format_currency(metrics.get("prediction_interval", 0)),
            
            # Confidence levels
            "confidence_level": confidence_level,
            "revenue_confidence": confidence_level,
            "tax_confidence": confidence_level,
            "reported_confidence": "High" if metrics.get("reported_tax", 0) > 0 else "Low",
            "gap_confidence": confidence_level,
            "score_confidence": confidence_level,
            
            # Gap direction
            "gap_direction": "under-reported" if metrics.get("tax_gap", 0) > 0 else "over-reported",
            "confidence_reason": self._get_confidence_reason(metrics, data_quality),
            
            # Drivers
            "signal_list": ", ".join(drivers.get("signals_used", [])),
            "positive_drivers": ", ".join([d["name"] for d in drivers.get("top_positive", [])]),
            "negative_drivers": ", ".join([d["name"] for d in drivers.get("top_negative", [])]),
            "top_positive_drivers": drivers.get("top_positive", []),
            "top_negative_drivers": drivers.get("top_negative", []),
            
            # Data quality
            "data_coverage": data_quality.get("coverage_percentage", 0),
            "last_update": data_quality.get("last_update", "Unknown"),
            "entity_match_fields": ", ".join(data_quality.get("match_fields", [])),
            "data_sources": data_quality.get("sources", []),
            
            # Caveats and next steps
            "caveats": analysis_results.get("caveats", []),
            "next_steps": analysis_results.get("next_steps", [])
        }
    
    def _determine_confidence_level(self, confidence_score: float) -> str:
        """Determine confidence level from score."""
        if confidence_score >= 0.8:
            return "High"
        elif confidence_score >= 0.6:
            return "Medium"
        else:
            return "Low"
    
    def _determine_risk_level(self, discrepancy_score: float) -> str:
        """Determine risk level from discrepancy score."""
        if discrepancy_score >= 0.7:
            return "High"
        elif discrepancy_score >= 0.4:
            return "Medium"
        else:
            return "Low"
    
    def _get_confidence_reason(self, metrics: Dict[str, Any], 
                            data_quality: Dict[str, Any]) -> str:
        """Get human-readable confidence reason."""
        reasons = []
        
        coverage = data_quality.get("coverage_percentage", 0)
        if coverage >= 80:
            reasons.append("high data coverage")
        elif coverage >= 60:
            reasons.append("moderate data coverage")
        else:
            reasons.append("limited data coverage")
        
        signal_agreement = metrics.get("signal_agreement", 0.5)
        if signal_agreement >= 0.8:
            reasons.append("strong signal agreement")
        elif signal_agreement >= 0.6:
            reasons.append("moderate signal agreement")
        else:
            reasons.append("weak signal agreement")
        
        model_stability = metrics.get("model_stability", 0.5)
        if model_stability >= 0.8:
            reasons.append("stable model predictions")
        else:
            reasons.append("variable model predictions")
        
        return ", ".join(reasons)
    
    def save_report(self, report_html: str, company_name: str, period: str, 
                   format: str = "html") -> str:
        """Save report to file."""
        # Clean company name for filename
        safe_company_name = "".join(c for c in company_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_company_name = safe_company_name.replace(' ', '_')
        
        # Create filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_company_name}_{period}_{timestamp}.{format}"
        filepath = os.path.join(self.output_dir, filename)
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        
        # Save file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_html)
        
        logger.info(f"Report saved to {filepath}")
        return filepath

class Export:
    """Data export functionality."""
    
    def __init__(self):
        self.output_dir = "output"
        os.makedirs(self.output_dir, exist_ok=True)
    
    def export_data(self, data: pd.DataFrame, format: str = "csv", 
                   filename: str = None) -> str:
        """
        Export data in specified format.
        
        Args:
            data: DataFrame to export
            format: Export format (csv, json, parquet, pdf)
            filename: Optional filename
            
        Returns:
            Path to exported file
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"voryn_export_{timestamp}.{format}"
        
        filepath = os.path.join(self.output_dir, filename)
        
        if format == "csv":
            data.to_csv(filepath, index=True)
        elif format == "json":
            data.to_json(filepath, orient='records', date_format='iso')
        elif format == "parquet":
            data.to_parquet(filepath, index=True)
        elif format == "pdf":
            self._export_to_pdf(data, filepath)
        else:
            raise ValueError(f"Unsupported export format: {format}")
        
        logger.info(f"Data exported to {filepath}")
        return filepath
    
    def _export_to_pdf(self, data: pd.DataFrame, filepath: str):
        """Export DataFrame to PDF."""
        try:
            from matplotlib.backends.backend_pdf import PdfPages
            import matplotlib.pyplot as plt
            
            with PdfPages(filepath) as pdf:
                # Create a figure with the data
                fig, ax = plt.subplots(figsize=(12, 8))
                ax.axis('tight')
                ax.axis('off')
                
                # Create table
                table = ax.table(cellText=data.values,
                               colLabels=data.columns,
                               cellLoc='center',
                               loc='center')
                table.auto_set_font_size(False)
                table.set_fontsize(8)
                table.scale(1.2, 1.5)
                
                pdf.savefig(fig, bbox_inches='tight')
                plt.close()
                
        except ImportError:
            logger.warning("matplotlib not available for PDF export, saving as CSV instead")
            data.to_csv(filepath.replace('.pdf', '.csv'), index=True)
    
    def create_data_dictionary(self, data: pd.DataFrame, 
                             feature_manifest: Dict[str, Any]) -> Dict[str, Any]:
        """Create data dictionary for exported data."""
        dictionary = {
            "dataset_info": {
                "name": "Voryn Analysis Results",
                "description": "Under-reporting detection analysis results",
                "generated": datetime.now().isoformat(),
                "shape": data.shape,
                "columns": len(data.columns)
            },
            "columns": {}
        }
        
        for col in data.columns:
            col_info = {
                "dtype": str(data[col].dtype),
                "description": self._get_column_description(col),
                "null_count": data[col].isnull().sum(),
                "unique_count": data[col].nunique(),
                "sample_values": data[col].dropna().head(3).tolist()
            }
            
            if data[col].dtype in ['int64', 'float64']:
                col_info.update({
                    "min": data[col].min(),
                    "max": data[col].max(),
                    "mean": data[col].mean(),
                    "std": data[col].std()
                })
            
            dictionary["columns"][col] = col_info
        
        return dictionary
    
    def _get_column_description(self, column_name: str) -> str:
        """Get human-readable description for column."""
        descriptions = {
            "estimated_revenue": "Estimated revenue based on activity proxies and models",
            "expected_tax": "Expected tax liability based on jurisdiction rules",
            "reported_tax": "Reported tax from official filings",
            "tax_gap": "Difference between expected and reported tax",
            "discrepancy_score": "Normalized discrepancy score (0-1)",
            "confidence_score": "Confidence level in the analysis (0-1)",
            "risk_score": "Overall risk score for under-reporting (0-1)",
            "company_id": "Unique identifier for the company",
            "period": "Analysis period (YYYY-MM format)",
            "sector": "Business sector classification",
            "jurisdiction": "Tax jurisdiction"
        }
        
        return descriptions.get(column_name, f"Column: {column_name}")
    
    def export_audit_log(self, audit_log: List[Dict[str, Any]], 
                        filename: str = None) -> str:
        """Export audit log to file."""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"voryn_audit_log_{timestamp}.json"
        
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w') as f:
            json.dump(audit_log, f, indent=2, default=str)
        
        logger.info(f"Audit log exported to {filepath}")
        return filepath
