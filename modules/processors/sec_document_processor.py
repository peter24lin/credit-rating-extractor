"""
SEC Document Processor
Converts SEC HTML documents to clean, structured text for LLM processing
"""

import re
import json
from pathlib import Path
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup
import sys

# Add modules to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import OUTPUTS_DIR


class SECDocumentProcessor:
    """Process SEC HTML documents into LLM-friendly structured text"""
    
    def __init__(self):
        self.section_patterns = {
            'business': [
                r'Item\s+1\.\s*Business',
                r'ITEM\s+1\.\s*BUSINESS',
                r'Part\s+I.*Item\s+1'
            ],
            'risk_factors': [
                r'Item\s+1A\.\s*Risk\s+Factors',
                r'ITEM\s+1A\.\s*RISK\s+FACTORS',
                r'Risk\s+Factors'
            ],
            'mda': [
                r'Item\s+7\.\s*Management.*Discussion',
                r'ITEM\s+7\.\s*MANAGEMENT.*DISCUSSION',
                r'Management.*Discussion.*Analysis'
            ],
            'financials': [
                r'Item\s+8\.\s*Financial\s+Statements',
                r'ITEM\s+8\.\s*FINANCIAL\s+STATEMENTS',
                r'Consolidated\s+Statements'
            ]
        }
    
    def process_document(self, html_path: str) -> Dict[str, Any]:
        """Process a single SEC document"""
        try:
            with open(html_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Parse HTML and clean
            soup = BeautifulSoup(content, 'html.parser')
            cleaned_text = self._clean_html(soup)
            
            return {
                'document_type': self._get_document_type(html_path),
                'filing_date': self._extract_filing_date(soup),
                'full_text': cleaned_text,  # Save entire cleaned text
                'total_length': len(cleaned_text),
                'processing_date': self._get_current_datetime()
            }
            
        except Exception as e:
            return {
                'error': f"Failed to process {html_path}: {str(e)}",
                'document_type': 'unknown',
                'full_text': '',
                'total_length': 0,
                'processing_date': self._get_current_datetime()
            }
    
    def _clean_html(self, soup: BeautifulSoup) -> str:
        """Remove HTML tags and XBRL elements"""
        # Remove XBRL inline tags
        for tag in soup.find_all(['ix:nonnumeric', 'ix:nonfraction', 'ix:header', 'ix:hidden']):
            tag.decompose()
        
        # Remove script and style elements
        for tag in soup.find_all(['script', 'style']):
            tag.decompose()
        
        # Get clean text
        text = soup.get_text()
        
        # Clean up whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)  # Multiple newlines to double
        text = re.sub(r'[ \t]+', ' ', text)      # Multiple spaces to single
        text = text.strip()
        
        return text
    
    def _extract_sections(self, text: str) -> Dict[str, str]:
        """Extract key sections from document text"""
        sections = {}
        
        for section_name, patterns in self.section_patterns.items():
            section_text = self._find_section(text, patterns)
            if section_text:
                sections[section_name] = section_text
        
        return sections
    
    def _find_section(self, text: str, patterns: list) -> Optional[str]:
        """Find and extract a section using regex patterns"""
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                start = match.end()
                
                # Find next major section or end
                next_item = re.search(r'Item\s+\d+[A-Z]?\.|ITEM\s+\d+[A-Z]?\.', 
                                    text[start:], re.IGNORECASE)
                
                if next_item:
                    end = start + next_item.start()
                    section_text = text[start:end]
                else:
                    # Take next 5000 characters if no clear end
                    section_text = text[start:start+5000]
                
                # Clean and truncate
                section_text = section_text.strip()
                
                # For LLM processing, limit to reasonable length
                if len(section_text) > 3000:
                    section_text = section_text[:3000] + "..."
                
                return section_text
        
        return None
    
    def _extract_financial_metrics(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract key financial metrics from XBRL data"""
        metrics = {}
        
        try:
            # Look for common financial metrics in XBRL format
            metric_patterns = {
                'revenue': ['us-gaap:Revenues', 'us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax'],
                'net_income': ['us-gaap:NetIncomeLoss', 'us-gaap:ProfitLoss'],
                'total_assets': ['us-gaap:Assets'],
                'total_debt': ['us-gaap:DebtCurrent', 'us-gaap:LongTermDebt'],
                'cash': ['us-gaap:CashAndCashEquivalentsAtCarryingValue'],
                'stockholder_equity': ['us-gaap:StockholdersEquity']
            }
            
            for metric_name, xbrl_tags in metric_patterns.items():
                value = self._find_xbrl_value(soup, xbrl_tags)
                if value:
                    metrics[metric_name] = value
            
            # Calculate derived metrics
            if 'total_debt' in metrics and 'stockholder_equity' in metrics:
                try:
                    debt_to_equity = metrics['total_debt'] / metrics['stockholder_equity']
                    metrics['debt_to_equity_ratio'] = round(debt_to_equity, 2)
                except (ZeroDivisionError, TypeError):
                    pass
            
        except Exception as e:
            metrics['extraction_error'] = str(e)
        
        return metrics
    
    def _find_xbrl_value(self, soup: BeautifulSoup, tags: list) -> Optional[float]:
        """Find numerical value from XBRL tags"""
        for tag in tags:
            elements = soup.find_all(attrs={'name': tag})
            if elements:
                try:
                    # Get the most recent value (latest period)
                    for element in elements[:3]:  # Check first few
                        text = element.get_text(strip=True)
                        if text and text.replace('-', '').replace('.', '').isdigit():
                            return float(text)
                except (ValueError, AttributeError):
                    continue
        return None
    
    def _get_document_type(self, file_path: str) -> str:
        """Determine document type from filename"""
        path_str = str(file_path).lower()
        if '10-k' in path_str or '10k' in path_str:
            return '10-K'
        elif '10-q' in path_str or '10q' in path_str:
            return '10-Q'
        elif '8-k' in path_str or '8k' in path_str:
            return '8-K'
        else:
            return 'unknown'
    
    def _extract_filing_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract filing date from document"""
        try:
            # Look for XBRL date elements
            date_elements = soup.find_all(attrs={'name': 'dei:DocumentPeriodEndDate'})
            if date_elements:
                return date_elements[0].get_text(strip=True)
        except:
            pass
        return None
    
    def _get_current_datetime(self) -> str:
        """Get current datetime as string"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def process_company_documents(self, company_name: str) -> Dict[str, Any]:
        """Process all SEC documents for a company"""
        # Try both possible document locations
        company_dir_1 = OUTPUTS_DIR / company_name / "documents"
        company_dir_2 = OUTPUTS_DIR / "documents" / company_name
        
        # Find downloaded HTML files - try both locations
        html_files = []
        company_dir = None
        
        # Check first location
        if company_dir_1.exists():
            for pattern in ['*.htm', '*.html']:
                html_files.extend(company_dir_1.glob(f"**/{pattern}"))
            if html_files:
                company_dir = company_dir_1
        
        # If no files found, check second location
        if not html_files and company_dir_2.exists():
            for pattern in ['*.htm', '*.html']:
                html_files.extend(company_dir_2.glob(f"**/{pattern}"))
            if html_files:
                company_dir = company_dir_2
        
        if not html_files:
            return {'error': f"No HTML files found in either {company_dir_1} or {company_dir_2}"}
        
        processed_docs = {}
        
        for html_file in html_files:
            doc_key = html_file.stem  # filename without extension
            processed_docs[doc_key] = self.process_document(str(html_file))
        
        return {
            'company': company_name,
            'total_documents': len(processed_docs),
            'documents': processed_docs,
            'summary': self._create_summary(processed_docs)
        }
    
    def _create_summary(self, processed_docs: Dict[str, Any]) -> Dict[str, Any]:
        """Create summary of processed documents"""
        doc_types = {}
        total_sections = 0
        
        for doc_name, doc_data in processed_docs.items():
            if 'error' not in doc_data:
                doc_type = doc_data.get('document_type', 'unknown')
                doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
                total_sections += len(doc_data.get('sections', {}))
        
        return {
            'document_types': doc_types,
            'total_sections_extracted': total_sections,
            'processing_successful': len([d for d in processed_docs.values() if 'error' not in d])
        }


def main():
    """Test the processor with Ford documents"""
    processor = SECDocumentProcessor()
    
    # Process Ford documents
    result = processor.process_company_documents("FORD_MOTOR_CO_F")
    
    # Save processed data
    output_file = OUTPUTS_DIR / "FORD_MOTOR_CO_F" / "processed_documents.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(result, f, indent=2)
    
    print(f"Processed {result.get('total_documents', 0)} documents")
    print(f"Results saved to: {output_file}")


if __name__ == "__main__":
    main()