#!/usr/bin/env python3
"""
Direct test of Ford Motor Company Fitch rating page
"""

import sys
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

def extract_ford_rating():
    """Extract Ford's rating directly from Fitch page"""
    
    # Setup Chrome options
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    try:
        # Initialize driver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        print("Accessing Ford's Fitch rating page...")
        driver.get("https://www.fitchratings.com/entity/ford-motor-company-80088995")
        
        # Wait for page to load
        time.sleep(5)
        
        print(f"Page title: {driver.title}")
        print(f"Current URL: {driver.current_url}")
        
        # Look for rating information
        try:
            # Try to find rating elements
            rating_elements = driver.find_elements(By.CSS_SELECTOR, "[class*='rating']")
            print(f"Found {len(rating_elements)} rating elements")
            
            # Look for text containing rating patterns
            page_text = driver.page_source
            
            # Common rating patterns
            import re
            rating_patterns = [
                r'BB[B]?[+-]?',
                r'B[+-]?',
                r'A{1,3}[+-]?',
                r'Rating[:\s]+([A-Z]+[+-]?)',
                r'Corporate[:\s]+([A-Z]+[+-]?)'
            ]
            
            print("\nSearching for ratings in page content...")
            for pattern in rating_patterns:
                matches = re.findall(pattern, page_text, re.IGNORECASE)
                if matches:
                    print(f"Pattern '{pattern}' found: {matches}")
            
            # Look for specific Ford rating info
            if "BBB" in page_text or "BB" in page_text:
                print("\nFound potential rating information in page")
                
                # Extract relevant sections
                soup = BeautifulSoup(page_text, 'html.parser')
                
                # Look for rating tables or sections
                tables = soup.find_all('table')
                print(f"Found {len(tables)} tables")
                
                # Look for divs with rating info
                rating_divs = soup.find_all('div', text=re.compile(r'BB[B]?[+-]?', re.IGNORECASE))
                print(f"Found {len(rating_divs)} divs with rating patterns")
                
                # Print first 1000 chars of relevant sections
                relevant_text = ""
                for text in soup.stripped_strings:
                    if any(rating in text.upper() for rating in ['BBB', 'BB-', 'BB+', 'RATING']):
                        relevant_text += text + " "
                        if len(relevant_text) > 500:
                            break
                
                if relevant_text:
                    print(f"\nRelevant text found: {relevant_text[:500]}...")
                
            else:
                print("No obvious rating information found")
                print(f"Page content length: {len(page_text)} characters")
                print(f"Sample content: {page_text[:500]}...")
        
        except Exception as e:
            print(f"Error extracting rating info: {e}")
        
        driver.quit()
        
    except Exception as e:
        print(f"Error accessing page: {e}")

if __name__ == "__main__":
    extract_ford_rating()