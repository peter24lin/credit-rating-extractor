"""
Company Resolver Module
Handles mapping between company names, ticker symbols, and CIK numbers.
"""

import re
import json
import requests
import time
from typing import Optional, Dict, Any, List
from pathlib import Path

from config.settings import SEC_EDGAR_BASE_URL, USER_AGENT, CONFIG_DIR


class CompanyResolver:
    """Resolves company names to ticker symbols and CIK numbers."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.company_tickers_cache = None
        self.cache_file = CONFIG_DIR / "company_tickers_cache.json"
        
    def _load_sec_company_tickers(self) -> Dict[str, Any]:
        """Load SEC company tickers JSON (cached version)."""
        if self.company_tickers_cache is not None:
            return self.company_tickers_cache
            
        # Try to load from cache first
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r') as f:
                    self.company_tickers_cache = json.load(f)
                    print(f"Loaded {len(self.company_tickers_cache)} companies from cache")
                    return self.company_tickers_cache
            except Exception as e:
                print(f"Failed to load cache: {e}")
        
        # Fetch from SEC if cache doesn't exist or failed to load
        try:
            print("Fetching company tickers from SEC EDGAR...")
            url = "https://www.sec.gov/files/company_tickers.json"
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            self.company_tickers_cache = response.json()
            
            # Save to cache
            with open(self.cache_file, 'w') as f:
                json.dump(self.company_tickers_cache, f, indent=2)
                
            print(f"Fetched and cached {len(self.company_tickers_cache)} companies")
            return self.company_tickers_cache
            
        except Exception as e:
            print(f"Failed to fetch company tickers: {e}")
            return {}
    
    def _normalize_company_name(self, name: str) -> str:
        """Normalize company name for matching."""
        # Remove common suffixes and normalize
        name = name.upper().strip()
        
        # Remove common company suffixes
        suffixes = [
            r'\s+INC\.?$', r'\s+CORP\.?$', r'\s+CORPORATION$', r'\s+LTD\.?$',
            r'\s+LLC$', r'\s+LP$', r'\s+CO\.?$', r'\s+COMPANY$',
            r'\s+LIMITED$', r'\s+GROUP$', r'\s+HOLDINGS?$'
        ]
        
        for suffix in suffixes:
            name = re.sub(suffix, '', name)
        
        # Remove extra whitespace and punctuation
        name = re.sub(r'[^\w\s]', ' ', name)
        name = re.sub(r'\s+', ' ', name).strip()
        
        return name
    
    def resolve_company(self, identifier: str) -> Optional[Dict[str, Any]]:
        """
        Resolve company identifier (name, ticker, or CIK) to complete company info.
        
        Args:
            identifier: Company name, ticker symbol, or CIK
            
        Returns:
            Dict with 'cik', 'ticker', 'title' or None if not found
        """
        if not identifier:
            return None
            
        companies = self._load_sec_company_tickers()
        if not companies:
            return None
        
        identifier = identifier.strip()
        
        # Check if it's a CIK (all digits, possibly with leading zeros)
        if identifier.isdigit():
            cik = str(int(identifier))  # Remove leading zeros
            for key, company in companies.items():
                if str(company.get('cik_str', '')).lstrip('0') == cik:
                    return {
                        'cik': company['cik_str'],
                        'ticker': company['ticker'],
                        'title': company['title']
                    }
        
        # Check if it's a ticker symbol (exact match, case insensitive)
        ticker_upper = identifier.upper()
        for key, company in companies.items():
            if company.get('ticker', '').upper() == ticker_upper:
                return {
                    'cik': company['cik_str'], 
                    'ticker': company['ticker'],
                    'title': company['title']
                }
        
        # Check if it's a company name (fuzzy matching)
        normalized_input = self._normalize_company_name(identifier)
        
        # First pass: exact match on normalized names
        for key, company in companies.items():
            normalized_title = self._normalize_company_name(company.get('title', ''))
            if normalized_title == normalized_input:
                return {
                    'cik': company['cik_str'],
                    'ticker': company['ticker'], 
                    'title': company['title']
                }
        
        # Second pass: partial match (input contained in company name)
        for key, company in companies.items():
            normalized_title = self._normalize_company_name(company.get('title', ''))
            if normalized_input in normalized_title or normalized_title in normalized_input:
                return {
                    'cik': company['cik_str'],
                    'ticker': company['ticker'],
                    'title': company['title']
                }
        
        return None
    
    def search_companies(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Search for companies matching the query.
        
        Args:
            query: Search query
            limit: Maximum number of results
            
        Returns:
            List of matching companies
        """
        if not query:
            return []
            
        companies = self._load_sec_company_tickers()
        if not companies:
            return []
        
        results = []
        normalized_query = self._normalize_company_name(query)
        
        for key, company in companies.items():
            # Check ticker match
            if query.upper() == company.get('ticker', '').upper():
                results.append({
                    'cik': company['cik_str'],
                    'ticker': company['ticker'],
                    'title': company['title'],
                    'match_type': 'ticker'
                })
                continue
            
            # Check company name match
            normalized_title = self._normalize_company_name(company.get('title', ''))
            if normalized_query in normalized_title:
                results.append({
                    'cik': company['cik_str'],
                    'ticker': company['ticker'],
                    'title': company['title'],
                    'match_type': 'name'
                })
                
            if len(results) >= limit:
                break
        
        return results
    
    def format_cik(self, cik: str) -> str:
        """Format CIK with leading zeros for URL usage."""
        if not cik:
            return ""
        # Remove any existing leading zeros, then pad to 10 digits
        return str(int(cik)).zfill(10)


def main():
    """Test the company resolver."""
    resolver = CompanyResolver()
    
    # Test cases
    test_companies = [
        "AAPL",
        "Ford Motor Company", 
        "320193",  # Apple's CIK
        "Microsoft Corporation",
        "TSLA"
    ]
    
    for company in test_companies:
        print(f"\nSearching for: {company}")
        result = resolver.resolve_company(company)
        if result:
            print(f"  Found: {result['title']} ({result['ticker']}) - CIK: {result['cik']}")
        else:
            print(f"  Not found")
            # Show search results
            search_results = resolver.search_companies(company, 3)
            if search_results:
                print(f"  Similar companies:")
                for r in search_results:
                    print(f"    {r['title']} ({r['ticker']}) - CIK: {r['cik']}")


if __name__ == "__main__":
    main()