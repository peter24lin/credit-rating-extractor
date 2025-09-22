"""
Fitch Credit Rating Extractor Module
Part of the Financial Intelligence System

Extracts credit ratings from Fitch Ratings using Google Custom Search API
and Selenium for enhanced data extraction.
"""

import os
import json
import re
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
import requests
from bs4 import BeautifulSoup

try:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
    from selenium.webdriver.chrome.service import Service
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

# Import unified config
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import (
    USER_AGENT, GOOGLE_SEARCH_API_KEY, GOOGLE_SEARCH_ENGINE_ID,
    SELENIUM_HEADLESS, SELENIUM_TIMEOUT, OUTPUTS_DIR
)


class FitchRatingExtractor:
    """Extracts credit ratings from Fitch Ratings."""
    
    def __init__(self, use_selenium=False):
        self.google_api_key = GOOGLE_SEARCH_API_KEY
        self.google_cse_id = GOOGLE_SEARCH_ENGINE_ID
        self.use_selenium = use_selenium and SELENIUM_AVAILABLE
        self.driver = None
        
        if not GOOGLE_API_AVAILABLE:
            print("Warning: Google API client not available. Search functionality limited.")
        
        if not self.google_api_key or not self.google_cse_id:
            print("Warning: Google API credentials not configured. Search functionality limited.")
            
        # Request session for HTTP requests
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        
        # Rate limiting
        self.last_request_time = 0
        self.request_delay = 0.5  # 0.5 seconds between requests
        
        if self.use_selenium:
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
            
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            self.driver.set_page_load_timeout(SELENIUM_TIMEOUT)
            
        except Exception as e:
            print(f"Failed to setup Selenium: {e}")
            self.use_selenium = False
    
    def __del__(self):
        """Cleanup Selenium driver."""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
    
    def _rate_limit(self):
        """Implement rate limiting."""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.request_delay:
            time.sleep(self.request_delay - elapsed)
        self.last_request_time = time.time()
    
    def search_google(self, query: str, num_results: int = 10) -> List[Dict[str, str]]:
        """Search Google for Fitch ratings."""
        if not GOOGLE_API_AVAILABLE or not self.google_api_key:
            return []
        
        try:
            self._rate_limit()
            service = build("customsearch", "v1", developerKey=self.google_api_key)
            
            result = service.cse().list(
                q=query,
                cx=self.google_cse_id,
                num=num_results
            ).execute()
            
            search_results = []
            for item in result.get('items', []):
                search_results.append({
                    'title': item.get('title', ''),
                    'link': item.get('link', ''),
                    'snippet': item.get('snippet', '')
                })
            
            return search_results
            
        except HttpError as e:
            print(f"Google search failed: {e}")
            return []
        except Exception as e:
            print(f"Search error: {e}")
            return []
    
    def extract_rating_from_text(self, text: str) -> Dict[str, Any]:
        """Extract rating information from text."""
        if not text:
            return {}
        
        # Rating patterns (Fitch uses: AAA, AA+, AA, AA-, A+, A, A-, BBB+, etc.)
        rating_patterns = [
            r'\b([A-D](?:AA|A)?[\+\-]?)\b',  # Standard ratings
            r'\((([A-D](?:AA|A)?[\+\-]?)(?:/([A-Za-z\s]+))?)\)',  # Ratings in parentheses
        ]
        
        # Outlook patterns
        outlook_patterns = [
            r'outlook\s+(stable|positive|negative|evolving)',
            r'(stable|positive|negative|evolving)\s+outlook',
        ]
        
        # Watch status patterns
        watch_patterns = [
            r'watch\s+(positive|negative)',
            r'rating\s+watch\s+(positive|negative)',
        ]
        
        # Action patterns
        action_patterns = [
            r'(affirms?|upgrades?|downgrades?|assigns?|withdraws?)',
        ]
        
        extracted = {}
        
        # Extract rating
        for pattern in rating_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    rating = match[0] if match[0] else match[1]
                else:
                    rating = match
                
                if rating and len(rating) >= 1 and rating[0] in 'ABCD':
                    extracted['rating'] = rating.upper()
                    break
            if 'rating' in extracted:
                break
        
        # Extract outlook
        for pattern in outlook_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted['outlook'] = match.group(1).title()
                break
        
        # Extract watch status
        for pattern in watch_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted['watch_status'] = f"Watch {match.group(1).title()}"
                break
        
        # Extract action
        for pattern in action_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted['last_action'] = match.group(1).title()
                break
        
        return extracted
    
    def fetch_page_content(self, url: str) -> Optional[str]:
        """Fetch page content using requests or Selenium."""
        try:
            if self.use_selenium and self.driver:
                self.driver.get(url)
                WebDriverWait(self.driver, SELENIUM_TIMEOUT).until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )
                return self.driver.page_source
            else:
                self._rate_limit()
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.text
                
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def extract_rating_from_page(self, url: str) -> Dict[str, Any]:
        """Extract rating information from a Fitch page."""
        content = self.fetch_page_content(url)
        if not content:
            return {}
        
        soup = BeautifulSoup(content, 'html.parser')
        
        # Get page text for extraction
        page_text = soup.get_text()
        
        # Extract rating information
        rating_info = self.extract_rating_from_text(page_text)
        
        if rating_info:
            rating_info['source_url'] = url
            rating_info['source_title'] = soup.title.string if soup.title else ""
        
        return rating_info
    
    def extract_company_rating(self, company_name: str, ticker: str = None) -> Dict[str, Any]:
        """
        Extract rating for a company.
        
        Args:
            company_name: Company name
            ticker: Optional ticker symbol
            
        Returns:
            Dictionary with rating information
        """
        print(f"Extracting Fitch rating for: {company_name}")
        
        # Build search queries
        search_queries = [
            f'"{company_name}" credit rating site:fitchratings.com',
            f'"{company_name}" rating fitch',
        ]
        
        if ticker:
            search_queries.insert(1, f'"{ticker}" rating site:fitchratings.com')
        
        best_result = None
        best_confidence = 0
        
        for query in search_queries:
            print(f"Searching: {query}")
            search_results = self.search_google(query, num_results=5)
            
            for result in search_results:
                # Extract rating from snippet first
                snippet_rating = self.extract_rating_from_text(result['snippet'])
                
                if snippet_rating.get('rating'):
                    confidence = 0.85  # High confidence for ratings found in snippets
                    
                    rating_data = {
                        'company': company_name,
                        'ticker': ticker,
                        'rating': snippet_rating.get('rating'),
                        'outlook': snippet_rating.get('outlook'),
                        'watch_status': snippet_rating.get('watch_status'),
                        'last_action': snippet_rating.get('last_action'),
                        'source_url': result['link'],
                        'source_title': result['title'],
                        'confidence_score': confidence,
                        'extraction_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        'extraction_method': 'search_snippet'
                    }
                    
                    if confidence > best_confidence:
                        best_result = rating_data
                        best_confidence = confidence
                
                # Also try extracting from the full page
                if 'fitchratings.com' in result['link']:
                    page_rating = self.extract_rating_from_page(result['link'])
                    
                    if page_rating.get('rating'):
                        confidence = 0.75  # Good confidence for page extraction
                        
                        rating_data = {
                            'company': company_name,
                            'ticker': ticker,
                            'rating': page_rating.get('rating'),
                            'outlook': page_rating.get('outlook'),
                            'watch_status': page_rating.get('watch_status'),
                            'last_action': page_rating.get('last_action'),
                            'source_url': result['link'],
                            'source_title': page_rating.get('source_title', result['title']),
                            'confidence_score': confidence,
                            'extraction_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'extraction_method': 'page_extraction'
                        }
                        
                        if confidence > best_confidence:
                            best_result = rating_data
                            best_confidence = confidence
        
        if best_result:
            print(f"Found rating: {best_result['rating']} (confidence: {best_confidence:.2f})")
            return best_result
        else:
            print("No rating found")
            return {
                'company': company_name,
                'ticker': ticker,
                'status': 'no_rating_found',
                'search_queries': search_queries,
                'extraction_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
    
    def save_rating(self, rating_data: Dict[str, Any], output_dir: str = None) -> str:
        """Save rating data to file."""
        if not output_dir:
            output_dir = OUTPUTS_DIR / "ratings"
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create filename
        company_name = rating_data.get('company', 'unknown').replace(' ', '_').lower()
        filename = f"fitch_{company_name}_rating.json"
        filepath = output_dir / filename
        
        # Save data
        with open(filepath, 'w') as f:
            json.dump(rating_data, f, indent=2, default=str)
        
        print(f"Rating saved to: {filepath}")
        return str(filepath)


def main():
    """Test the Fitch extractor."""
    extractor = FitchRatingExtractor(use_selenium=False)
    
    # Test companies
    test_companies = [
        {"name": "Ford Motor Company", "ticker": "F"},
        {"name": "Apple Inc", "ticker": "AAPL"},
    ]
    
    for company in test_companies:
        print(f"\n{'='*50}")
        result = extractor.extract_company_rating(
            company['name'], 
            company['ticker']
        )
        
        if result.get('rating'):
            print(f"SUCCESS: {result['rating']} - {result.get('outlook', 'N/A')}")
        else:
            print(f"FAILED: No rating found")


if __name__ == "__main__":
    main()