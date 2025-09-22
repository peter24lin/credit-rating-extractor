"""
Document Manager Module
Handles downloading, organizing, and storing financial documents.
"""

import os
import re
import json
import hashlib
import requests
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from urllib.parse import urlparse, unquote

from config.settings import (
    DOWNLOADS_DIR, MAX_FILE_SIZE_MB, DOWNLOAD_TIMEOUT, 
    MAX_RETRIES, RETRY_DELAY, USER_AGENT
)


class DocumentManager:
    """Manages downloading and organizing financial documents."""
    
    def __init__(self, base_dir: str = None):
        self.base_dir = Path(base_dir) if base_dir else DOWNLOADS_DIR
        self.base_dir.mkdir(exist_ok=True)
        
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': USER_AGENT})
        
        # Track download statistics
        self.stats = {
            'downloaded': 0,
            'failed': 0,
            'skipped': 0
        }
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for safe filesystem storage."""
        # Remove or replace problematic characters
        filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
        filename = re.sub(r'\s+', '_', filename)
        filename = filename.strip('._')
        
        # Limit length
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200-len(ext)] + ext
        
        return filename
    
    def _extract_filename_from_url(self, url: str) -> str:
        """Extract filename from URL."""
        parsed = urlparse(url)
        path = unquote(parsed.path)
        
        # Get filename from path
        filename = os.path.basename(path)
        
        # If no filename in path, create one from the last part of path
        if not filename or '.' not in filename:
            path_parts = [part for part in path.split('/') if part]
            if path_parts:
                filename = path_parts[-1] + '.pdf'  # Default to PDF
            else:
                filename = 'document.pdf'
        
        return self._sanitize_filename(filename)
    
    def _generate_filename(self, doc_info: Dict[str, Any], company_name: str) -> str:
        """Generate a structured filename for a document."""
        doc_type = doc_info.get('type', 'document')
        doc_title = doc_info.get('title', '')
        doc_date = doc_info.get('date')
        original_url = doc_info.get('url', '')
        
        # Extract original extension from URL
        original_filename = self._extract_filename_from_url(original_url)
        _, ext = os.path.splitext(original_filename)
        if not ext:
            ext = '.pdf'  # Default extension
        
        # Create base filename components
        company_clean = self._sanitize_filename(company_name)
        type_clean = self._sanitize_filename(doc_type)
        
        # Add date if available
        date_str = ""
        if doc_date:
            date_str = doc_date.strftime("%Y%m%d")
        
        # Create descriptive name from title
        title_clean = ""
        if doc_title:
            title_clean = self._sanitize_filename(doc_title)
            # Limit title length
            if len(title_clean) > 100:
                title_clean = title_clean[:100]
        
        # Construct filename
        parts = [company_clean, type_clean]
        if date_str:
            parts.append(date_str)
        if title_clean:
            parts.append(title_clean)
        
        filename = "_".join(parts) + ext
        
        # Ensure uniqueness by adding hash if necessary
        if len(filename) > 255:
            # Truncate and add hash
            hash_part = hashlib.md5(original_url.encode()).hexdigest()[:8]
            max_base_len = 255 - len(ext) - len(hash_part) - 1
            base_name = "_".join(parts)[:max_base_len]
            filename = f"{base_name}_{hash_part}{ext}"
        
        return filename
    
    def _get_file_size(self, url: str) -> Optional[int]:
        """Get file size without downloading."""
        try:
            response = self.session.head(url, timeout=10)
            if 'content-length' in response.headers:
                return int(response.headers['content-length'])
        except:
            pass
        return None
    
    def _download_file(self, url: str, filepath: Path) -> bool:
        """Download file with retries and error handling."""
        # Check file size before downloading
        file_size = self._get_file_size(url)
        max_size_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
        
        if file_size and file_size > max_size_bytes:
            print(f"File too large: {file_size / (1024*1024):.1f}MB > {MAX_FILE_SIZE_MB}MB")
            return False
        
        # Attempt download with retries
        for attempt in range(MAX_RETRIES):
            try:
                print(f"Downloading {url} (attempt {attempt + 1}/{MAX_RETRIES})")
                
                response = self.session.get(url, timeout=DOWNLOAD_TIMEOUT, stream=True)
                response.raise_for_status()
                
                # Create directory if it doesn't exist
                filepath.parent.mkdir(parents=True, exist_ok=True)
                
                # Download with progress tracking
                total_size = 0
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            total_size += len(chunk)
                            
                            # Check size limit during download
                            if total_size > max_size_bytes:
                                print(f"File too large during download: {total_size / (1024*1024):.1f}MB")
                                filepath.unlink()  # Remove partial file
                                return False
                
                print(f"Downloaded {filepath.name} ({total_size / 1024:.1f}KB)")
                return True
                
            except Exception as e:
                print(f"Download attempt {attempt + 1} failed: {e}")
                if filepath.exists():
                    filepath.unlink()  # Remove partial file
                
                if attempt < MAX_RETRIES - 1:
                    import time
                    time.sleep(RETRY_DELAY * (2 ** attempt))  # Exponential backoff
        
        return False
    
    def create_company_directory(self, company_name: str, ticker: str = None, cik: str = None) -> Path:
        """Create and return company-specific directory."""
        # Create directory name
        dir_name = self._sanitize_filename(company_name)
        if ticker:
            dir_name = f"{dir_name}_{ticker.upper()}"
        
        company_dir = self.base_dir / dir_name
        company_dir.mkdir(exist_ok=True)
        
        # Create metadata file
        metadata = {
            'company_name': company_name,
            'ticker': ticker,
            'cik': cik,
            'created': datetime.now().isoformat(),
            'downloads': []
        }
        
        metadata_file = company_dir / 'metadata.json'
        if not metadata_file.exists():
            with open(metadata_file, 'w') as f:
                json.dump(metadata, f, indent=2)
        
        return company_dir
    
    def download_document(self, doc_info: Dict[str, Any], company_dir: Path, company_name: str) -> Optional[Dict[str, Any]]:
        """
        Download a single document.
        
        Args:
            doc_info: Document information dict with 'url', 'title', 'type', etc.
            company_dir: Directory to save the document
            company_name: Company name for filename generation
            
        Returns:
            Download result dict or None if failed
        """
        url = doc_info.get('url')
        if not url:
            print("No URL provided for document")
            self.stats['failed'] += 1
            return None
        
        # Generate filename
        filename = self._generate_filename(doc_info, company_name)
        filepath = company_dir / filename
        
        # Check if file already exists
        if filepath.exists():
            print(f"File already exists: {filename}")
            self.stats['skipped'] += 1
            return {
                'status': 'skipped',
                'filepath': str(filepath),
                'filename': filename,
                'doc_info': doc_info,
                'size': filepath.stat().st_size
            }
        
        # Download the file
        success = self._download_file(url, filepath)
        
        if success:
            self.stats['downloaded'] += 1
            result = {
                'status': 'downloaded',
                'filepath': str(filepath),
                'filename': filename,
                'doc_info': doc_info,
                'size': filepath.stat().st_size,
                'downloaded_at': datetime.now().isoformat()
            }
        else:
            self.stats['failed'] += 1
            result = {
                'status': 'failed',
                'filepath': str(filepath),
                'filename': filename,
                'doc_info': doc_info,
                'error': 'Download failed'
            }
        
        return result
    
    def download_documents(self, documents: List[Dict[str, Any]], company_name: str, 
                          ticker: str = None, cik: str = None) -> Dict[str, Any]:
        """
        Download multiple documents for a company.
        
        Args:
            documents: List of document info dicts
            company_name: Company name
            ticker: Ticker symbol
            cik: CIK number
            
        Returns:
            Summary of download results
        """
        # Reset stats
        self.stats = {'downloaded': 0, 'failed': 0, 'skipped': 0}
        
        # Create company directory
        company_dir = self.create_company_directory(company_name, ticker, cik)
        
        # Download each document
        results = []
        for doc_info in documents:
            result = self.download_document(doc_info, company_dir, company_name)
            if result:
                results.append(result)
        
        # Update metadata
        self._update_metadata(company_dir, results)
        
        # Generate summary
        summary = {
            'company_name': company_name,
            'ticker': ticker,
            'cik': cik,
            'company_dir': str(company_dir),
            'total_documents': len(documents),
            'stats': self.stats.copy(),
            'results': results,
            'summary_generated': datetime.now().isoformat()
        }
        
        # Save summary
        summary_file = company_dir / 'download_summary.json'
        with open(summary_file, 'w') as f:
            json.dump(summary, f, indent=2, default=str)
        
        return summary
    
    def _update_metadata(self, company_dir: Path, results: List[Dict[str, Any]]):
        """Update company metadata with download results."""
        metadata_file = company_dir / 'metadata.json'
        
        try:
            with open(metadata_file, 'r') as f:
                metadata = json.load(f)
        except:
            metadata = {'downloads': []}
        
        # Add new downloads
        for result in results:
            if result['status'] == 'downloaded':
                metadata['downloads'].append({
                    'filename': result['filename'],
                    'doc_type': result['doc_info'].get('type'),
                    'title': result['doc_info'].get('title'),
                    'url': result['doc_info'].get('url'),
                    'date': result['doc_info'].get('date'),
                    'downloaded_at': result.get('downloaded_at'),
                    'size': result.get('size')
                })
        
        metadata['last_updated'] = datetime.now().isoformat()
        
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2, default=str)
    
    def get_download_summary(self) -> Dict[str, Any]:
        """Get summary of all downloads."""
        summary = {
            'total_companies': 0,
            'total_documents': 0,
            'total_size_mb': 0,
            'companies': []
        }
        
        for company_dir in self.base_dir.iterdir():
            if company_dir.is_dir():
                metadata_file = company_dir / 'metadata.json'
                if metadata_file.exists():
                    try:
                        with open(metadata_file, 'r') as f:
                            metadata = json.load(f)
                        
                        company_summary = {
                            'name': metadata.get('company_name'),
                            'ticker': metadata.get('ticker'),
                            'document_count': len(metadata.get('downloads', [])),
                            'directory': str(company_dir)
                        }
                        
                        summary['companies'].append(company_summary)
                        summary['total_companies'] += 1
                        summary['total_documents'] += company_summary['document_count']
                        
                    except:
                        pass
        
        return summary


def main():
    """Test the document manager."""
    manager = DocumentManager()
    
    # Test document info
    test_docs = [
        {
            'title': 'Q3 2024 Earnings Results',
            'url': 'https://example.com/earnings_q3_2024.pdf',
            'date': datetime(2024, 10, 15),
            'type': 'earnings'
        }
    ]
    
    print("Testing Document Manager")
    
    # Test directory creation
    company_dir = manager.create_company_directory("Test Company", "TEST", "123456")
    print(f"Created directory: {company_dir}")
    
    # Test filename generation
    filename = manager._generate_filename(test_docs[0], "Test Company")
    print(f"Generated filename: {filename}")
    
    # Get summary
    summary = manager.get_download_summary()
    print(f"Download summary: {json.dumps(summary, indent=2)}")


if __name__ == "__main__":
    main()