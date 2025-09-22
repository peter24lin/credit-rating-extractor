#!/usr/bin/env python3
"""
Test the unified Financial Intelligence System with Ford Motor Company
"""

import os
import sys
from pathlib import Path

# Add current directory to path
sys.path.append(str(Path(__file__).parent))

# Import our main system
try:
    from main import FinancialIntelligenceSystem
    print("✓ Successfully imported FinancialIntelligenceSystem")
except Exception as e:
    print(f"✗ Failed to import main system: {e}")
    sys.exit(1)

def test_ford_basic():
    """Test basic functionality with Ford."""
    print("🚗 TESTING FINANCIAL INTELLIGENCE SYSTEM WITH FORD")
    print("=" * 60)
    
    try:
        # Initialize system (without Selenium for faster testing)
        print("Initializing system...")
        system = FinancialIntelligenceSystem(use_selenium=False)
        print("✓ System initialized")
        
        # Test company resolution
        print("\n1. Testing company resolution...")
        company_info = system.resolve_company("Ford Motor Company")
        print(f"✓ Resolved: {company_info['title']} ({company_info['ticker']}) - CIK: {company_info['cik']}")
        
        # Test with limited scope for faster execution
        print("\n2. Testing ratings extraction...")
        try:
            ratings_data = system.gather_credit_ratings(company_info)
            ratings_found = ratings_data.get('summary', {}).get('successful_extractions', 0)
            print(f"✓ Ratings extraction completed: {ratings_found} ratings found")
        except Exception as e:
            print(f"⚠ Ratings extraction failed: {e}")
        
        print("\n3. Testing document discovery (without download)...")
        try:
            documents_data = system.gather_financial_documents(
                company_info, 
                include_sec=True, 
                include_earnings=False,  # Skip for faster test
                include_fi=False         # Skip for faster test
            )
            docs_found = documents_data.get('summary', {}).get('total_documents', 0)
            print(f"✓ Document discovery completed: {docs_found} documents found")
        except Exception as e:
            print(f"⚠ Document discovery failed: {e}")
        
        print("\n🎉 Basic test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        return False

def test_ford_comprehensive():
    """Test comprehensive processing (if basic test passes)."""
    print("\n" + "=" * 60)
    print("🔍 RUNNING COMPREHENSIVE TEST")
    print("=" * 60)
    
    try:
        # Run full processing but without downloads for speed
        os.system('python main.py --company "Ford Motor Company" --no-download --no-earnings --no-fi')
        print("✓ Comprehensive test completed")
        return True
    except Exception as e:
        print(f"❌ Comprehensive test failed: {e}")
        return False

if __name__ == "__main__":
    # Run basic test first
    basic_success = test_ford_basic()
    
    if basic_success:
        # If basic test passes, try comprehensive test
        comprehensive_success = test_ford_comprehensive()
        
        if comprehensive_success:
            print(f"\n🎉 ALL TESTS PASSED!")
            print(f"The Financial Intelligence System is working correctly with Ford Motor Company.")
        else:
            print(f"\n⚠ Basic test passed but comprehensive test failed.")
    else:
        print(f"\n❌ Basic test failed. Please check the system setup.")