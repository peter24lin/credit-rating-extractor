#!/usr/bin/env python3
"""
Interactive Test Script for Bedrock Credit Analysis
Test Ford credit risk analysis using AWS Bedrock Claude Sonnet 4
"""

import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add modules to path
sys.path.append(str(Path(__file__).parent))

from modules.llm.credit_analyst import CreditAnalyst
from modules.llm.bedrock_client import BedrockClient


def display_menu():
    """Display interactive menu options"""
    print("\n" + "="*60)
    print("FORD CREDIT RISK ANALYSIS - BEDROCK TESTING")
    print("="*60)
    print("1. Test Bedrock Connection")
    print("2. Run Default Credit Analysis")
    print("3. Custom Prompt Analysis")
    print("4. Focus Area Analysis")
    print("5. Display Analysis Results")
    print("6. Exit")
    print("="*60)


def test_connection():
    """Test Bedrock connection"""
    print("\n🔍 Testing Bedrock Connection...")
    try:
        client = BedrockClient()
        
        messages = [
            {
                'role': 'user',
                'content': [{'text': 'Hello! Please confirm you can provide credit risk analysis.'}]
            }
        ]
        
        response = client.converse(messages, max_tokens=100)
        text_response = client.extract_text_response(response)
        usage = client.get_usage_info(response)
        
        print(f"✅ Connection successful!")
        print(f"Model: {client.model_id}")
        print(f"Region: {client.region}")
        print(f"Response: {text_response}")
        print(f"Token usage: {usage}")
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")


def run_default_analysis():
    """Run default Ford credit analysis"""
    print("\n🔍 Running Default Ford Credit Analysis...")
    
    try:
        analyst = CreditAnalyst()
        llm_data_path = "outputs/FORD_MOTOR_CO_F/llm_input.json"
        
        if not Path(llm_data_path).exists():
            print(f"❌ Ford data not found at: {llm_data_path}")
            print("Please run the credit watch system first to generate Ford data.")
            return None
        
        result = analyst.analyze_ford_credit(llm_data_path)
        return result
        
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        return None


def run_custom_analysis():
    """Run analysis with custom prompt"""
    print("\n📝 Custom Prompt Analysis")
    print("="*40)
    
    custom_prompt = input("Enter your custom analysis prompt: ").strip()
    if not custom_prompt:
        print("❌ No prompt provided.")
        return None
    
    print(f"\n🔍 Analyzing with custom prompt: '{custom_prompt[:50]}...'")
    
    try:
        analyst = CreditAnalyst()
        llm_data_path = "outputs/FORD_MOTOR_CO_F/llm_input.json"
        
        result = analyst.analyze_ford_credit(
            llm_data_path=llm_data_path,
            custom_prompt=custom_prompt
        )
        return result
        
    except Exception as e:
        print(f"❌ Custom analysis failed: {e}")
        return None


def run_focus_analysis():
    """Run analysis with specific focus area"""
    print("\n🎯 Focus Area Analysis")
    print("="*40)
    print("Available focus areas:")
    print("1. ev_transition - Electric vehicle transition risks")
    print("2. debt_levels - Debt and leverage analysis")
    print("3. competition - Competitive position analysis") 
    print("4. supply_chain - Supply chain and manufacturing risks")
    print("5. regulatory - Regulatory and policy impacts")
    
    choice = input("\nSelect focus area (1-5): ").strip()
    
    focus_map = {
        '1': 'ev_transition',
        '2': 'debt_levels', 
        '3': 'competition',
        '4': 'supply_chain',
        '5': 'regulatory'
    }
    
    if choice not in focus_map:
        print("❌ Invalid choice.")
        return None
    
    focus_area = focus_map[choice]
    print(f"\n🔍 Analyzing with focus on: {focus_area.replace('_', ' ')}")
    
    try:
        analyst = CreditAnalyst()
        llm_data_path = "outputs/FORD_MOTOR_CO_F/llm_input.json"
        
        result = analyst.analyze_ford_credit(
            llm_data_path=llm_data_path,
            focus_area=focus_area
        )
        return result
        
    except Exception as e:
        print(f"❌ Focus analysis failed: {e}")
        return None


def display_results(result):
    """Display analysis results in formatted way"""
    if not result or 'error' in result:
        print(f"❌ No valid results to display. Error: {result.get('error', 'Unknown')}")
        return
    
    print("\n" + "="*80)
    print("FORD MOTOR COMPANY - CREDIT RISK ANALYSIS RESULTS")
    print("="*80)
    
    # Executive Summary
    if result.get('executive_summary'):
        print(f"\n📋 EXECUTIVE SUMMARY:")
        print(f"{result['executive_summary']}")
    
    # Downgrade Probability
    if result.get('downgrade_probability'):
        print(f"\n📊 DOWNGRADE PROBABILITY:")
        print(f"{result['downgrade_probability']}")
    
    # Key Risks
    if result.get('key_risks'):
        print(f"\n⚠️ KEY RISK FACTORS:")
        for i, risk in enumerate(result['key_risks'][:5], 1):
            print(f"{i}. {risk}")
    
    # Positive Factors
    if result.get('positive_factors'):
        print(f"\n✅ POSITIVE FACTORS:")
        print(f"{result['positive_factors']}")
    
    # Recommendation
    if result.get('recommendation'):
        print(f"\n💡 RECOMMENDATION:")
        print(f"{result['recommendation']}")
    
    # Usage Info
    if result.get('usage_info'):
        usage = result['usage_info']
        print(f"\n📊 TOKEN USAGE:")
        print(f"Input: {usage.get('input_tokens', 0):,} | Output: {usage.get('output_tokens', 0):,} | Total: {usage.get('total_tokens', 0):,}")
    
    # Full response option
    print(f"\n" + "="*80)
    show_full = input("Show full analysis response? (y/n): ").strip().lower()
    if show_full == 'y':
        print(f"\n📄 FULL ANALYSIS:")
        print(f"{result.get('raw_response', 'No raw response available')}")


def main():
    """Main interactive loop"""
    print("🚀 Ford Credit Analysis - AWS Bedrock Testing")
    
    last_result = None
    
    while True:
        display_menu()
        choice = input("Select option (1-6): ").strip()
        
        if choice == '1':
            test_connection()
            
        elif choice == '2':
            result = run_default_analysis()
            if result:
                last_result = result
                print("\n✅ Analysis completed! Use option 5 to view results.")
            
        elif choice == '3':
            result = run_custom_analysis()
            if result:
                last_result = result
                print("\n✅ Custom analysis completed! Use option 5 to view results.")
            
        elif choice == '4':
            result = run_focus_analysis()
            if result:
                last_result = result
                print("\n✅ Focus analysis completed! Use option 5 to view results.")
            
        elif choice == '5':
            if last_result:
                display_results(last_result)
            else:
                print("\n❌ No analysis results available. Run analysis first (options 2-4).")
            
        elif choice == '6':
            print("\n👋 Goodbye!")
            break
            
        else:
            print("\n❌ Invalid choice. Please select 1-6.")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()