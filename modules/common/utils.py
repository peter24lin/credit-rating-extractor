"""
Shared utilities for the Financial Intelligence System
"""

import re
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

# Import unified config
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import LOG_LEVEL, LOG_FORMAT, OUTPUTS_DIR


def setup_logging(module_name: str) -> logging.Logger:
    """Setup standardized logging for modules."""
    logger = logging.getLogger(module_name)
    logger.setLevel(getattr(logging, LOG_LEVEL))
    
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(LOG_FORMAT)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe filesystem storage."""
    # Remove or replace problematic characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    filename = re.sub(r'\s+', '_', filename)
    filename = filename.strip('._')
    
    # Limit length
    if len(filename) > 200:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:200-len(ext)-1] + ('.' + ext if ext else '')
    
    return filename


def create_company_directory(company_name: str, ticker: str = None, base_dir: Path = None) -> Path:
    """Create standardized company directory structure."""
    if not base_dir:
        base_dir = OUTPUTS_DIR
    
    # Create directory name
    dir_name = sanitize_filename(company_name)
    if ticker:
        dir_name = f"{dir_name}_{ticker.upper()}"
    
    company_dir = base_dir / dir_name
    company_dir.mkdir(parents=True, exist_ok=True)
    
    # Create subdirectories
    (company_dir / "ratings").mkdir(exist_ok=True)
    (company_dir / "documents").mkdir(exist_ok=True)
    (company_dir / "reports").mkdir(exist_ok=True)
    
    return company_dir


def save_json_data(data: Dict[str, Any], filepath: Union[str, Path], pretty: bool = True) -> bool:
    """Save data to JSON file with error handling."""
    try:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w') as f:
            if pretty:
                json.dump(data, f, indent=2, default=str)
            else:
                json.dump(data, f, default=str)
        
        return True
    except Exception as e:
        print(f"Error saving JSON to {filepath}: {e}")
        return False


def load_json_data(filepath: Union[str, Path]) -> Optional[Dict[str, Any]]:
    """Load data from JSON file with error handling."""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading JSON from {filepath}: {e}")
        return None


def extract_ticker_from_text(text: str) -> Optional[str]:
    """Extract stock ticker from text."""
    # Common ticker patterns
    patterns = [
        r'\b([A-Z]{1,5})\b(?:\s*:|\s*\()',  # AAPL: or AAPL (
        r'\(([A-Z]{1,5})\)',                 # (AAPL)
        r'ticker[:\s]+([A-Z]{1,5})',        # ticker: AAPL
        r'symbol[:\s]+([A-Z]{1,5})',        # symbol: AAPL
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            if len(match) >= 1 and len(match) <= 5 and match.isalpha():
                return match.upper()
    
    return None


def normalize_company_name(name: str) -> str:
    """Normalize company name for consistent processing."""
    if not name:
        return ""
    
    name = name.strip()
    
    # Remove common suffixes
    suffixes = [
        r'\s+INC\.?$', r'\s+CORP\.?$', r'\s+CORPORATION$', r'\s+LTD\.?$',
        r'\s+LLC$', r'\s+LP$', r'\s+CO\.?$', r'\s+COMPANY$',
        r'\s+LIMITED$', r'\s+GROUP$', r'\s+HOLDINGS?$'
    ]
    
    for suffix in suffixes:
        name = re.sub(suffix, '', name, flags=re.IGNORECASE)
    
    # Clean up extra whitespace
    name = re.sub(r'\s+', ' ', name).strip()
    
    return name


def calculate_confidence_score(factors: Dict[str, Union[bool, float]]) -> float:
    """Calculate confidence score based on various factors."""
    score = 0.0
    max_score = 0.0
    
    weights = {
        'exact_match': 1.0,
        'partial_match': 0.7,
        'source_reliability': 0.8,
        'data_freshness': 0.6,
        'multiple_sources': 0.5,
    }
    
    for factor, weight in weights.items():
        max_score += weight
        
        if factor in factors:
            value = factors[factor]
            if isinstance(value, bool):
                score += weight if value else 0
            elif isinstance(value, (int, float)):
                score += weight * min(1.0, max(0.0, value))
    
    return min(1.0, score / max_score) if max_score > 0 else 0.0


def format_currency(amount: Union[int, float], currency: str = "USD") -> str:
    """Format currency amounts consistently."""
    if amount is None:
        return "N/A"
    
    if abs(amount) >= 1e9:
        return f"{currency} {amount/1e9:.1f}B"
    elif abs(amount) >= 1e6:
        return f"{currency} {amount/1e6:.1f}M"
    elif abs(amount) >= 1e3:
        return f"{currency} {amount/1e3:.1f}K"
    else:
        return f"{currency} {amount:.2f}"


def format_date(date_obj: Union[datetime, str], format_str: str = "%Y-%m-%d") -> str:
    """Format dates consistently."""
    if isinstance(date_obj, str):
        try:
            date_obj = datetime.fromisoformat(date_obj.replace('Z', '+00:00'))
        except:
            return date_obj
    
    if isinstance(date_obj, datetime):
        return date_obj.strftime(format_str)
    
    return str(date_obj)


def merge_company_data(*data_sources: Dict[str, Any]) -> Dict[str, Any]:
    """Merge company data from multiple sources with conflict resolution."""
    merged = {}
    
    # Priority order for data sources (first = highest priority)
    priority_keys = ['company_name', 'ticker', 'cik', 'official_name']
    
    for data in data_sources:
        if not isinstance(data, dict):
            continue
            
        for key, value in data.items():
            if value is None or value == "":
                continue
                
            if key not in merged:
                merged[key] = value
            else:
                # Handle conflicts - prefer more specific/recent data
                if key in priority_keys:
                    # Keep the first non-empty value for priority keys
                    continue
                elif key.endswith('_date') and isinstance(value, (str, datetime)):
                    # Prefer more recent dates
                    try:
                        new_date = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
                        old_date = datetime.fromisoformat(str(merged[key]).replace('Z', '+00:00'))
                        if new_date > old_date:
                            merged[key] = value
                    except:
                        pass
                elif isinstance(value, (list, dict)) and isinstance(merged[key], type(value)):
                    # Merge lists and dicts
                    if isinstance(value, list):
                        merged[key] = list(set(merged[key] + value))
                    else:
                        merged[key].update(value)
    
    return merged


def validate_rating(rating: str) -> bool:
    """Validate if a string is a valid credit rating."""
    if not rating or not isinstance(rating, str):
        return False
    
    # Common rating patterns
    valid_patterns = [
        r'^[A-D]{1,3}[\+\-]?$',  # AAA, BBB+, C-, etc.
        r'^[A-D]{1,3}[\+\-]?\s*/\s*[A-Za-z\s]+$',  # AAA/Stable
    ]
    
    for pattern in valid_patterns:
        if re.match(pattern, rating.strip(), re.IGNORECASE):
            return True
    
    return False


class DataProcessor:
    """Base class for data processing operations."""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = setup_logging(f"processor.{name}")
        self.stats = {
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'skipped': 0
        }
    
    def log_success(self, message: str):
        """Log successful operation."""
        self.stats['successful'] += 1
        self.logger.info(f"✓ {message}")
    
    def log_error(self, message: str, error: Exception = None):
        """Log error operation."""
        self.stats['failed'] += 1
        error_msg = f"✗ {message}"
        if error:
            error_msg += f" - {str(error)}"
        self.logger.error(error_msg)
    
    def log_skip(self, message: str):
        """Log skipped operation."""
        self.stats['skipped'] += 1
        self.logger.info(f"⊝ {message}")
    
    def get_summary(self) -> Dict[str, Any]:
        """Get processing summary."""
        total = sum(self.stats.values())
        return {
            'name': self.name,
            'total_operations': total,
            'stats': self.stats.copy(),
            'success_rate': self.stats['successful'] / total if total > 0 else 0
        }