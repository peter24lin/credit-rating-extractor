"""
Investor Relations Scraper Module
Handles scraping earnings press releases and fixed income presentations from company websites.
"""

import re
import time
import requests
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from urllib.parse import urljoin, urlparse, quote
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

from config.settings import (
    USER_AGENT, IR_URL_PATTERNS, DOCUMENT_KEYWORDS, 
    SELENIUM_HEADLESS, SELENIUM_TIMEOUT, QUARTERS_TO_FETCH
)


class InvestorRelationsScraper:
    """Scrapes investor relations pages for earnings releases and presentations."""
    
    def __init__(self, use_selenium: bool = False):
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        self.use_selenium = use_selenium
        self.driver = None
        
        if use_selenium:
            self._setup_selenium()
    
    def _setup_selenium(self):
        """Setup Selenium Chrome driver."""
        try:
            chrome_options = Options()
            if SELENIUM_HEADLESS:
                chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument(f'--user-agent={USER_AGENT}')
            
            self.driver = webdriver.Chrome(
                service=webdriver.chrome.service.Service(ChromeDriverManager().install()),
                options=chrome_options
            )
            self.driver.set_page_load_timeout(SELENIUM_TIMEOUT)
            print("Selenium driver initialized successfully")
            
        except Exception as e:
            print(f"Failed to setup Selenium driver: {e}")
            self.use_selenium = False
    
    def __del__(self):
        """Cleanup Selenium driver."""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
    
    def _get_page_content(self, url: str) -> Optional[BeautifulSoup]:
        """Get page content using requests or Selenium."""
        try:
            if self.use_selenium and self.driver:
                self.driver.get(url)
                # Wait for page to load
                WebDriverWait(self.driver, SELENIUM_TIMEOUT).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                html = self.driver.page_source
                return BeautifulSoup(html, 'html.parser')
            else:
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return BeautifulSoup(response.content, 'html.parser')
                
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def _find_ir_page(self, company_url: str) -> Optional[str]:
        """Find the investor relations page URL."""
        if not company_url.startswith(('http://', 'https://')):
            company_url = f"https://{company_url}"
        
        parsed_url = urlparse(company_url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
        
        # Try common IR URL patterns
        for pattern in IR_URL_PATTERNS:
            ir_url = urljoin(base_url, pattern)
            try:
                response = self.session.head(ir_url, timeout=10)
                if response.status_code == 200:
                    print(f"Found IR page: {ir_url}")
                    return ir_url
            except:
                continue
        
        # Try to find IR link on main page
        try:
            soup = self._get_page_content(company_url)
            if soup:
                # Look for investor relations links
                ir_keywords = ['investor', 'investors', 'investor relations', 'ir']
                
                for link in soup.find_all('a', href=True):
                    link_text = link.get_text().lower()
                    href = link['href'].lower()
                    
                    for keyword in ir_keywords:
                        if keyword in link_text or keyword in href:
                            full_url = urljoin(company_url, link['href'])
                            print(f"Found IR page via link: {full_url}")
                            return full_url
        except Exception as e:
            print(f"Error searching for IR page on {company_url}: {e}")
        
        return None
    
    def _extract_date_from_text(self, text: str) -> Optional[datetime]:
        """Extract date from text using various patterns."""
        # Common date patterns
        date_patterns = [
            r'(\w+\s+\d{1,2},\s+\d{4})',  # January 15, 2024
            r'(\d{1,2}/\d{1,2}/\d{4})',   # 1/15/2024
            r'(\d{4}-\d{1,2}-\d{1,2})',   # 2024-01-15
            r'(\d{1,2}\s+\w+\s+\d{4})',   # 15 January 2024
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    # Try different date formats
                    for fmt in ['%B %d, %Y', '%m/%d/%Y', '%Y-%m-%d', '%d %B %Y']:
                        try:
                            return datetime.strptime(match, fmt)
                        except ValueError:
                            continue
                except:
                    continue
        
        return None
    
    def _is_relevant_date(self, doc_date: datetime) -> bool:
        """Check if document date is within the relevant timeframe."""
        if not doc_date:
            return False
        
        # Consider documents from last 2 years for broader coverage
        cutoff = datetime.now() - timedelta(days=365 * 2)
        return doc_date >= cutoff
    
    def _score_document_relevance(self, title: str, content: str, doc_type: str) -> float:
        """Score document relevance based on keywords."""
        title_lower = title.lower()
        content_lower = content.lower()
        
        keywords = DOCUMENT_KEYWORDS.get(doc_type, [])
        score = 0.0
        
        # Higher weight for title matches
        for keyword in keywords:
            if keyword in title_lower:
                score += 2.0
            if keyword in content_lower:
                score += 1.0
        
        # Penalty for irrelevant content
        irrelevant_keywords = ['annual report', '10-k', '10-q', 'proxy statement']
        if doc_type == 'earnings':
            for keyword in irrelevant_keywords:
                if keyword in title_lower:
                    score -= 1.0
        
        return score
    
    def _find_documents_on_page(self, url: str, doc_type: str) -> List[Dict[str, Any]]:
        """Find documents of specified type on a page."""
        soup = self._get_page_content(url)
        if not soup:
            return []
        
        documents = []
        keywords = DOCUMENT_KEYWORDS.get(doc_type, [])
        
        # Look for links to PDFs, press releases, presentations
        for link in soup.find_all('a', href=True):
            href = link['href']
            link_text = link.get_text().strip()
            
            # Skip if no meaningful text
            if len(link_text) < 5:
                continue
            
            # Check if this looks like the right type of document
            relevance_score = self._score_document_relevance(link_text, '', doc_type)
            
            if relevance_score <= 0:
                continue
            
            # Try to extract date from link text or nearby context
            doc_date = self._extract_date_from_text(link_text)
            
            # Look for date in parent/sibling elements if not found in link text
            if not doc_date:
                parent = link.parent
                if parent:
                    parent_text = parent.get_text()
                    doc_date = self._extract_date_from_text(parent_text)
            
            # Skip if date is too old
            if doc_date and not self._is_relevant_date(doc_date):
                continue
            
            # Build full URL
            full_url = urljoin(url, href)
            
            documents.append({
                'title': link_text,
                'url': full_url,
                'date': doc_date,
                'type': doc_type,
                'relevance_score': relevance_score,
                'source_page': url
            })
        
        # Sort by relevance score and date
        documents.sort(key=lambda x: (x['relevance_score'], x['date'] or datetime.min), reverse=True)
        
        return documents[:10]  # Return top 10 most relevant
    
    def find_earnings_releases(self, company_url: str) -> List[Dict[str, Any]]:
        """Find earnings press releases for a company."""
        ir_url = self._find_ir_page(company_url)
        if not ir_url:
            print(f"Could not find investor relations page for {company_url}")
            return []
        
        print(f"Searching for earnings releases on {ir_url}")
        
        documents = []
        
        # Search main IR page
        documents.extend(self._find_documents_on_page(ir_url, 'earnings'))
        
        # Try to find press releases or news section
        soup = self._get_page_content(ir_url)
        if soup:
            news_keywords = ['press release', 'news', 'earnings', 'results']
            
            for link in soup.find_all('a', href=True):
                link_text = link.get_text().lower()
                
                for keyword in news_keywords:
                    if keyword in link_text:
                        news_url = urljoin(ir_url, link['href'])
                        print(f"Found news/press release section: {news_url}")
                        documents.extend(self._find_documents_on_page(news_url, 'earnings'))
                        break
        
        # Filter for last 2 quarters and remove duplicates
        unique_docs = {}
        for doc in documents:
            # Use URL as key to remove duplicates
            if doc['url'] not in unique_docs:
                unique_docs[doc['url']] = doc
        
        result = list(unique_docs.values())
        
        # Sort by date (newest first) and limit to reasonable number
        result.sort(key=lambda x: x['date'] or datetime.min, reverse=True)
        
        print(f"Found {len(result)} earnings-related documents")
        return result[:5]  # Return top 5
    
    def find_fixed_income_presentations(self, company_url: str) -> List[Dict[str, Any]]:
        """Find fixed income presentations for a company."""
        ir_url = self._find_ir_page(company_url)
        if not ir_url:
            print(f"Could not find investor relations page for {company_url}")
            return []
        
        print(f"Searching for fixed income presentations on {ir_url}")
        
        documents = []
        
        # Search main IR page
        documents.extend(self._find_documents_on_page(ir_url, 'fixed_income'))
        
        # Try to find presentations or debt investor section
        soup = self._get_page_content(ir_url)
        if soup:
            fi_keywords = ['presentations', 'debt', 'fixed income', 'bonds', 'credit']
            
            for link in soup.find_all('a', href=True):
                link_text = link.get_text().lower()
                
                for keyword in fi_keywords:
                    if keyword in link_text:
                        fi_url = urljoin(ir_url, link['href'])
                        print(f"Found fixed income section: {fi_url}")
                        documents.extend(self._find_documents_on_page(fi_url, 'fixed_income'))
                        break
        
        # Remove duplicates and sort
        unique_docs = {}
        for doc in documents:
            if doc['url'] not in unique_docs:
                unique_docs[doc['url']] = doc
        
        result = list(unique_docs.values())
        result.sort(key=lambda x: x['date'] or datetime.min, reverse=True)
        
        print(f"Found {len(result)} fixed income-related documents")
        return result[:3]  # Return top 3
    
    def get_company_website(self, company_name: str, ticker: str) -> Optional[str]:
        """Attempt to find company website URL."""
        # Try common patterns first
        domain_guesses = [
            f"https://www.{ticker.lower()}.com",
            f"https://{ticker.lower()}.com", 
            f"https://www.{company_name.lower().replace(' ', '')}.com"
        ]
        
        for guess in domain_guesses:
            try:
                response = self.session.head(guess, timeout=10)
                if response.status_code == 200:
                    print(f"Found company website: {guess}")
                    return guess
            except:
                continue
        
        print(f"Could not determine website for {company_name} ({ticker})")
        return None


def main():
    """Test the IR scraper."""
    scraper = InvestorRelationsScraper(use_selenium=False)
    
    # Test with a well-known company
    test_company = "microsoft.com"
    
    print(f"Testing IR scraper with {test_company}")
    
    # Test earnings releases
    print("\n=== Earnings Releases ===")
    earnings = scraper.find_earnings_releases(test_company)
    for i, doc in enumerate(earnings):
        print(f"{i+1}. {doc['title']}")
        print(f"   Date: {doc['date']}")
        print(f"   URL: {doc['url']}")
        print(f"   Relevance: {doc['relevance_score']}")
        print()
    
    # Test fixed income presentations
    print("\n=== Fixed Income Presentations ===")
    fi_docs = scraper.find_fixed_income_presentations(test_company)
    for i, doc in enumerate(fi_docs):
        print(f"{i+1}. {doc['title']}")
        print(f"   Date: {doc['date']}")
        print(f"   URL: {doc['url']}")
        print(f"   Relevance: {doc['relevance_score']}")
        print()


if __name__ == "__main__":
    main()