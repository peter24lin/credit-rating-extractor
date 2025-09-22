#!/usr/bin/env python3
"""
Simple Example: Ford Credit Analysis using Bedrock
Demonstrates how to analyze Ford's credit risk with custom prompts
"""

from modules.llm.credit_analyst import CreditAnalyst
from pathlib import Path


def main():
    """Simple example of Ford credit analysis"""
    
    print("🏦 Ford Motor Company - Credit Risk Analysis")
    print("="*50)
    
    # Initialize the analyst
    analyst = CreditAnalyst()
    
    # Path to Ford's comprehensive data
    ford_data_path = "outputs/FORD_MOTOR_CO_F/llm_input.json"
    
    if not Path(ford_data_path).exists():
        print("❌ Ford data not found. Please run the credit watch system first:")
        print("   python test_credit_watch.py")
        return
    
    print(f"✅ Ford data loaded: {Path(ford_data_path).stat().st_size / 1024:.1f}KB")
    
    # Example 1: Default analysis
    print("\n🔍 Running comprehensive credit analysis...")
    result = analyst.analyze_ford_credit(ford_data_path)
    
    if 'error' not in result:
        print("✅ Analysis completed successfully!")
        print(f"📊 Tokens used: {result['usage_info']['total_tokens']:,}")
        
        # Display key findings
        print("\n" + "="*60)
        print("KEY FINDINGS")
        print("="*60)
        
        if result.get('downgrade_probability'):
            print(f"📈 Downgrade Probability: {result['downgrade_probability']}")
        
        if result.get('recommendation'):
            print(f"💡 Recommendation: {result['recommendation']}")
        
        print(f"\n📄 Full analysis available in result object")
        
    else:
        print(f"❌ Analysis failed: {result['error']}")


def custom_prompt_example():
    """Example with custom prompt"""
    
    print("\n🎯 Custom Prompt Example")
    print("="*40)
    
    analyst = CreditAnalyst()
    ford_data_path = "outputs/FORD_MOTOR_CO_F/llm_input.json"
    
    # Custom analysis focusing on EV transition
    custom_prompt = """
    Focus specifically on Ford's electric vehicle transition strategy and 
    how it impacts credit risk. Consider:
    1. EV market competition from Tesla, Chinese automakers
    2. Capital requirements for EV infrastructure
    3. Risk of stranded ICE assets
    4. EV profitability timeline
    """
    
    print("🔍 Analyzing EV transition risks...")
    result = analyst.analyze_ford_credit(
        llm_data_path=ford_data_path,
        custom_prompt=custom_prompt
    )
    
    if 'error' not in result:
        print("✅ EV analysis completed!")
        print(f"📊 Tokens used: {result['usage_info']['total_tokens']:,}")
        
        # Show snippet of analysis
        raw_response = result.get('raw_response', '')
        if raw_response:
            print(f"\n📄 Analysis Preview:")
            print(f"{raw_response[:500]}...")
        
    else:
        print(f"❌ EV analysis failed: {result['error']}")


if __name__ == "__main__":
    # Run main analysis
    main()
    
    # Run custom prompt example
    custom_prompt_example()
    
    print("\n🎉 Ford credit analysis examples completed!")
    print("\nTo run interactive analysis:")
    print("   python test_bedrock_analysis.py")