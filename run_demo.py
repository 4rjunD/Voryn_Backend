"""
Demo script for Voryn agent.
Demonstrates the complete workflow with sample data.
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import json
from voryn_agent import VorynAgent

def create_sample_data():
    """Create sample data for demonstration."""
    print("Creating sample data...")
    
    # Create sample company data
    companies = ["Acme Corporation", "Beta Industries", "Gamma LLC", "Delta Enterprises"]
    sectors = ["Technology", "Manufacturing", "Retail", "Services"]
    
    # Generate time series data
    dates = pd.date_range(start="2023-01-01", end="2023-12-31", freq="M")
    
    sample_data = []
    for i, company in enumerate(companies):
        for date in dates:
            # Generate realistic revenue data with some seasonality
            base_revenue = np.random.normal(1000000, 200000)
            seasonal_factor = 1 + 0.2 * np.sin(2 * np.pi * date.month / 12)
            revenue = base_revenue * seasonal_factor
            
            # Add some trend
            trend = 1 + (date.month - 1) * 0.02
            revenue *= trend
            
            sample_data.append({
                "company_name": company,
                "date": date,
                "revenue": max(revenue, 0),  # Ensure non-negative
                "employees": np.random.randint(50, 500),
                "sector": sectors[i],
                "jurisdiction": "US",
                "tax_id": f"TAX{i+1:03d}",
                "address": f"{100+i*10} Main St, City, State"
            })
    
    # Create DataFrame
    df = pd.DataFrame(sample_data)
    
    # Save to CSV
    os.makedirs("data", exist_ok=True)
    df.to_csv("data/sample_companies.csv", index=False)
    print(f"Sample data saved to data/sample_companies.csv ({len(df)} records)")
    
    return df

def run_demo_analysis():
    """Run a complete demo analysis."""
    print("=" * 60)
    print("VORYN UNDER-REPORTING DETECTION AGENT - DEMO")
    print("=" * 60)
    
    # Create sample data
    sample_data = create_sample_data()
    
    # Initialize Voryn agent
    print("\nInitializing Voryn agent...")
    agent = VorynAgent(jurisdiction="US", tax_rules_version="2024")
    
    # Define analysis parameters
    company_list = ["Acme Corporation", "Beta Industries", "Gamma LLC", "Delta Enterprises"]
    time_window = ("2023-01", "2023-12")
    
    print(f"\nAnalysis Parameters:")
    print(f"  Companies: {company_list}")
    print(f"  Time Window: {time_window[0]} to {time_window[1]}")
    print(f"  Jurisdiction: US")
    print(f"  Tax Rules Version: 2024")
    
    # Run analysis
    print(f"\nStarting analysis...")
    try:
        results = agent.analyze_companies(
            company_list=company_list,
            time_window=time_window,
            sector="Technology",
            currency="USD",
            dropped_files=["data/sample_companies.csv"]
        )
        
        print("Analysis completed successfully!")
        
        # Display results summary
        print(f"\n" + "=" * 40)
        print("ANALYSIS RESULTS SUMMARY")
        print("=" * 40)
        
        # Model results
        model_results = results.get("model_results", {})
        if "predictions" in model_results:
            predictions = model_results["predictions"]
            print(f"\nRevenue Estimates:")
            for i, company in enumerate(company_list):
                if i < len(predictions):
                    print(f"  {company}: ${predictions[i]:,.2f}")
        
        # Tax results
        tax_results = results.get("tax_results", {})
        if "expected_tax" in tax_results and "reported_tax" in tax_results:
            expected_tax = tax_results["expected_tax"]
            reported_tax = tax_results["reported_tax"]
            tax_gap = tax_results["tax_gap"]
            discrepancy_score = tax_results["discrepancy_score"]
            
            print(f"\nTax Analysis:")
            for i, company in enumerate(company_list):
                if i < len(expected_tax):
                    print(f"  {company}:")
                    print(f"    Expected Tax: ${expected_tax.iloc[i]:,.2f}")
                    print(f"    Reported Tax: ${reported_tax.iloc[i]:,.2f}")
                    print(f"    Tax Gap: ${tax_gap.iloc[i]:,.2f}")
                    print(f"    Discrepancy Score: {discrepancy_score.iloc[i]:.3f}")
        
        # Export paths
        export_paths = results.get("export_paths", {})
        if export_paths:
            print(f"\nExport Files:")
            for format_type, path in export_paths.items():
                if os.path.exists(path):
                    print(f"  {format_type.upper()}: {path}")
        
        # Reports
        reports = results.get("reports", {})
        if reports:
            print(f"\nCompany Reports:")
            for company, report_info in reports.items():
                report_path = report_info.get("report_path")
                if report_path and os.path.exists(report_path):
                    print(f"  {company}: {report_path}")
        
        # Analysis metadata
        metadata = results.get("analysis_metadata", {})
        print(f"\nAnalysis Metadata:")
        print(f"  Analysis Date: {metadata.get('analysis_date', 'N/A')}")
        print(f"  Companies Analyzed: {metadata.get('companies_analyzed', 'N/A')}")
        print(f"  Jurisdiction: {metadata.get('jurisdiction', 'N/A')}")
        
        print(f"\n" + "=" * 60)
        print("DEMO COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print(f"\nNext steps:")
        print(f"1. Check the 'output' directory for exported files")
        print(f"2. Open HTML reports in your browser")
        print(f"3. Review the audit log for detailed processing information")
        print(f"4. Use the web API by running: python app.py")
        
        return results
        
    except Exception as e:
        print(f"Analysis failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def test_web_api():
    """Test the web API functionality."""
    print(f"\n" + "=" * 40)
    print("TESTING WEB API")
    print("=" * 40)
    
    try:
        import requests
        
        # Test health endpoint
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            print("Web API is running")
            health_data = response.json()
            print(f"   Status: {health_data.get('status')}")
            print(f"   Agent Initialized: {health_data.get('agent_initialized')}")
        else:
            print("Web API is not responding")
            print("   Start the API with: python app.py")
            
    except ImportError:
        print("requests library not available for API testing")
        print("   Install with: pip install requests")
    except Exception as e:
        print(f"API test failed: {str(e)}")
        print("   Make sure the API is running: python app.py")

if __name__ == "__main__":
    # Run the demo
    results = run_demo_analysis()
    
    # Test web API if available
    test_web_api()
    
    print(f"\nDemo completed! Check the 'output' directory for results.")
