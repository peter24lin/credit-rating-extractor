#!/usr/bin/env python3
"""
Extract Ford's current Fitch rating from the page
"""

import sys
import time
import re
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
from bs4 import BeautifulSoup

def extract_ford_current_rating():
    """Extract Ford's current rating from Fitch page"""
    
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    try:
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        print("Accessing Ford's Fitch rating page...")
        driver.get("https://www.fitchratings.com/entity/ford-motor-company-80088995")
        time.sleep(5)
        
        page_content = driver.page_source
        soup = BeautifulSoup(page_content, 'html.parser')
        
        # Extract text content
        text_content = soup.get_text()
        
        # Look for current rating patterns
        current_rating_patterns = [
            r'Current.*?Rating.*?([A-Z]{1,3}[+-]?)',
            r'Rating.*?([A-Z]{1,3}[+-]?).*?Outlook',
            r'Long[- ]?term.*?([A-Z]{1,3}[+-]?)',
            r'Corporate.*?([A-Z]{1,3}[+-]?)',
            r'Issuer.*?Default.*?Rating.*?([A-Z]{1,3}[+-]?)'
        ]
        
        print("\n=== FORD MOTOR COMPANY FITCH RATING EXTRACTION ===\n")
        
        # Look for recent/current rating mentions
        lines = text_content.split('\n')
        for i, line in enumerate(lines):
            line = line.strip()
            if any(keyword in line.upper() for keyword in ['CURRENT', 'RATING', 'OUTLOOK', 'IDR', 'LONG-TERM']):
                if any(rating in line.upper() for rating in ['BBB', 'BB', 'AA', 'A']):
                    print(f"Line {i}: {line}")
        
        print("\n=== RATING PATTERN SEARCH ===\n")
        
        for pattern in current_rating_patterns:
            matches = re.findall(pattern, text_content, re.IGNORECASE | re.MULTILINE)
            if matches:
                print(f"Pattern '{pattern}' found ratings: {set(matches)}")
        
        # Look for specific Ford rating sections
        print("\n=== FORD SPECIFIC RATING SECTIONS ===\n")
        
        # Find sections with Ford and rating information
        ford_sections = []
        words = text_content.split()
        for i, word in enumerate(words):
            if 'ford' in word.lower() or 'motor' in word.lower():
                # Get context around Ford mentions
                start = max(0, i-10)
                end = min(len(words), i+10)
                context = ' '.join(words[start:end])
                
                # Check if this context contains ratings
                if any(rating in context.upper() for rating in ['BBB-', 'BBB', 'BB+', 'BB', 'BB-']):
                    ford_sections.append(context)
        
        # Print unique Ford rating contexts
        unique_sections = list(set(ford_sections))
        for i, section in enumerate(unique_sections[:5]):  # Top 5 most relevant
            print(f"Ford context {i+1}: {section}")
        
        # Extract likely current rating
        print("\n=== MOST LIKELY CURRENT RATING ===\n")
        
        # Look for the most frequent meaningful ratings
        rating_counts = {}
        all_matches = re.findall(r'\b(BBB[+-]?|BB[+-]?|A{1,3}[+-]?)\b', text_content, re.IGNORECASE)
        
        for match in all_matches:
            rating = match.upper()
            if rating in ['BBB-', 'BBB', 'BBB+', 'BB-', 'BB', 'BB+']:
                rating_counts[rating] = rating_counts.get(rating, 0) + 1
        
        print("Rating frequency analysis:")
        for rating, count in sorted(rating_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  {rating}: {count} occurrences")
        
        if rating_counts:
            most_common = max(rating_counts.items(), key=lambda x: x[1])
            print(f"\nMost frequent rating: {most_common[0]} ({most_common[1]} occurrences)")
            
            # Look for outlook information
            outlook_patterns = [
                r'Outlook.*?(Stable|Positive|Negative|Watch)',
                r'(Stable|Positive|Negative).*?Outlook'
            ]
            
            outlook_found = None
            for pattern in outlook_patterns:
                outlook_matches = re.findall(pattern, text_content, re.IGNORECASE)
                if outlook_matches:
                    outlook_found = outlook_matches[0] if isinstance(outlook_matches[0], str) else outlook_matches[0][0]
                    break
            
            print(f"\n🎯 EXTRACTED FORD FITCH RATING:")
            print(f"   Rating: {most_common[0]}")
            print(f"   Outlook: {outlook_found.capitalize() if outlook_found else 'Not specified'}")
            print(f"   Date: {time.strftime('%Y-%m-%d')}")
            
            return {
                'rating': most_common[0],
                'outlook': outlook_found.capitalize() if outlook_found else None,
                'date': time.strftime('%Y-%m-%d'),
                'source': 'Fitch Ratings',
                'url': 'https://www.fitchratings.com/entity/ford-motor-company-80088995'
            }
        
        driver.quit()
        
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    result = extract_ford_current_rating()
    if result:
        print(f"\n✅ SUCCESS: Ford Motor Company rating extracted successfully!")
    else:
        print(f"\n❌ FAILED: Could not extract Ford's rating")