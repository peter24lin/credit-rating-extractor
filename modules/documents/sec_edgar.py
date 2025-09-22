"""
SEC EDGAR API Client Module
Handles fetching 10K, 10Q, and other SEC filings.
"""

import re
import json
import requests
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from urllib.parse import urljoin

# Import unified config
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import (
    SEC_EDGAR_BASE_URL, USER_AGENT, SEC_EDGAR_RATE_LIMIT, 
    SEC_FORM_TYPES, QUARTERS_TO_FETCH
)


class SECEdgarClient:
    """Client for SEC EDGAR API to fetch company filings."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.last_request_time = 0
        self.rate_limit_delay = 1.0 / SEC_EDGAR_RATE_LIMIT
        
    def _rate_limit(self):
        """Enforce rate limiting for SEC API."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()
    
    def _make_request(self, url: str) -> Optional[Dict]:
        """Make a rate-limited request to SEC API."""
        self._rate_limit()
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def get_company_submissions(self, cik: str) -> Optional[Dict]:
        """
        Get company submission history from SEC EDGAR.
        
        Args:
            cik: Company CIK number
            
        Returns:
            Company submissions data or None if error
        """
        # Format CIK with leading zeros
        cik_formatted = str(int(cik)).zfill(10)
        url = f"{SEC_EDGAR_BASE_URL}/submissions/CIK{cik_formatted}.json"
        
        print(f"Fetching submissions for CIK {cik_formatted}...")
        return self._make_request(url)
    
    def _parse_filing_date(self, date_str: str) -> Optional[datetime]:
        """Parse filing date string to datetime object."""
        try:
            return datetime.strptime(date_str, "%Y-%m-%d")
        except (ValueError, TypeError):
            return None
    
    def _get_quarters_cutoff_date(self) -> datetime:
        """Get cutoff date for last N quarters."""
        today = datetime.now()
        # Go back approximately N quarters (3 months each)
        cutoff = today - timedelta(days=QUARTERS_TO_FETCH * 90)
        return cutoff
    
    def get_latest_filings(self, cik: str, form_types: List[str], limit: int = 5) -> List[Dict]:
        """
        Get latest filings of specified types for a company.
        
        Args:
            cik: Company CIK number
            form_types: List of form types to search for (e.g., ['10-K', '10-Q'])
            limit: Maximum number of filings to return per type
            
        Returns:
            List of filing information dictionaries
        """
        submissions = self.get_company_submissions(cik)
        if not submissions:
            return []
        
        recent_filings = submissions.get('filings', {}).get('recent', {})
        if not recent_filings:
            return []
        
        # Extract filing data
        forms = recent_filings.get('form', [])
        filing_dates = recent_filings.get('filingDate', [])
        accession_numbers = recent_filings.get('accessionNumber', [])
        primary_documents = recent_filings.get('primaryDocument', [])
        
        filings = []
        cutoff_date = self._get_quarters_cutoff_date()
        
        for i, form in enumerate(forms):
            if form in form_types and i < len(filing_dates):
                filing_date = self._parse_filing_date(filing_dates[i])
                
                # Skip old filings for quarterly reports
                if form in ['10-Q', '10-Q/A'] and filing_date and filing_date < cutoff_date:
                    continue
                
                accession = accession_numbers[i] if i < len(accession_numbers) else ""
                primary_doc = primary_documents[i] if i < len(primary_documents) else ""
                
                if accession and primary_doc:
                    # Build document URL
                    accession_clean = accession.replace('-', '')
                    doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_clean}/{primary_doc}"
                    
                    filings.append({
                        'form': form,
                        'filingDate': filing_dates[i],
                        'accessionNumber': accession,
                        'primaryDocument': primary_doc,
                        'documentUrl': doc_url,
                        'filingDateParsed': filing_date
                    })
        
        # Sort by filing date (newest first) and limit results
        filings.sort(key=lambda x: x['filingDateParsed'] or datetime.min, reverse=True)
        
        # Group by form type and limit each
        result = []
        form_counts = {}
        
        for filing in filings:
            form_type = filing['form']
            if form_counts.get(form_type, 0) < limit:
                result.append(filing)
                form_counts[form_type] = form_counts.get(form_type, 0) + 1
        
        return result
    
    def get_latest_10k(self, cik: str) -> Optional[Dict]:
        """Get the latest 10-K filing for a company."""
        form_types = SEC_FORM_TYPES.get('10K', ['10-K'])
        filings = self.get_latest_filings(cik, form_types, limit=1)
        return filings[0] if filings else None
    
    def get_latest_10q(self, cik: str, count: int = 2) -> List[Dict]:
        """Get the latest 10-Q filings for a company."""
        form_types = SEC_FORM_TYPES.get('10Q', ['10-Q'])
        return self.get_latest_filings(cik, form_types, limit=count)
    
    def get_recent_8k(self, cik: str, count: int = 5) -> List[Dict]:
        """Get recent 8-K filings for a company."""
        form_types = SEC_FORM_TYPES.get('8K', ['8-K'])
        return self.get_latest_filings(cik, form_types, limit=count)
    
    def get_filing_content(self, document_url: str) -> Optional[str]:
        """
        Download and return the content of a filing document.
        
        Args:
            document_url: Direct URL to the filing document
            
        Returns:
            Document content as string or None if error
        """
        self._rate_limit()
        
        try:
            response = self.session.get(document_url, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            print(f"Error fetching document {document_url}: {e}")
            return None
    
    def get_company_facts(self, cik: str) -> Optional[Dict]:
        """
        Get company facts (financial data) from SEC EDGAR.
        
        Args:
            cik: Company CIK number
            
        Returns:
            Company facts data or None if error
        """
        cik_formatted = str(int(cik)).zfill(10)
        url = f"{SEC_EDGAR_BASE_URL}/api/xbrl/companyfacts/CIK{cik_formatted}.json"
        
        print(f"Fetching company facts for CIK {cik_formatted}...")
        return self._make_request(url)
    
    def search_filings(self, cik: str, form_type: str = None, date_after: str = None) -> List[Dict]:
        """
        Search for filings with specific criteria.
        
        Args:
            cik: Company CIK number
            form_type: Form type to filter by
            date_after: Only return filings after this date (YYYY-MM-DD)
            
        Returns:
            List of matching filings
        """
        submissions = self.get_company_submissions(cik)
        if not submissions:
            return []
        
        recent_filings = submissions.get('filings', {}).get('recent', {})
        if not recent_filings:
            return []
        
        forms = recent_filings.get('form', [])
        filing_dates = recent_filings.get('filingDate', [])
        accession_numbers = recent_filings.get('accessionNumber', [])
        primary_documents = recent_filings.get('primaryDocument', [])
        
        results = []
        cutoff_date = None
        if date_after:
            try:
                cutoff_date = datetime.strptime(date_after, "%Y-%m-%d")
            except ValueError:
                print(f"Invalid date format: {date_after}")
        
        for i, form in enumerate(forms):
            # Filter by form type if specified
            if form_type and form != form_type:
                continue
            
            # Filter by date if specified
            if cutoff_date and i < len(filing_dates):
                filing_date = self._parse_filing_date(filing_dates[i])
                if filing_date and filing_date <= cutoff_date:
                    continue
            
            if i < len(accession_numbers) and i < len(primary_documents):
                accession = accession_numbers[i]
                primary_doc = primary_documents[i]
                
                if accession and primary_doc:
                    accession_clean = accession.replace('-', '')
                    doc_url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession_clean}/{primary_doc}"
                    
                    results.append({
                        'form': form,
                        'filingDate': filing_dates[i] if i < len(filing_dates) else "",
                        'accessionNumber': accession,
                        'primaryDocument': primary_doc,
                        'documentUrl': doc_url
                    })
        
        return results


def main():
    """Test the SEC EDGAR client."""
    client = SECEdgarClient()
    
    # Test with Apple (CIK: 320193)
    test_cik = "320193"
    
    print(f"Testing SEC EDGAR client with CIK: {test_cik}")
    
    # Test latest 10-K
    print("\n=== Latest 10-K ===")
    latest_10k = client.get_latest_10k(test_cik)
    if latest_10k:
        print(f"Form: {latest_10k['form']}")
        print(f"Filing Date: {latest_10k['filingDate']}")
        print(f"Document URL: {latest_10k['documentUrl']}")
    else:
        print("No 10-K found")
    
    # Test latest 10-Q filings
    print("\n=== Latest 10-Q Filings ===")
    latest_10q = client.get_latest_10q(test_cik, count=2)
    for i, filing in enumerate(latest_10q):
        print(f"10-Q #{i+1}:")
        print(f"  Form: {filing['form']}")
        print(f"  Filing Date: {filing['filingDate']}")
        print(f"  Document URL: {filing['documentUrl']}")
    
    # Test recent 8-K filings
    print("\n=== Recent 8-K Filings ===")
    recent_8k = client.get_recent_8k(test_cik, count=3)
    for i, filing in enumerate(recent_8k):
        print(f"8-K #{i+1}:")
        print(f"  Form: {filing['form']}")
        print(f"  Filing Date: {filing['filingDate']}")
        print(f"  Document URL: {filing['documentUrl']}")


if __name__ == "__main__":
    main()