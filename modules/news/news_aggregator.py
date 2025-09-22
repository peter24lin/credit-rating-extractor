"""
News Aggregator for Financial Outlets
Collects Ford-related news from multiple financial sources
"""

import json
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path
import sys
import time
import re
from urllib.parse import quote_plus

# Add modules to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import GOOGLE_SEARCH_API_KEY, GOOGLE_SEARCH_ENGINE_ID, USER_AGENT

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False
    print("Warning: yfinance not available. Install with: pip install yfinance")

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    print("Warning: BeautifulSoup not available. Install with: pip install beautifulsoup4")

try:
    import feedparser
    FEEDPARSER_AVAILABLE = True
except ImportError:
    FEEDPARSER_AVAILABLE = False
    print("Warning: feedparser not available. Install with: pip install feedparser")


class NewsAggregator:
    """Aggregate news from multiple financial sources"""
    
    def __init__(self, company_ticker: str = "F", company_name: str = "Ford Motor"):
        self.ticker = company_ticker
        self.company_name = company_name
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        
        # News sources configuration
        self.sources = {
            'yahoo_finance': {'enabled': YFINANCE_AVAILABLE, 'priority': 1},
            'rss_feeds': {'enabled': FEEDPARSER_AVAILABLE, 'priority': 2},
            'google_news': {'enabled': False, 'priority': 3},  # Disabled due to quota
            'reuters': {'enabled': BS4_AVAILABLE, 'priority': 4},
            'agency_news': {'enabled': False, 'priority': 5}  # Disabled due to quota
        }
        
        # RSS feed URLs
        self.rss_feeds = [
            ('Yahoo Finance RSS', 'https://finance.yahoo.com/rss/topfinstories'),
            ('MarketWatch', 'https://feeds.marketwatch.com/marketwatch/topstories/'),
            ('Seeking Alpha', 'https://seekingalpha.com/feed.xml')
        ]
    
    def get_all_news(self, days_back: int = 30) -> Dict[str, Any]:
        """Aggregate news from all available sources"""
        cutoff_date = datetime.now() - timedelta(days=days_back)
        all_news = []
        
        print(f"Collecting news for {self.company_name} ({self.ticker}) - last {days_back} days")
        
        # 1. Yahoo Finance (most reliable)
        if self.sources['yahoo_finance']['enabled']:
            try:
                yahoo_news = self._get_yahoo_finance_news()
                all_news.extend(yahoo_news)
                print(f"✓ Yahoo Finance: {len(yahoo_news)} articles")
            except Exception as e:
                print(f"✗ Yahoo Finance failed: {e}")
        
        # 2. RSS Feeds
        if self.sources['rss_feeds']['enabled']:
            try:
                rss_news = self._get_rss_news()
                all_news.extend(rss_news)
                print(f"✓ RSS Feeds: {len(rss_news)} articles")
            except Exception as e:
                print(f"✗ RSS Feeds failed: {e}")
        
        # 3. Google News Search (disabled due to quota)
        if self.sources['google_news']['enabled']:
            try:
                google_news = self._get_google_news()
                all_news.extend(google_news)
                print(f"✓ Google News: {len(google_news)} articles")
            except Exception as e:
                print(f"✗ Google News failed: {e}")
        
        # 4. Rating Agency News (disabled due to quota)
        if self.sources['agency_news']['enabled']:
            try:
                agency_news = self._get_rating_agency_news()
                all_news.extend(agency_news)
                print(f"✓ Rating Agencies: {len(agency_news)} articles")
            except Exception as e:
                print(f"✗ Rating Agencies failed: {e}")
        
        # 5. Reuters (if possible)
        if self.sources['reuters']['enabled']:
            try:
                reuters_news = self._get_reuters_news()
                all_news.extend(reuters_news)
                print(f"✓ Reuters: {len(reuters_news)} articles")
            except Exception as e:
                print(f"✗ Reuters failed: {e}")
        
        # Filter by date and deduplicate
        filtered_news = self._filter_and_dedupe(all_news, cutoff_date)
        
        return {
            'company': self.company_name,
            'ticker': self.ticker,
            'collection_date': datetime.now().isoformat(),
            'days_back': days_back,
            'total_articles': len(filtered_news),
            'sources_used': [k for k, v in self.sources.items() if v['enabled']],
            'articles': filtered_news
        }
    
    def _get_yahoo_finance_news(self) -> List[Dict[str, Any]]:
        """Get news from Yahoo Finance"""
        if not YFINANCE_AVAILABLE:
            return []
        
        try:
            ticker = yf.Ticker(self.ticker)
            news = ticker.news
            
            formatted_news = []
            for item in news[:20]:  # Limit to latest 20
                try:
                    # News structure changed - data is now in 'content'
                    content = item.get('content', {})
                    formatted_news.append({
                        'date': content.get('pubDate', ''),
                        'source': 'Yahoo Finance',
                        'publisher': content.get('provider', {}).get('displayName', 'Yahoo Finance'),
                        'title': content.get('title', ''),
                        'url': content.get('canonicalUrl', {}).get('url', ''),
                        'summary': content.get('summary', '')[:500],
                        'relevance': 'high'
                    })
                except (KeyError, TypeError, OSError):
                    continue
            
            return formatted_news
            
        except Exception as e:
            print(f"Yahoo Finance error: {e}")
            return []
    
    def _get_rss_news(self) -> List[Dict[str, Any]]:
        """Get news from RSS feeds and filter for Ford-related content"""
        if not FEEDPARSER_AVAILABLE:
            return []
        
        all_articles = []
        
        for source_name, feed_url in self.rss_feeds:
            try:
                feed = feedparser.parse(feed_url)
                
                for entry in feed.entries[:20]:  # Limit per feed
                    # Check if article is Ford-related
                    title = entry.get('title', '')
                    summary = entry.get('summary', entry.get('description', ''))
                    
                    if self._is_ford_related(title, summary):
                        all_articles.append({
                            'date': entry.get('published', entry.get('updated', '')),
                            'source': source_name,
                            'publisher': source_name,
                            'title': title,
                            'url': entry.get('link', ''),
                            'summary': summary[:500],
                            'relevance': self._calculate_relevance(title, summary)
                        })
                        
            except Exception as e:
                print(f"RSS feed error for {source_name}: {e}")
                continue
        
        return all_articles
    
    def _is_ford_related(self, title: str, summary: str) -> bool:
        """Check if article content is related to Ford"""
        text = (title + ' ' + summary).lower()
        ford_keywords = [
            'ford', 'f)', 'ford motor', 'automotive', 'auto industry',
            'electric vehicle', 'ev market', 'pickup truck', 'f-150',
            'mustang', 'bronco', 'lincoln'
        ]
        return any(keyword in text for keyword in ford_keywords)
    
    def _calculate_relevance(self, title: str, summary: str) -> str:
        """Calculate relevance based on Ford-specific terms"""
        text = (title + ' ' + summary).lower()
        
        # High relevance terms
        high_terms = ['ford', 'ford motor', 'f)', 'credit rating', 'earnings']
        if any(term in text for term in high_terms):
            return 'high'
        
        # Medium relevance terms
        medium_terms = ['automotive', 'auto industry', 'electric vehicle', 'ev']
        if any(term in text for term in medium_terms):
            return 'medium'
        
        return 'low'
    
    def _get_google_news(self) -> List[Dict[str, Any]]:
        """Search Google News for Ford-related financial news"""
        if not GOOGLE_SEARCH_API_KEY:
            return []
        
        # Search queries for different types of Ford news
        queries = [
            f"{self.company_name} earnings financial",
            f"{self.ticker} rating outlook credit",
            f"{self.company_name} Bloomberg Reuters",
            f"Ford Motor EV electric vehicle news",
            f"Ford quarterly results financial"
        ]
        
        all_results = []
        
        for query in queries:
            try:
                results = self._google_search(query, num_results=5)
                all_results.extend(results)
                time.sleep(1)  # Rate limiting
            except Exception as e:
                print(f"Google search failed for '{query}': {e}")
                continue
        
        return all_results
    
    def _google_search(self, query: str, num_results: int = 10) -> List[Dict[str, Any]]:
        """Perform Google Custom Search"""
        url = "https://customsearch.googleapis.com/customsearch/v1"
        
        params = {
            'key': GOOGLE_SEARCH_API_KEY,
            'cx': GOOGLE_SEARCH_ENGINE_ID,
            'q': query,
            'num': num_results,
            'dateRestrict': 'm1',  # Last month
            'sort': 'date'
        }
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        data = response.json()
        results = []
        
        for item in data.get('items', []):
            # Determine if this is likely a news article
            snippet = item.get('snippet', '')
            if self._is_relevant_news(item.get('title', ''), snippet):
                results.append({
                    'date': self._extract_date(snippet),
                    'source': 'Google News',
                    'publisher': self._extract_domain(item.get('link', '')),
                    'title': item.get('title', ''),
                    'url': item.get('link', ''),
                    'summary': snippet[:500],
                    'relevance': self._calculate_relevance(item.get('title', ''), snippet)
                })
        
        return results
    
    def _get_rating_agency_news(self) -> List[Dict[str, Any]]:
        """Get news from rating agencies about Ford"""
        agency_searches = [
            f"{self.company_name} site:fitchratings.com",
            f"{self.company_name} site:moodys.com", 
            f"{self.company_name} site:spglobal.com",
            f"Ford rating outlook credit agency"
        ]
        
        agency_news = []
        
        for query in agency_searches:
            try:
                if GOOGLE_SEARCH_API_KEY:
                    results = self._google_search(query, num_results=3)
                    for result in results:
                        result['source'] = 'Rating Agency'
                        result['relevance'] = 'high'  # Agency news is highly relevant
                    agency_news.extend(results)
                    time.sleep(1)
            except Exception as e:
                print(f"Agency search failed for '{query}': {e}")
                continue
        
        return agency_news
    
    def _get_reuters_news(self) -> List[Dict[str, Any]]:
        """Attempt to get news from Reuters"""
        if not BS4_AVAILABLE:
            return []
        
        try:
            # Try Reuters company page
            url = f"https://www.reuters.com/companies/{self.ticker}.N"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for news articles (this is brittle and may break)
                articles = soup.find_all('a', href=re.compile(r'/business/'))
                
                reuters_news = []
                for article in articles[:5]:  # Limit to 5
                    title = article.get_text(strip=True)
                    href = article.get('href', '')
                    
                    if title and self.company_name.lower() in title.lower():
                        reuters_news.append({
                            'date': datetime.now().isoformat(),  # Can't reliably extract date
                            'source': 'Reuters',
                            'publisher': 'Reuters',
                            'title': title,
                            'url': f"https://www.reuters.com{href}" if href.startswith('/') else href,
                            'summary': title,  # Limited info available
                            'relevance': 'medium'
                        })
                
                return reuters_news
        except Exception as e:
            print(f"Reuters scraping failed: {e}")
        
        return []
    
    def _is_relevant_news(self, title: str, snippet: str) -> bool:
        """Check if search result is relevant financial news"""
        text = (title + " " + snippet).lower()
        
        # Relevant keywords
        financial_keywords = [
            'earnings', 'revenue', 'profit', 'loss', 'financial', 'quarterly',
            'rating', 'outlook', 'credit', 'debt', 'stock', 'shares',
            'dividend', 'guidance', 'forecast', 'analyst', 'upgrade', 'downgrade'
        ]
        
        # Ford-specific keywords
        ford_keywords = ['ford', 'f stock', 'motor company']
        
        # Check for relevance
        has_financial = any(keyword in text for keyword in financial_keywords)
        has_ford = any(keyword in text for keyword in ford_keywords)
        
        return has_financial and has_ford
    
    def _calculate_relevance(self, title: str, snippet: str) -> str:
        """Calculate relevance score for news item"""
        text = (title + " " + snippet).lower()
        
        high_relevance = ['rating', 'earnings', 'quarterly', 'outlook', 'credit']
        medium_relevance = ['revenue', 'profit', 'financial', 'analyst']
        
        if any(keyword in text for keyword in high_relevance):
            return 'high'
        elif any(keyword in text for keyword in medium_relevance):
            return 'medium'
        else:
            return 'low'
    
    def _extract_date(self, text: str) -> str:
        """Try to extract date from text snippet"""
        # Look for date patterns
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'\d{1,2}/\d{1,2}/\d{4}',  # MM/DD/YYYY
            r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},?\s+\d{4}'
        ]
        
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group()
        
        # Default to current date if no date found
        return datetime.now().isoformat()
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain name from URL"""
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            return domain.replace('www.', '')
        except:
            return 'Unknown'
    
    def _filter_and_dedupe(self, news_list: List[Dict[str, Any]], cutoff_date: datetime) -> List[Dict[str, Any]]:
        """Filter news by date and remove duplicates"""
        # Filter by date
        filtered = []
        for item in news_list:
            try:
                # Parse date
                item_date = datetime.fromisoformat(item['date'].replace('Z', '+00:00'))
                if item_date.replace(tzinfo=None) >= cutoff_date:
                    filtered.append(item)
            except:
                # Keep items with unparseable dates
                filtered.append(item)
        
        # Deduplicate by title similarity
        deduplicated = []
        seen_titles = set()
        
        for item in filtered:
            title_key = item['title'].lower().strip()[:50]  # First 50 chars
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                deduplicated.append(item)
        
        # Sort by date (newest first)
        try:
            deduplicated.sort(key=lambda x: x['date'], reverse=True)
        except:
            pass  # Skip sorting if dates are inconsistent
        
        return deduplicated[:50]  # Limit to 50 most recent articles


def main():
    """Test the news aggregator"""
    aggregator = NewsAggregator("F", "Ford Motor")
    
    print("Testing Ford News Aggregator...")
    news_data = aggregator.get_all_news(days_back=30)
    
    # Save results
    from config.settings import OUTPUTS_DIR
    output_file = OUTPUTS_DIR / "FORD_MOTOR_CO_F" / "ford_news.json"
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        json.dump(news_data, f, indent=2)
    
    print(f"\nNews aggregation complete!")
    print(f"Total articles: {news_data['total_articles']}")
    print(f"Sources used: {', '.join(news_data['sources_used'])}")
    print(f"Results saved to: {output_file}")
    
    # Print sample articles
    if news_data['articles']:
        print(f"\nSample articles:")
        for i, article in enumerate(news_data['articles'][:3]):
            print(f"{i+1}. {article['title']}")
            print(f"   Source: {article['source']} | Relevance: {article['relevance']}")
            print(f"   Date: {article['date']}")
            print()


if __name__ == "__main__":
    main()