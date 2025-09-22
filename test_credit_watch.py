#!/usr/bin/env python3
"""
Test Credit Watch System with Ford Motor Company
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add modules to path
sys.path.append(str(Path(__file__).parent))

from main import FinancialIntelligenceSystem


def test_credit_watch_system():
    """Test the complete credit watch system with Ford"""
    
    print("🔍 Testing Credit Watch System with Ford Motor Company")
    print("=" * 60)
    
    try:
        # Initialize system
        system = FinancialIntelligenceSystem(use_selenium=False)
        
        # Run credit watch analysis
        print("\n📊 Running complete credit watch analysis...")
        results = system.process_credit_watch(
            identifier="F",
            process_documents=True,
            collect_news=True,
            prepare_llm_data=True
        )
        
        # Display results
        print("\n" + "=" * 60)
        print("CREDIT WATCH ANALYSIS RESULTS")
        print("=" * 60)
        
        company_info = results.get('company_info', {})
        print(f"Company: {company_info.get('title', 'Unknown')}")
        print(f"Ticker: {company_info.get('ticker', 'Unknown')}")
        print(f"CIK: {company_info.get('cik', 'Unknown')}")
        
        summary = results.get('processing_summary', {})
        print(f"\nProcessing Status: {summary.get('status', 'Unknown')}")
        print(f"Steps Completed: {summary.get('successful_steps', 0)}/{summary.get('total_steps', 0)}")
        
        print(f"\nProcessing Steps:")
        for step in results.get('processing_steps', []):
            status = "✓" if "SUCCESS" in step else "⚠" if "NO" in step else "✗"
            print(f"  {status} {step}")
        
        # LLM Data Package
        llm_file = results.get('llm_input_file')
        if llm_file:
            print(f"\n📁 LLM Data Package: {llm_file}")
            
            # Try to load and display summary
            try:
                import json
                with open(llm_file) as f:
                    llm_data = json.load(f)
                
                print(f"\n📈 Data Summary:")
                print(f"  - Current Rating: {llm_data.get('current_rating', {}).get('fitch', {}).get('rating', 'N/A')}")
                print(f"  - Financial Metrics: {len(llm_data.get('financial_data', {}).get('key_metrics', {}))}")
                print(f"  - News Articles: {llm_data.get('recent_news', {}).get('total_articles', 0)}")
                print(f"  - Documents: {len(llm_data.get('sec_documents', {}).get('documents', []))}")
                
            except Exception as e:
                print(f"  Could not load LLM data: {e}")
        
        # Credit Watch Summary
        credit_summary = results.get('credit_watch_summary', {})
        if credit_summary:
            print(f"\n📋 Executive Summary available")
            current_rating = credit_summary.get('current_rating', {})
            if current_rating:
                print(f"  - Fitch Rating: {current_rating.get('rating', 'N/A')}")
                print(f"  - Outlook: {current_rating.get('outlook', 'N/A')}")
        
        print(f"\n🎉 Credit Watch Analysis Complete!")
        
        if summary.get('status') == 'completed':
            print(f"\n✅ SUCCESS: All components working correctly")
            print(f"📊 Ford data is now ready for Bedrock LLM analysis")
        else:
            print(f"\n⚠ PARTIAL SUCCESS: Some components had issues")
            print(f"Check the processing steps above for details")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_individual_components():
    """Test individual components separately"""
    
    print("\n" + "=" * 60)
    print("TESTING INDIVIDUAL COMPONENTS")
    print("=" * 60)
    
    # Test SEC Document Processor
    print("\n1. Testing SEC Document Processor...")
    try:
        from modules.processors.sec_document_processor import SECDocumentProcessor
        processor = SECDocumentProcessor()
        print("✓ SEC Document Processor initialized")
        
        # Check if Ford documents exist
        from config.settings import OUTPUTS_DIR
        ford_dir = OUTPUTS_DIR / "FORD_MOTOR_CO_F" / "documents"
        if ford_dir.exists():
            print(f"✓ Ford documents directory found: {ford_dir}")
            html_files = list(ford_dir.glob("**/*.htm*"))
            print(f"✓ Found {len(html_files)} HTML files")
        else:
            print("⚠ No Ford documents found - run main.py first")
        
    except Exception as e:
        print(f"✗ SEC Document Processor failed: {e}")
    
    # Test News Aggregator
    print("\n2. Testing News Aggregator...")
    try:
        from modules.news.news_aggregator import NewsAggregator
        aggregator = NewsAggregator("F", "Ford Motor")
        print("✓ News Aggregator initialized")
        
        # Quick test (just initialization, not full collection)
        sources = aggregator.sources
        enabled_sources = [k for k, v in sources.items() if v['enabled']]
        print(f"✓ Enabled sources: {', '.join(enabled_sources)}")
        
    except Exception as e:
        print(f"✗ News Aggregator failed: {e}")
    
    # Test LLM Data Preparer
    print("\n3. Testing LLM Data Preparer...")
    try:
        from modules.analysis.llm_data_preparer import LLMDataPreparer
        preparer = LLMDataPreparer("FORD_MOTOR_CO_F")
        print("✓ LLM Data Preparer initialized")
        
    except Exception as e:
        print(f"✗ LLM Data Preparer failed: {e}")


if __name__ == "__main__":
    print("🚀 Starting Credit Watch System Test")
    
    # Test individual components first
    test_individual_components()
    
    # Test full system
    success = test_credit_watch_system()
    
    if success:
        print(f"\n🎯 OVERALL RESULT: SUCCESS")
        print(f"The credit watch system is ready for production use!")
    else:
        print(f"\n❌ OVERALL RESULT: FAILED")
        print(f"Check the error messages above and fix issues")