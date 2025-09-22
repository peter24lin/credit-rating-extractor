"""
LLM Data Preparer
Combines all collected data into LLM-friendly format for Bedrock processing
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
import sys

# Add modules to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import OUTPUTS_DIR


class LLMDataPreparer:
    """Prepare comprehensive data package for LLM analysis"""
    
    def __init__(self, company_name: str = "FORD_MOTOR_CO_F"):
        self.company_name = company_name
        self.company_dir = OUTPUTS_DIR / company_name
        
    def prepare_credit_watch_data(self) -> Dict[str, Any]:
        """Combine all data sources for credit watch analysis"""
        
        print(f"Preparing LLM data for {self.company_name}...")
        
        # Load all available data
        current_ratings = self._load_current_ratings()
        processed_documents = self._load_processed_documents()
        news_data = self._load_news_data()
        financial_metrics = self._extract_financial_metrics(processed_documents)
        
        # Create comprehensive data package
        llm_input = {
            "company": {
                "name": "Ford Motor Company",
                "ticker": "F",
                "cik": "0000037996"
            },
            "analysis_request": {
                "date": datetime.now().isoformat(),
                "objective": "Assess credit downgrade risk over next 12 months",
                "scope": "Comprehensive credit watch analysis"
            },
            "current_rating": current_ratings,
            "financial_data": financial_metrics,
            "sec_documents": self._extract_document_insights(processed_documents),
            "recent_news": self._format_news_for_llm(news_data),
            "analysis_prompt": self._create_analysis_prompt()
        }
        
        # Save the prepared data
        output_file = self.company_dir / "llm_input.json"
        with open(output_file, 'w') as f:
            json.dump(llm_input, f, indent=2)
        
        print(f"✓ LLM data prepared and saved to: {output_file}")
        return llm_input
    
    def _load_current_ratings(self) -> Dict[str, Any]:
        """Load current credit ratings"""
        try:
            ratings_file = self.company_dir / "ratings" / "ratings_summary.json"
            if ratings_file.exists():
                with open(ratings_file) as f:
                    data = json.load(f)
                
                # Extract current rating info
                fitch_data = data.get('ratings', {}).get('fitch', {})
                
                return {
                    "fitch": {
                        "rating": fitch_data.get('rating', 'Not Available'),
                        "outlook": fitch_data.get('outlook', 'Not Available'),
                        "last_action": fitch_data.get('last_action', 'Not Available'),
                        "extraction_date": fitch_data.get('extraction_date', 'Unknown')
                    },
                    "sp": {"status": "Not extracted"},
                    "moodys": {"status": "Not extracted"},
                    "summary": data.get('summary', {})
                }
        except Exception as e:
            print(f"Warning: Could not load ratings data: {e}")
        
        return {"error": "No rating data available"}
    
    def _load_processed_documents(self) -> Dict[str, Any]:
        """Load processed SEC documents"""
        try:
            docs_file = self.company_dir / "processed_documents.json"
            if docs_file.exists():
                with open(docs_file) as f:
                    return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load processed documents: {e}")
        
        return {}
    
    def _load_news_data(self) -> Dict[str, Any]:
        """Load aggregated news data"""
        try:
            news_file = self.company_dir / "ford_news.json"
            if news_file.exists():
                with open(news_file) as f:
                    return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load news data: {e}")
        
        return {}
    
    def _extract_financial_metrics(self, processed_docs: Dict[str, Any]) -> Dict[str, Any]:
        """Extract key financial metrics from processed documents"""
        metrics = {
            "most_recent_period": None,
            "key_metrics": {},
            "trends": {},
            "data_sources": []
        }
        
        if not processed_docs.get('documents'):
            return metrics
        
        # Look for 10-K and 10-Q documents
        for doc_name, doc_data in processed_docs['documents'].items():
            if 'error' in doc_data:
                continue
                
            doc_type = doc_data.get('document_type', '')
            financial_data = doc_data.get('financial_metrics', {})
            
            if financial_data and doc_type in ['10-K', '10-Q']:
                # Use most recent comprehensive data
                if doc_type == '10-K' or not metrics['key_metrics']:
                    metrics['key_metrics'] = financial_data
                    metrics['most_recent_period'] = doc_data.get('filing_date', 'Unknown')
                    metrics['data_sources'].append(f"{doc_type} - {doc_name}")
        
        # Calculate additional derived metrics
        if metrics['key_metrics']:
            self._calculate_derived_metrics(metrics['key_metrics'])
        
        return metrics
    
    def _calculate_derived_metrics(self, metrics: Dict[str, Any]) -> None:
        """Calculate additional financial ratios"""
        try:
            # Interest coverage ratio
            if 'net_income' in metrics and 'revenue' in metrics:
                if metrics['revenue'] > 0:
                    metrics['profit_margin'] = round(metrics['net_income'] / metrics['revenue'] * 100, 2)
            
            # Asset turnover
            if 'revenue' in metrics and 'total_assets' in metrics:
                if metrics['total_assets'] > 0:
                    metrics['asset_turnover'] = round(metrics['revenue'] / metrics['total_assets'], 2)
            
            # Current ratio (if we had current assets/liabilities)
            # Return on equity
            if 'net_income' in metrics and 'stockholder_equity' in metrics:
                if metrics['stockholder_equity'] > 0:
                    metrics['return_on_equity'] = round(metrics['net_income'] / metrics['stockholder_equity'] * 100, 2)
                    
        except (TypeError, ZeroDivisionError, KeyError):
            pass  # Skip calculations if data is incomplete
    
    def _extract_document_insights(self, processed_docs: Dict[str, Any]) -> Dict[str, Any]:
        """Extract document content for LLM analysis"""
        insights = {
            "documents": [],
            "document_summary": {}
        }
        
        if not processed_docs.get('documents'):
            return insights
        
        # Include full text from each document
        for doc_name, doc_data in processed_docs['documents'].items():
            if 'error' in doc_data:
                continue
            
            # Include the full cleaned text for LLM processing
            full_text = doc_data.get('full_text', '')
            if full_text:
                insights['documents'].append({
                    'name': doc_name,
                    'type': doc_data.get('document_type', 'unknown'),
                    'filing_date': doc_data.get('filing_date', 'unknown'),
                    'content': full_text,  # Full document text
                    'length': len(full_text)
                })
        
        # Document summary
        insights['document_summary'] = processed_docs.get('summary', {})
        
        return insights
    
    def _extract_risk_summary(self, risk_text: str) -> List[str]:
        """Extract key risk factors from risk section"""
        if not risk_text:
            return []
        
        # Look for bullet points or numbered items
        import re
        
        # Try to find individual risk factors
        risk_patterns = [
            r'•\s*([^•\n]+)',  # Bullet points
            r'\d+\.\s*([^\d\n]+)',  # Numbered items
            r'\n\s*([A-Z][^.]+\.)',  # Sentences starting with capital
        ]
        
        risks = []
        for pattern in risk_patterns:
            matches = re.findall(pattern, risk_text[:2000])  # First 2000 chars
            if matches:
                risks.extend([match.strip()[:200] for match in matches[:5]])  # Top 5, 200 chars each
                break  # Use first successful pattern
        
        return risks if risks else [risk_text[:500]]  # Fallback to first 500 chars
    
    def _format_news_for_llm(self, news_data: Dict[str, Any]) -> Dict[str, Any]:
        """Format news data for LLM consumption"""
        if not news_data.get('articles'):
            return {"status": "No news data available"}
        
        # Sort articles by relevance and date
        articles = news_data['articles']
        
        # Categorize news
        high_relevance = [a for a in articles if a.get('relevance') == 'high']
        medium_relevance = [a for a in articles if a.get('relevance') == 'medium']
        
        # Create summary
        news_summary = {
            "collection_date": news_data.get('collection_date', 'Unknown'),
            "total_articles": len(articles),
            "high_relevance_count": len(high_relevance),
            "sources": list(set([a.get('source', 'Unknown') for a in articles])),
            "key_headlines": [
                {
                    "date": a.get('date', 'Unknown'),
                    "source": a.get('source', 'Unknown'),
                    "title": a.get('title', '')[:150],  # Limit length
                    "summary": a.get('summary', '')[:300]
                }
                for a in (high_relevance + medium_relevance)[:15]  # Top 15 most relevant
            ]
        }
        
        return news_summary
    
    def _create_analysis_prompt(self) -> str:
        """Create comprehensive analysis prompt for LLM"""
        return """
Based on the provided data for Ford Motor Company, please conduct a comprehensive credit risk analysis and provide:

1. DOWNGRADE PROBABILITY: Assess the likelihood of a credit rating downgrade in the next 12 months (provide percentage and confidence level)

2. KEY RISK FACTORS: Identify the top 5 factors that could lead to a downgrade, prioritized by impact and likelihood

3. POSITIVE FACTORS: Identify factors that support current rating stability or potential upgrade

4. FINANCIAL HEALTH ASSESSMENT: Analyze the financial metrics and trends

5. NEWS SENTIMENT IMPACT: Assess how recent news and developments affect credit outlook

6. PEER COMPARISON: If relevant, compare Ford's position to auto industry peers

7. RECOMMENDATION: Provide a clear credit watch recommendation (e.g., "Maintain Watch", "Increase Monitoring", "Stable Outlook")

8. TIMELINE: Specify key dates/events to monitor for potential rating actions

Please be specific and cite relevant data points from the financial statements, risk factors, and recent news in your analysis.
        """.strip()
    
    def create_executive_summary(self, llm_analysis: Optional[str] = None) -> Dict[str, Any]:
        """Create executive summary for credit watch report"""
        
        # Load the prepared data
        llm_data = self.prepare_credit_watch_data()
        
        summary = {
            "company": "Ford Motor Company (F)",
            "analysis_date": datetime.now().strftime("%Y-%m-%d"),
            "current_rating": llm_data['current_rating'].get('fitch', {}),
            "data_sources": {
                "ratings": "Fitch Ratings",
                "financials": f"SEC filings ({llm_data['financial_data'].get('data_sources', [])})",
                "news": f"{llm_data['recent_news'].get('total_articles', 0)} articles from multiple sources"
            },
            "key_metrics": llm_data['financial_data'].get('key_metrics', {}),
            "risk_indicators": len(llm_data['sec_documents'].get('documents', [])),
            "news_sentiment": {
                "total_articles": llm_data['recent_news'].get('total_articles', 0),
                "high_relevance": llm_data['recent_news'].get('high_relevance_count', 0)
            }
        }
        
        # If LLM analysis is provided, include it
        if llm_analysis:
            summary['llm_analysis'] = llm_analysis
        
        # Save executive summary
        output_file = self.company_dir / "credit_watch_executive_summary.json"
        with open(output_file, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"✓ Executive summary saved to: {output_file}")
        return summary


def main():
    """Test the LLM data preparer"""
    preparer = LLMDataPreparer("FORD_MOTOR_CO_F")
    
    print("Preparing Ford data for LLM analysis...")
    llm_data = preparer.prepare_credit_watch_data()
    
    print("\nCreating executive summary...")
    summary = preparer.create_executive_summary()
    
    print(f"\n=== FORD CREDIT WATCH DATA SUMMARY ===")
    print(f"Company: {llm_data['company']['name']}")
    print(f"Current Rating: {llm_data['current_rating']['fitch']['rating']}")
    print(f"Financial Data Sources: {len(llm_data['financial_data']['data_sources'])}")
    print(f"News Articles: {llm_data['recent_news']['total_articles']}")
    print(f"Documents Processed: {len(llm_data['sec_documents']['documents'])}")
    
    print(f"\nData package ready for Bedrock LLM analysis!")


if __name__ == "__main__":
    main()