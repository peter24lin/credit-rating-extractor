"""
Unified Configuration for Financial Intelligence System
"""

import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent
MODULES_DIR = BASE_DIR / "modules"
OUTPUTS_DIR = BASE_DIR / "outputs" 
DOWNLOADS_DIR = BASE_DIR / "outputs" / "documents"  # Legacy compatibility
CONFIG_DIR = BASE_DIR / "config"

# User agent for all web requests
USER_AGENT = "Financial Intelligence System (research@company.com)"

# API Keys and Credentials (load from environment)
GOOGLE_SEARCH_API_KEY = os.getenv('GOOGLE_SEARCH_API_KEY')
GOOGLE_SEARCH_ENGINE_ID = os.getenv('GOOGLE_SEARCH_ENGINE_ID')

# AWS Bedrock Configuration
AWS_REGION = os.getenv('AWS_REGION', 'us-east-2')
BEDROCK_MODEL_ID = os.getenv('BEDROCK_MODEL_ID', 'global.anthropic.claude-sonnet-4-20250514-v1:0')

# SEC EDGAR API settings
SEC_EDGAR_BASE_URL = "https://data.sec.gov"
SEC_EDGAR_RATE_LIMIT = 10  # requests per second

# Document download settings
MAX_FILE_SIZE_MB = 50
DOWNLOAD_TIMEOUT = 30
MAX_RETRIES = 3
RETRY_DELAY = 1  # seconds

# Selenium settings
SELENIUM_HEADLESS = True
SELENIUM_TIMEOUT = 10

# Rating agencies configuration
RATING_AGENCIES = {
    "fitch": {
        "enabled": True,
        "base_url": "https://www.fitchratings.com",
        "search_queries": [
            '"{company}" site:fitchratings.com',
            '"{company}" credit rating fitch',
            '"{ticker}" fitch rating'
        ]
    },
    "sp": {
        "enabled": False,  # Future implementation
        "base_url": "https://www.spglobal.com",
    },
    "moodys": {
        "enabled": False,  # Future implementation
        "base_url": "https://www.moodys.com",
    }
}

# Document types configuration
DOCUMENT_TYPES = {
    "sec_filings": {
        "10K": "Annual Report",
        "10Q": "Quarterly Report", 
        "8K": "Current Report"
    },
    "earnings": "Earnings Press Release",
    "fixed_income": "Fixed Income Presentation"
}

# SEC form types mapping
SEC_FORM_TYPES = {
    "10K": ["10-K", "10-K/A"],
    "10Q": ["10-Q", "10-Q/A"],
    "8K": ["8-K", "8-K/A"]
}

# Investor relations URL patterns
IR_URL_PATTERNS = [
    "/investors",
    "/investor-relations", 
    "/ir",
    "/investor",
    "/investorrelations"
]

# Document identification keywords
DOCUMENT_KEYWORDS = {
    "earnings": [
        "earnings", "results", "quarterly results", "annual results",
        "financial results", "press release", "announcement"
    ],
    "fixed_income": [
        "fixed income", "debt", "bonds", "credit", "financing",
        "debt investor", "bond investor", "credit presentation"
    ]
}

# Output configuration
OUTPUT_FORMATS = ["json", "csv", "pdf", "html"]
DEFAULT_OUTPUT_FORMAT = "json"

# Report generation settings
REPORT_TEMPLATES = {
    "executive_summary": "executive_summary.md",
    "detailed_report": "detailed_report.html",
    "data_export": "data_export.json"
}

# Processing settings
QUARTERS_TO_FETCH = 2  # last 2 quarters for earnings/presentations
PARALLEL_PROCESSING = True
MAX_WORKERS = 4

# Logging configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Create output directories
OUTPUTS_DIR.mkdir(exist_ok=True)
(OUTPUTS_DIR / "ratings").mkdir(exist_ok=True)
(OUTPUTS_DIR / "documents").mkdir(exist_ok=True)
(OUTPUTS_DIR / "reports").mkdir(exist_ok=True)