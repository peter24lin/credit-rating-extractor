# Financial Intelligence System

A unified system for collecting comprehensive financial intelligence on public companies, including credit ratings and SEC filings.

## Overview

This system combines credit rating extraction and financial document collection into a single, integrated platform. It can gather:

- **Credit Ratings**: Extract ratings from Fitch (with S&P and Moody's support planned)
- **SEC Filings**: Automatically fetch 10-K, 10-Q, and 8-K reports from SEC EDGAR
- **Investor Relations**: Collect earnings releases and fixed income presentations
- **Unified Reports**: Generate comprehensive analysis reports in multiple formats

## Quick Start

### Basic Usage

```bash
# Process a company by ticker
python main.py F

# Process by company name
python main.py "Ford Motor Company"

# Custom processing options
python main.py F --no-ratings --no-download --format csv
```

### Example Output

For Ford Motor Company (F), the system will create:

```
outputs/FORD_MOTOR_CO_F/
├── reports/
│   ├── executive_summary.md
│   └── comprehensive_report.json
├── ratings/
│   └── ratings_summary.json
├── documents/
│   ├── documents_metadata.json
│   └── downloads/
│       ├── 10K_2025-02-06.html
│       ├── 10Q_2025-07-31.html
│       └── ...
```

## Project Structure

```
financial_intelligence_system/
├── main.py                 # Main orchestrator script
├── config/
│   ├── settings.py         # Unified configuration
│   └── requirements.txt    # Python dependencies
├── modules/
│   ├── ratings/
│   │   └── fitch_extractor.py
│   ├── documents/
│   │   ├── sec_fetcher.py
│   │   └── ir_scraper.py
│   └── common/
│       ├── company_resolver.py
│       └── utils.py
├── outputs/                # All generated outputs
│   └── [COMPANY_NAME]/
│       ├── reports/
│       ├── ratings/
│       └── documents/
└── README.md
```

## Installation

### Prerequisites

- Python 3.8+
- Chrome browser (for Selenium)
- Internet connection

### Setup

1. **Install Dependencies**:
   ```bash
   pip install -r config/requirements.txt
   ```

2. **Optional: Configure API Keys**:
   ```bash
   export GOOGLE_SEARCH_API_KEY="your_key_here"
   export GOOGLE_SEARCH_ENGINE_ID="your_engine_id"
   ```

## Usage Guide

### Command Line Options

```bash
python main.py <COMPANY> [OPTIONS]

Arguments:
  COMPANY                   Company ticker symbol or name (e.g., 'F' or 'Ford Motor Company')

Options:
  --no-ratings             Skip credit rating extraction
  --no-sec                 Skip SEC filings collection
  --no-earnings            Skip earnings documents
  --no-fi                  Skip fixed income presentations
  --no-download            Skip document downloads (metadata only)
  --format FORMAT          Output format: json, csv, pdf, html (default: json)
  --help                   Show help message
```

### Programming Interface

```python
from main import FinancialIntelligenceSystem

# Initialize system
fis = FinancialIntelligenceSystem()

# Process a company
result = fis.process_company(
    "F",                    # Company identifier
    include_ratings=True,   # Extract credit ratings
    include_sec=True,       # Fetch SEC filings
    include_earnings=True,  # Get earnings docs
    include_fi=True,        # Get fixed income docs
    download_docs=True,     # Download actual files
    output_format="json"    # Output format
)

print(f"Found {result['documents_analysis']['summary']['total_documents']} documents")
```

## Output Structure

### Executive Summary
- **File**: `reports/executive_summary.md`
- **Content**: Human-readable summary with key highlights
- **Format**: Markdown

### Comprehensive Report
- **File**: `reports/comprehensive_report.json`
- **Content**: Complete structured data including all findings
- **Format**: JSON

### Ratings Analysis
- **File**: `ratings/ratings_summary.json`
- **Content**: Credit ratings from all agencies
- **Fields**: Rating, outlook, date, history

### Documents Metadata
- **File**: `documents/documents_metadata.json`
- **Content**: Metadata for all discovered documents
- **Fields**: Title, URL, date, type, source

## Features

### Credit Rating Extraction
- **Fitch Ratings**: Automated extraction using web scraping
- **Data Points**: Current rating, outlook, rating history
- **Future Support**: S&P Global, Moody's (planned)

### SEC Filings Collection
- **Document Types**: 10-K (annual), 10-Q (quarterly), 8-K (current)
- **Data Source**: SEC EDGAR API
- **Rate Limiting**: Compliant with SEC requirements (10 req/sec)

### Investor Relations Scraping
- **Target Documents**: Earnings releases, fixed income presentations
- **Method**: Intelligent website crawling with keyword matching
- **Formats**: PDF, HTML, Word documents

### Company Resolution
- **Input Flexibility**: Accept ticker symbols or company names
- **Data Source**: SEC company tickers database
- **Validation**: Automatic CIK lookup and verification

## Configuration

### Settings File: `config/settings.py`

Key configuration options:

```python
# API Rate Limits
SEC_EDGAR_RATE_LIMIT = 10  # requests per second

# Download Settings
MAX_FILE_SIZE_MB = 50
DOWNLOAD_TIMEOUT = 30
MAX_RETRIES = 3

# Processing Options
QUARTERS_TO_FETCH = 2      # earnings/presentations
PARALLEL_PROCESSING = True
MAX_WORKERS = 4

# Rating Agencies
RATING_AGENCIES = {
    "fitch": {"enabled": True},
    "sp": {"enabled": False},      # Future
    "moodys": {"enabled": False}   # Future
}
```

### Environment Variables

Optional API keys for enhanced functionality:

```bash
# Google Search API (for enhanced rating search)
export GOOGLE_SEARCH_API_KEY="your_key"
export GOOGLE_SEARCH_ENGINE_ID="your_engine_id"
```

## Testing

### Test with Ford Motor Company

```bash
python test_ford.py
```

Expected output:
- Company resolved: FORD MOTOR CO (F) - CIK: 37996
- Documents found: ~9 SEC filings
- Output directory: `outputs/FORD_MOTOR_CO_F/`

### Verify Installation

```bash
python main.py F --no-download
```

This will test all components without downloading large files.

## Troubleshooting

### Common Issues

1. **ChromeDriver Issues**:
   ```bash
   # Update Chrome and chromedriver
   pip install --upgrade selenium webdriver-manager
   ```

2. **SEC API Rate Limiting**:
   - System automatically handles rate limits
   - Increase delays in `config/settings.py` if needed

3. **Company Not Found**:
   - Try full company name instead of ticker
   - Check SEC EDGAR database for official name

4. **Missing Dependencies**:
   ```bash
   pip install -r config/requirements.txt
   ```

### Debug Mode

Enable verbose logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Development

### Adding New Rating Agencies

1. Create extractor in `modules/ratings/`
2. Add configuration to `RATING_AGENCIES` in settings
3. Register in main orchestrator

### Extending Document Types

1. Add patterns to `DOCUMENT_KEYWORDS` in settings
2. Update IR scraper logic
3. Add to output processing

## License

This project is for educational and research purposes. Please respect rate limits and terms of service for all data sources.

## Support

For issues or questions:
1. Check this README for troubleshooting
2. Review configuration in `config/settings.py`
3. Test with known working examples (Ford Motor Company)