"""
Credit Risk Analyst using AWS Bedrock
Processes Ford financial data for credit downgrade risk assessment
"""

import json
import re
from typing import Dict, Any, Optional
from pathlib import Path
import sys

# Add modules to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from modules.llm.bedrock_client import BedrockClient


class CreditAnalyst:
    """AI-powered credit risk analyst using Bedrock Claude"""
    
    def __init__(self, region: str = None, model_id: str = None):
        self.bedrock_client = BedrockClient(region, model_id)
        
    def analyze_ford_credit(self, 
                          llm_data_path: str,
                          custom_prompt: str = None,
                          focus_area: str = None) -> Dict[str, Any]:
        """
        Analyze Ford's credit risk using comprehensive data
        
        Args:
            llm_data_path: Path to Ford LLM input JSON file
            custom_prompt: Optional custom analysis prompt
            focus_area: Optional focus area (debt, competition, ev_transition, etc.)
            
        Returns:
            Structured credit analysis results
        """
        try:
            # Load Ford data
            ford_data = self._load_ford_data(llm_data_path)
            
            # Prepare system prompt
            system_prompt = self._create_system_prompt()
            
            # Prepare user prompt
            user_prompt = self._create_user_prompt(ford_data, custom_prompt, focus_area)
            
            # Format messages for Bedrock
            messages = [
                {
                    'role': 'user',
                    'content': [{'text': user_prompt}]
                }
            ]
            
            print(f"🔍 Analyzing Ford Motor Company credit risk...")
            print(f"📊 Data package size: {len(str(ford_data)):,} characters")
            
            # Get analysis from Bedrock
            response = self.bedrock_client.converse(
                messages=messages,
                system_prompt=system_prompt,
                max_tokens=4000,
                temperature=0.1
            )
            
            # Extract and parse response
            analysis_text = self.bedrock_client.extract_text_response(response)
            usage_info = self.bedrock_client.get_usage_info(response)
            
            print(f"✅ Analysis complete!")
            print(f"📊 Token usage: {usage_info}")
            
            # Parse structured response
            structured_result = self._parse_analysis(analysis_text)
            structured_result['usage_info'] = usage_info
            structured_result['raw_response'] = analysis_text
            
            return structured_result
            
        except Exception as e:
            print(f"❌ Credit analysis failed: {e}")
            return {'error': str(e)}
    
    def _load_ford_data(self, file_path: str) -> Dict[str, Any]:
        """Load Ford LLM input data"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            raise Exception(f"Failed to load Ford data from {file_path}: {e}")
    
    def _create_system_prompt(self) -> str:
        """Create system prompt for credit analysis expertise"""
        return """You are a senior credit analyst specializing in corporate credit risk assessment. You have deep expertise in:

- Credit rating methodologies (Fitch, S&P, Moody's)
- Financial statement analysis and ratio interpretation
- Industry-specific risk factors (automotive sector)
- Economic and market trend analysis
- News sentiment impact on credit outlook

Your analysis should be:
- Professional and objective
- Based on quantitative data when available
- Consider both upside and downside risks
- Provide actionable insights for credit decision-making
- Use standard credit analysis frameworks

Always structure your response with clear sections and provide specific probability assessments when possible."""
    
    def _create_user_prompt(self, 
                          ford_data: Dict[str, Any], 
                          custom_prompt: str = None,
                          focus_area: str = None) -> str:
        """Create comprehensive user prompt with Ford data"""
        
        # Extract key data components
        company_info = ford_data.get('company', {})
        current_rating = ford_data.get('current_rating', {}).get('fitch', {})
        documents = ford_data.get('sec_documents', {}).get('documents', [])
        news = ford_data.get('recent_news', {})
        
        # Build prompt
        prompt_parts = []
        
        # Company overview
        prompt_parts.append(f"""
COMPANY OVERVIEW:
- Name: {company_info.get('name', 'Ford Motor Company')}
- Ticker: {company_info.get('ticker', 'F')}
- Current Fitch Rating: {current_rating.get('rating', 'N/A')} ({current_rating.get('outlook', 'N/A')})
- Last Rating Action: {current_rating.get('last_action', 'N/A')} on {current_rating.get('last_action_date', 'N/A')}
""")
        
        # SEC Documents (truncated for size)
        if documents:
            prompt_parts.append(f"\\nSEC FILINGS ANALYSIS:")
            for i, doc in enumerate(documents[:3]):  # Limit to 3 most recent
                doc_content = doc.get('content', '')[:10000]  # First 10k chars
                prompt_parts.append(f"\\n{doc.get('type', 'Unknown')} Filing ({doc.get('filing_date', 'Unknown Date')}):")
                prompt_parts.append(f"{doc_content}...")
        
        # News analysis
        if news.get('articles'):
            prompt_parts.append(f"\\nRECENT NEWS ANALYSIS:")
            prompt_parts.append(f"Total Articles: {news.get('total_articles', 0)}")
            prompt_parts.append(f"High Relevance Articles: {news.get('high_relevance_count', 0)}")
            
            # Include key headlines
            for i, article in enumerate(news.get('articles', [])[:5]):  # Top 5 articles
                prompt_parts.append(f"\\n{i+1}. {article.get('title', '')} ({article.get('source', '')}) - {article.get('relevance', '')} relevance")
                if article.get('summary'):
                    prompt_parts.append(f"   Summary: {article.get('summary', '')[:200]}...")
        
        # Analysis request
        analysis_request = ford_data.get('analysis_prompt', '')
        
        # Add focus area if specified
        focus_text = ""
        if focus_area:
            focus_text = f"\\nSPECIAL FOCUS: Please pay particular attention to {focus_area.replace('_', ' ')} factors in your analysis."
        
        # Add custom prompt if provided
        custom_text = ""
        if custom_prompt:
            custom_text = f"\\nADDITIONAL INSTRUCTIONS: {custom_prompt}"
        
        # Combine all parts
        full_prompt = "".join(prompt_parts) + f"""

{analysis_request}
{focus_text}
{custom_text}

Please provide a comprehensive credit risk analysis in the following structured format:

1. EXECUTIVE SUMMARY
2. DOWNGRADE PROBABILITY (provide specific percentage and confidence level)
3. KEY RISK FACTORS (top 5, prioritized)
4. POSITIVE FACTORS (supporting current rating)
5. FINANCIAL HEALTH ASSESSMENT
6. NEWS SENTIMENT IMPACT
7. INDUSTRY/PEER COMPARISON
8. RECOMMENDATION (Maintain Watch/Increase Monitoring/Stable Outlook)
9. KEY DATES TO MONITOR

Be specific and cite data points from the financial statements, risk factors, and news in your analysis.
"""
        
        return full_prompt
    
    def _parse_analysis(self, analysis_text: str) -> Dict[str, Any]:
        """Parse structured analysis from LLM response"""
        result = {
            'executive_summary': '',
            'downgrade_probability': '',
            'key_risks': [],
            'positive_factors': [],
            'financial_assessment': '',
            'news_impact': '',
            'peer_comparison': '',
            'recommendation': '',
            'key_dates': '',
            'structured_data': {}
        }
        
        try:
            # Extract sections using regex patterns
            sections = {
                'executive_summary': r'1\.\s*EXECUTIVE SUMMARY[:\n](.*?)(?=2\.|$)',
                'downgrade_probability': r'2\.\s*DOWNGRADE PROBABILITY[:\n](.*?)(?=3\.|$)',
                'key_risks': r'3\.\s*KEY RISK FACTORS[:\n](.*?)(?=4\.|$)',
                'positive_factors': r'4\.\s*POSITIVE FACTORS[:\n](.*?)(?=5\.|$)',
                'financial_assessment': r'5\.\s*FINANCIAL HEALTH ASSESSMENT[:\n](.*?)(?=6\.|$)',
                'news_impact': r'6\.\s*NEWS SENTIMENT IMPACT[:\n](.*?)(?=7\.|$)',
                'peer_comparison': r'7\.\s*INDUSTRY/PEER COMPARISON[:\n](.*?)(?=8\.|$)',
                'recommendation': r'8\.\s*RECOMMENDATION[:\n](.*?)(?=9\.|$)',
                'key_dates': r'9\.\s*KEY DATES TO MONITOR[:\n](.*?)$'
            }
            
            for key, pattern in sections.items():
                match = re.search(pattern, analysis_text, re.DOTALL | re.IGNORECASE)
                if match:
                    result[key] = match.group(1).strip()
            
            # Extract probability percentage if available
            prob_match = re.search(r'(\d+)%', result['downgrade_probability'])
            if prob_match:
                result['structured_data']['probability_percentage'] = int(prob_match.group(1))
            
            # Extract risk factors as list
            risks_text = result['key_risks']
            risk_items = re.findall(r'(?:1\.|2\.|3\.|4\.|5\.|\-|\*)\s*([^\\n]+)', risks_text)
            result['key_risks'] = [risk.strip() for risk in risk_items if risk.strip()]
            
        except Exception as e:
            print(f"⚠️ Warning: Could not fully parse structured response: {e}")
        
        return result


def main():
    """Test the credit analyst"""
    analyst = CreditAnalyst()
    
    # Test with Ford data
    llm_data_path = "/home/sagemaker-user/credit_rating_extractor/outputs/FORD_MOTOR_CO_F/llm_input.json"
    
    print("Testing Credit Analyst with Ford data...")
    result = analyst.analyze_ford_credit(llm_data_path)
    
    if 'error' not in result:
        print("\\n" + "="*60)
        print("CREDIT ANALYSIS RESULTS")
        print("="*60)
        print(f"Executive Summary:\\n{result['executive_summary']}")
        print(f"\\nDowngrade Probability: {result['downgrade_probability']}")
        print(f"\\nRecommendation: {result['recommendation']}")
    else:
        print(f"Analysis failed: {result['error']}")


if __name__ == "__main__":
    main()