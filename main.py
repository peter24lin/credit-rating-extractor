#!/usr/bin/env python3
"""
Financial Intelligence System - Main Orchestrator
Unified system for collecting credit ratings and financial documents.
"""

import sys
import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add modules to path
sys.path.append(str(Path(__file__).parent))

from modules.common.company_resolver import CompanyResolver
from modules.common.utils import (
    setup_logging, create_company_directory, save_json_data, 
    merge_company_data, DataProcessor
)
from modules.ratings.fitch_extractor import FitchRatingExtractor
from modules.documents.sec_edgar import SECEdgarClient
from modules.documents.ir_scraper import InvestorRelationsScraper
from modules.documents.document_manager import DocumentManager
from modules.processors.sec_document_processor import SECDocumentProcessor
from modules.news.news_aggregator import NewsAggregator
from modules.analysis.llm_data_preparer import LLMDataPreparer
from config.settings import OUTPUTS_DIR, OUTPUT_FORMATS, DEFAULT_OUTPUT_FORMAT


class FinancialIntelligenceSystem:
    """Main orchestrator for financial intelligence gathering."""
    
    def __init__(self, output_dir: str = None, use_selenium: bool = False):
        self.logger = setup_logging("financial_intelligence_system")
        self.output_dir = Path(output_dir) if output_dir else OUTPUTS_DIR
        self.use_selenium = use_selenium
        
        # Initialize components
        self.logger.info("Initializing Financial Intelligence System...")
        self._init_components()
        self.logger.info("✓ Initialization complete")
    
    def _init_components(self):
        """Initialize all system components."""
        try:
            self.company_resolver = CompanyResolver()
            self.fitch_extractor = FitchRatingExtractor(use_selenium=self.use_selenium)
            self.sec_client = SECEdgarClient()
            self.ir_scraper = InvestorRelationsScraper(use_selenium=self.use_selenium)
            self.document_manager = DocumentManager(str(self.output_dir / "documents"))
            
            # New components for credit watch
            self.doc_processor = SECDocumentProcessor()
            self.news_aggregator = NewsAggregator()
            self.llm_preparer = LLMDataPreparer()
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize components: {e}")
            raise
    
    def resolve_company(self, identifier: str) -> Dict[str, Any]:
        """Resolve company identifier to complete information."""
        self.logger.info(f"Resolving company: {identifier}")
        
        company_info = self.company_resolver.resolve_company(identifier)
        if not company_info:
            # Try search for similar companies
            search_results = self.company_resolver.search_companies(identifier, limit=5)
            if search_results:
                self.logger.info(f"Similar companies found:")
                for i, result in enumerate(search_results[:3]):
                    self.logger.info(f"  {i+1}. {result['title']} ({result['ticker']}) - CIK: {result['cik']}")
                
                # Auto-select first result if exact ticker match
                if search_results[0].get('match_type') == 'ticker':
                    self.logger.info(f"Auto-selecting exact ticker match")
                    company_info = search_results[0]
            
            if not company_info:
                raise ValueError(f"Could not resolve company: {identifier}")
        
        self.logger.info(f"✓ Resolved: {company_info['title']} ({company_info['ticker']}) - CIK: {company_info['cik']}")
        return company_info
    
    def gather_credit_ratings(self, company_info: Dict[str, Any]) -> Dict[str, Any]:
        """Gather credit ratings from all enabled agencies."""
        self.logger.info("--- GATHERING CREDIT RATINGS ---")
        
        ratings_data = {
            'company_info': company_info,
            'ratings': {},
            'summary': {},
            'timestamp': datetime.now().isoformat()
        }
        
        # Get Fitch rating
        try:
            self.logger.info("Fetching Fitch rating...")
            fitch_rating = self.fitch_extractor.extract_company_rating(
                company_info['title'], 
                company_info['ticker']
            )
            
            if fitch_rating.get('rating'):
                ratings_data['ratings']['fitch'] = fitch_rating
                self.logger.info(f"✓ Fitch: {fitch_rating['rating']} - {fitch_rating.get('outlook', 'N/A')}")
            else:
                ratings_data['ratings']['fitch'] = {'status': 'not_found'}
                self.logger.warning("⚠ Fitch rating not found")
                
        except Exception as e:
            self.logger.error(f"Error fetching Fitch rating: {e}")
            ratings_data['ratings']['fitch'] = {'status': 'error', 'error': str(e)}
        
        # Future: Add S&P and Moody's ratings here
        
        # Generate ratings summary
        active_ratings = [r for r in ratings_data['ratings'].values() if r.get('rating')]
        ratings_data['summary'] = {
            'total_agencies': len(ratings_data['ratings']),
            'successful_extractions': len(active_ratings),
            'primary_rating': active_ratings[0].get('rating') if active_ratings else None,
            'consensus_outlook': self._get_consensus_outlook(active_ratings)
        }
        
        self.logger.info(f"✓ Ratings summary: {ratings_data['summary']['successful_extractions']}/{ratings_data['summary']['total_agencies']} agencies")
        
        return ratings_data
    
    def gather_financial_documents(self, company_info: Dict[str, Any], 
                                 include_sec: bool = True, include_earnings: bool = True, 
                                 include_fi: bool = True) -> Dict[str, Any]:
        """Gather financial documents from various sources."""
        self.logger.info("--- GATHERING FINANCIAL DOCUMENTS ---")
        
        documents_data = {
            'company_info': company_info,
            'sec_filings': {},
            'ir_documents': {},
            'all_documents': [],
            'summary': {},
            'timestamp': datetime.now().isoformat()
        }
        
        cik = company_info['cik']
        ticker = company_info['ticker']
        company_name = company_info['title']
        
        # Get SEC filings
        if include_sec:
            try:
                self.logger.info("Fetching SEC filings...")
                
                # Get latest 10-K
                latest_10k = self.sec_client.get_latest_10k(cik)
                if latest_10k:
                    documents_data['sec_filings']['10K'] = [latest_10k]
                    documents_data['all_documents'].append({
                        'title': f"{latest_10k['form']} - {latest_10k['filingDate']}",
                        'url': latest_10k['documentUrl'],
                        'date': latest_10k.get('filingDateParsed'),
                        'type': '10K',
                        'source': 'SEC EDGAR'
                    })
                    self.logger.info(f"✓ Found 10-K: {latest_10k['filingDate']}")
                
                # Get latest 10-Q filings
                latest_10q = self.sec_client.get_latest_10q(cik, count=2)
                if latest_10q:
                    documents_data['sec_filings']['10Q'] = latest_10q
                    for filing in latest_10q:
                        documents_data['all_documents'].append({
                            'title': f"{filing['form']} - {filing['filingDate']}",
                            'url': filing['documentUrl'],
                            'date': filing.get('filingDateParsed'),
                            'type': '10Q',
                            'source': 'SEC EDGAR'
                        })
                    self.logger.info(f"✓ Found {len(latest_10q)} 10-Q filings")
                
                # Get recent 8-K filings
                recent_8k = self.sec_client.get_recent_8k(cik, count=3)
                if recent_8k:
                    documents_data['sec_filings']['8K'] = recent_8k
                    for filing in recent_8k:
                        documents_data['all_documents'].append({
                            'title': f"{filing['form']} - {filing['filingDate']}",
                            'url': filing['documentUrl'],
                            'date': filing.get('filingDateParsed'),
                            'type': '8K',
                            'source': 'SEC EDGAR'
                        })
                    self.logger.info(f"✓ Found {len(recent_8k)} 8-K filings")
                    
            except Exception as e:
                self.logger.error(f"Error fetching SEC filings: {e}")
        
        # Get investor relations documents
        if include_earnings or include_fi:
            try:
                self.logger.info("Fetching investor relations documents...")
                
                # Try to find company website
                website = self.ir_scraper.get_company_website(company_name, ticker)
                if website:
                    self.logger.info(f"Using website: {website}")
                    
                    if include_earnings:
                        earnings_docs = self.ir_scraper.find_earnings_releases(website)
                        documents_data['ir_documents']['earnings'] = earnings_docs
                        for doc in earnings_docs:
                            documents_data['all_documents'].append({
                                'title': doc['title'],
                                'url': doc['url'],
                                'date': doc.get('date'),
                                'type': 'earnings',
                                'source': 'Investor Relations'
                            })
                        self.logger.info(f"✓ Found {len(earnings_docs)} earnings documents")
                    
                    if include_fi:
                        fi_docs = self.ir_scraper.find_fixed_income_presentations(website)
                        documents_data['ir_documents']['fixed_income'] = fi_docs
                        for doc in fi_docs:
                            documents_data['all_documents'].append({
                                'title': doc['title'],
                                'url': doc['url'],
                                'date': doc.get('date'),
                                'type': 'fixed_income',
                                'source': 'Investor Relations'
                            })
                        self.logger.info(f"✓ Found {len(fi_docs)} fixed income documents")
                else:
                    self.logger.warning("⚠ Could not determine company website")
                    
            except Exception as e:
                self.logger.error(f"Error fetching investor relations documents: {e}")
        
        # Generate documents summary
        documents_data['summary'] = {
            'total_documents': len(documents_data['all_documents']),
            'sec_filings': len([d for d in documents_data['all_documents'] if d['source'] == 'SEC EDGAR']),
            'ir_documents': len([d for d in documents_data['all_documents'] if d['source'] == 'Investor Relations']),
            'document_types': list(set(d['type'] for d in documents_data['all_documents']))
        }
        
        self.logger.info(f"✓ Documents summary: {documents_data['summary']['total_documents']} total documents")
        
        return documents_data
    
    def download_documents(self, documents_data: Dict[str, Any], company_info: Dict[str, Any]) -> Dict[str, Any]:
        """Download all gathered documents."""
        if not documents_data['all_documents']:
            self.logger.info("No documents to download")
            return {'status': 'no_documents'}
        
        self.logger.info("--- DOWNLOADING DOCUMENTS ---")
        self.logger.info(f"Downloading {len(documents_data['all_documents'])} documents...")
        
        try:
            download_summary = self.document_manager.download_documents(
                documents_data['all_documents'],
                company_info['title'],
                company_info['ticker'],
                company_info['cik']
            )
            
            stats = download_summary['stats']
            self.logger.info(f"✓ Download complete: {stats['downloaded']} downloaded, {stats['skipped']} skipped, {stats['failed']} failed")
            
            return download_summary
            
        except Exception as e:
            self.logger.error(f"Error downloading documents: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def generate_comprehensive_report(self, company_info: Dict[str, Any], 
                                    ratings_data: Dict[str, Any], 
                                    documents_data: Dict[str, Any],
                                    download_summary: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive intelligence report."""
        self.logger.info("--- GENERATING COMPREHENSIVE REPORT ---")
        
        report = {
            'company_info': company_info,
            'executive_summary': self._generate_executive_summary(company_info, ratings_data, documents_data),
            'ratings_analysis': ratings_data,
            'documents_analysis': documents_data,
            'download_summary': download_summary,
            'report_metadata': {
                'generated_at': datetime.now().isoformat(),
                'system_version': '1.0.0',
                'data_sources': ['Fitch Ratings', 'SEC EDGAR', 'Investor Relations']
            }
        }
        
        return report
    
    def save_results(self, company_info: Dict[str, Any], comprehensive_report: Dict[str, Any], 
                    output_format: str = None) -> Dict[str, str]:
        """Save all results to organized output structure."""
        if not output_format:
            output_format = DEFAULT_OUTPUT_FORMAT
        
        # Create company directory
        company_dir = create_company_directory(
            company_info['title'], 
            company_info['ticker'], 
            self.output_dir
        )
        
        saved_files = {}
        
        try:
            # Save ratings data
            ratings_file = company_dir / "ratings" / f"ratings_summary.{output_format}"
            if output_format == 'json':
                save_json_data(comprehensive_report['ratings_analysis'], ratings_file)
            saved_files['ratings'] = str(ratings_file)
            
            # Save documents metadata
            docs_file = company_dir / "documents" / f"documents_metadata.{output_format}"
            if output_format == 'json':
                save_json_data(comprehensive_report['documents_analysis'], docs_file)
            saved_files['documents_metadata'] = str(docs_file)
            
            # Save comprehensive report
            report_file = company_dir / "reports" / f"comprehensive_report.{output_format}"
            if output_format == 'json':
                save_json_data(comprehensive_report, report_file)
            saved_files['comprehensive_report'] = str(report_file)
            
            # Save executive summary
            summary_file = company_dir / "reports" / "executive_summary.md"
            with open(summary_file, 'w') as f:
                f.write(self._format_executive_summary_md(comprehensive_report['executive_summary']))
            saved_files['executive_summary'] = str(summary_file)
            
            self.logger.info(f"✓ Results saved to: {company_dir}")
            
        except Exception as e:
            self.logger.error(f"Error saving results: {e}")
        
        return saved_files
    
    def process_company(self, identifier: str, include_ratings: bool = True, 
                       include_sec: bool = True, include_earnings: bool = True, 
                       include_fi: bool = True, download_docs: bool = True,
                       output_format: str = None) -> Dict[str, Any]:
        """Process complete financial intelligence for a company."""
        self.logger.info(f"{'='*60}")
        self.logger.info(f"PROCESSING COMPANY: {identifier}")
        self.logger.info(f"{'='*60}")
        
        try:
            # Resolve company
            company_info = self.resolve_company(identifier)
            
            # Initialize results
            results = {
                'company_info': company_info,
                'ratings_data': {},
                'documents_data': {},
                'download_summary': {},
                'saved_files': {},
                'processing_summary': {
                    'start_time': datetime.now().isoformat(),
                    'status': 'in_progress'
                }
            }
            
            # Gather credit ratings
            if include_ratings:
                results['ratings_data'] = self.gather_credit_ratings(company_info)
            
            # Gather financial documents
            if any([include_sec, include_earnings, include_fi]):
                results['documents_data'] = self.gather_financial_documents(
                    company_info, include_sec, include_earnings, include_fi
                )
                
                # Download documents
                if download_docs and results['documents_data'].get('all_documents'):
                    results['download_summary'] = self.download_documents(
                        results['documents_data'], company_info
                    )
            
            # Generate comprehensive report
            comprehensive_report = self.generate_comprehensive_report(
                company_info, 
                results.get('ratings_data', {}),
                results.get('documents_data', {}),
                results.get('download_summary', {})
            )
            
            # Save results
            results['saved_files'] = self.save_results(
                company_info, comprehensive_report, output_format
            )
            
            # Update processing summary
            results['processing_summary'].update({
                'end_time': datetime.now().isoformat(),
                'status': 'completed',
                'ratings_found': bool(results.get('ratings_data', {}).get('summary', {}).get('successful_extractions')),
                'documents_found': results.get('documents_data', {}).get('summary', {}).get('total_documents', 0),
                'documents_downloaded': results.get('download_summary', {}).get('stats', {}).get('downloaded', 0)
            })
            
            self.logger.info(f"{'='*60}")
            self.logger.info(f"COMPLETED: {identifier}")
            self.logger.info(f"Ratings: {'✓' if results['processing_summary']['ratings_found'] else '✗'}")
            self.logger.info(f"Documents: {results['processing_summary']['documents_found']} found, {results['processing_summary']['documents_downloaded']} downloaded")
            self.logger.info(f"{'='*60}")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Error processing {identifier}: {e}")
            return {
                'company_info': {'identifier': identifier},
                'processing_summary': {
                    'status': 'error',
                    'error': str(e),
                    'end_time': datetime.now().isoformat()
                }
            }
    
    def _get_consensus_outlook(self, ratings: List[Dict[str, Any]]) -> Optional[str]:
        """Get consensus outlook from multiple ratings."""
        outlooks = [r.get('outlook') for r in ratings if r.get('outlook')]
        if not outlooks:
            return None
        
        # Simple majority vote
        from collections import Counter
        outlook_counts = Counter(outlooks)
        return outlook_counts.most_common(1)[0][0] if outlook_counts else None
    
    def _generate_executive_summary(self, company_info: Dict[str, Any], 
                                  ratings_data: Dict[str, Any], 
                                  documents_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate executive summary."""
        summary = {
            'company_name': company_info['title'],
            'ticker': company_info['ticker'],
            'cik': company_info['cik'],
            'analysis_date': datetime.now().strftime('%B %d, %Y'),
            'credit_profile': {},
            'document_availability': {},
            'key_highlights': []
        }
        
        # Credit profile
        if ratings_data.get('ratings'):
            active_ratings = [r for r in ratings_data['ratings'].values() if r.get('rating')]
            if active_ratings:
                primary_rating = active_ratings[0]
                summary['credit_profile'] = {
                    'primary_rating': primary_rating.get('rating'),
                    'outlook': primary_rating.get('outlook'),
                    'rating_agency': 'Fitch',  # Will be dynamic when more agencies added
                    'last_action': primary_rating.get('last_action')
                }
                summary['key_highlights'].append(f"Credit Rating: {primary_rating.get('rating')} ({primary_rating.get('outlook')})")
        
        # Document availability
        if documents_data.get('summary'):
            doc_summary = documents_data['summary']
            summary['document_availability'] = {
                'total_documents': doc_summary.get('total_documents', 0),
                'sec_filings': doc_summary.get('sec_filings', 0),
                'investor_materials': doc_summary.get('ir_documents', 0),
                'document_types': doc_summary.get('document_types', [])
            }
            summary['key_highlights'].append(f"Documents Available: {doc_summary.get('total_documents', 0)} total")
        
        return summary
    
    def _format_executive_summary_md(self, summary: Dict[str, Any]) -> str:
        """Format executive summary as Markdown."""
        md = f"""# Financial Intelligence Report
## {summary['company_name']} ({summary['ticker']})

**Analysis Date:** {summary['analysis_date']}  
**CIK:** {summary['cik']}

### Credit Profile
"""
        
        if summary.get('credit_profile'):
            cp = summary['credit_profile']
            md += f"""
- **Rating:** {cp.get('primary_rating', 'N/A')}
- **Outlook:** {cp.get('outlook', 'N/A')}
- **Agency:** {cp.get('rating_agency', 'N/A')}
- **Last Action:** {cp.get('last_action', 'N/A')}
"""
        else:
            md += "\nNo credit rating information available.\n"
        
        md += "\n### Document Availability\n"
        
        if summary.get('document_availability'):
            da = summary['document_availability']
            md += f"""
- **Total Documents:** {da.get('total_documents', 0)}
- **SEC Filings:** {da.get('sec_filings', 0)}
- **Investor Materials:** {da.get('investor_materials', 0)}
- **Document Types:** {', '.join(da.get('document_types', []))}
"""
        else:
            md += "\nNo documents available.\n"
        
        md += "\n### Key Highlights\n"
        for highlight in summary.get('key_highlights', []):
            md += f"- {highlight}\n"
        
        md += f"\n---\n*Report generated by Financial Intelligence System*\n"
        
        return md
    
    def process_credit_watch(self, identifier: str, process_documents: bool = True, 
                           collect_news: bool = True, prepare_llm_data: bool = True) -> Dict[str, Any]:
        """Process comprehensive credit watch analysis for a company."""
        self.logger.info(f"{'='*60}")
        self.logger.info(f"CREDIT WATCH ANALYSIS: {identifier}")
        self.logger.info(f"{'='*60}")
        
        try:
            # First run standard data collection
            standard_results = self.process_company(
                identifier,
                include_ratings=True,
                include_sec=True,
                include_earnings=True,
                include_fi=True,
                download_docs=True,
                output_format='json'
            )
            
            if standard_results['processing_summary']['status'] != 'completed':
                raise Exception("Standard data collection failed")
            
            company_info = standard_results['company_info']
            company_name = f"{company_info['title'].replace(' ', '_').replace('.', '')}_F"
            
            # Update LLM preparer with correct company name
            self.llm_preparer = LLMDataPreparer(company_name)
            
            credit_watch_results = {
                'company_info': company_info,
                'standard_collection': 'completed',
                'processing_steps': [],
                'credit_watch_summary': {},
                'llm_input_file': None,
                'processing_summary': {
                    'start_time': datetime.now().isoformat(),
                    'status': 'in_progress'
                }
            }
            
            # Step 1: Process SEC documents into LLM-friendly format
            if process_documents:
                self.logger.info("--- PROCESSING SEC DOCUMENTS ---")
                try:
                    processed_docs = self.doc_processor.process_company_documents(company_name)
                    
                    if processed_docs.get('total_documents', 0) > 0:
                        self.logger.info(f"✓ Processed {processed_docs['total_documents']} SEC documents")
                        credit_watch_results['processing_steps'].append("SEC document processing: SUCCESS")
                    else:
                        self.logger.warning("⚠ No SEC documents found to process")
                        credit_watch_results['processing_steps'].append("SEC document processing: NO DOCUMENTS")
                        
                except Exception as e:
                    self.logger.error(f"Document processing failed: {e}")
                    credit_watch_results['processing_steps'].append(f"SEC document processing: FAILED - {e}")
            
            # Step 2: Collect news from financial outlets
            if collect_news:
                self.logger.info("--- COLLECTING FINANCIAL NEWS ---")
                try:
                    news_data = self.news_aggregator.get_all_news(days_back=30)
                    
                    if news_data.get('total_articles', 0) > 0:
                        self.logger.info(f"✓ Collected {news_data['total_articles']} news articles")
                        credit_watch_results['processing_steps'].append(f"News collection: SUCCESS ({news_data['total_articles']} articles)")
                        
                        # Save news data
                        news_file = self.output_dir / company_name / "ford_news.json"
                        news_file.parent.mkdir(parents=True, exist_ok=True)
                        with open(news_file, 'w') as f:
                            json.dump(news_data, f, indent=2)
                            
                    else:
                        self.logger.warning("⚠ No news articles collected")
                        credit_watch_results['processing_steps'].append("News collection: NO ARTICLES")
                        
                except Exception as e:
                    self.logger.error(f"News collection failed: {e}")
                    credit_watch_results['processing_steps'].append(f"News collection: FAILED - {e}")
            
            # Step 3: Prepare comprehensive LLM input
            if prepare_llm_data:
                self.logger.info("--- PREPARING LLM DATA PACKAGE ---")
                try:
                    llm_data = self.llm_preparer.prepare_credit_watch_data()
                    
                    # Create executive summary
                    executive_summary = self.llm_preparer.create_executive_summary()
                    
                    credit_watch_results['llm_input_file'] = str(self.output_dir / company_name / "llm_input.json")
                    credit_watch_results['credit_watch_summary'] = executive_summary
                    credit_watch_results['processing_steps'].append("LLM data preparation: SUCCESS")
                    
                    self.logger.info("✓ LLM data package prepared")
                    
                except Exception as e:
                    self.logger.error(f"LLM data preparation failed: {e}")
                    credit_watch_results['processing_steps'].append(f"LLM data preparation: FAILED - {e}")
            
            # Update processing summary
            credit_watch_results['processing_summary'].update({
                'end_time': datetime.now().isoformat(),
                'status': 'completed',
                'total_steps': len(credit_watch_results['processing_steps']),
                'successful_steps': len([s for s in credit_watch_results['processing_steps'] if 'SUCCESS' in s])
            })
            
            self.logger.info(f"{'='*60}")
            self.logger.info(f"CREDIT WATCH COMPLETED: {identifier}")
            self.logger.info(f"Steps completed: {credit_watch_results['processing_summary']['successful_steps']}/{credit_watch_results['processing_summary']['total_steps']}")
            self.logger.info(f"LLM data ready: {'✓' if credit_watch_results['llm_input_file'] else '✗'}")
            self.logger.info(f"{'='*60}")
            
            return credit_watch_results
            
        except Exception as e:
            self.logger.error(f"Credit watch analysis failed for {identifier}: {e}")
            return {
                'company_info': {'identifier': identifier},
                'processing_summary': {
                    'status': 'error',
                    'error': str(e),
                    'end_time': datetime.now().isoformat()
                }
            }


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(
        description='Financial Intelligence System - Unified credit ratings and documents',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python main.py --company "Ford Motor Company" --all
  python main.py --ticker F --ratings-only
  python main.py --cik 37996 --no-download --output-format json
  python main.py --company "Apple Inc" --use-selenium --with-report
        '''
    )
    
    # Input options
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--company', help='Company name')
    input_group.add_argument('--ticker', help='Stock ticker symbol')
    input_group.add_argument('--cik', help='SEC CIK number')
    
    # Data type options
    parser.add_argument('--all', action='store_true', help='Gather all data types (default)')
    parser.add_argument('--ratings-only', action='store_true', help='Only gather credit ratings')
    parser.add_argument('--documents-only', action='store_true', help='Only gather financial documents')
    
    # Document filters
    parser.add_argument('--no-sec', action='store_true', help='Skip SEC filings')
    parser.add_argument('--no-earnings', action='store_true', help='Skip earnings releases')
    parser.add_argument('--no-fi', action='store_true', help='Skip fixed income presentations')
    
    # Processing options
    parser.add_argument('--no-download', action='store_true', help='Skip document downloads')
    parser.add_argument('--use-selenium', action='store_true', help='Use Selenium for enhanced scraping')
    
    # Output options
    parser.add_argument('--output-dir', help='Custom output directory')
    parser.add_argument('--output-format', choices=OUTPUT_FORMATS, 
                       default=DEFAULT_OUTPUT_FORMAT, help='Output format')
    parser.add_argument('--save-report', help='Save detailed report to specified file')
    
    args = parser.parse_args()
    
    # Determine identifier
    identifier = args.company or args.ticker or args.cik
    
    # Determine what to include
    if args.ratings_only:
        include_ratings, include_sec, include_earnings, include_fi = True, False, False, False
    elif args.documents_only:
        include_ratings, include_sec, include_earnings, include_fi = False, True, True, True
    else:  # --all or default
        include_ratings, include_sec, include_earnings, include_fi = True, True, True, True
    
    # Apply filters
    if args.no_sec:
        include_sec = False
    if args.no_earnings:
        include_earnings = False
    if args.no_fi:
        include_fi = False
    
    try:
        # Initialize system
        system = FinancialIntelligenceSystem(
            output_dir=args.output_dir,
            use_selenium=args.use_selenium
        )
        
        # Process company
        results = system.process_company(
            identifier,
            include_ratings=include_ratings,
            include_sec=include_sec,
            include_earnings=include_earnings,
            include_fi=include_fi,
            download_docs=not args.no_download,
            output_format=args.output_format
        )
        
        # Save detailed report if requested
        if args.save_report:
            save_json_data(results, args.save_report)
            print(f"Detailed report saved to: {args.save_report}")
        
        # Print summary
        summary = results.get('processing_summary', {})
        print(f"\n🎉 Processing completed!")
        print(f"   Status: {summary.get('status', 'unknown')}")
        if summary.get('ratings_found'):
            print(f"   ✓ Credit ratings found")
        if summary.get('documents_found'):
            print(f"   ✓ {summary.get('documents_found')} documents found")
        if summary.get('documents_downloaded'):
            print(f"   ✓ {summary.get('documents_downloaded')} documents downloaded")
        
        saved_files = results.get('saved_files', {})
        if saved_files:
            print(f"   📁 Results saved:")
            for file_type, filepath in saved_files.items():
                print(f"      {file_type}: {filepath}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()