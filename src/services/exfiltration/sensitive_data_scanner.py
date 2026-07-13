"""
Sensitive Data Scanner Service

This service implements file system scanning and content analysis to identify
sensitive data and confidential files. It provides algorithms for detecting
various types of sensitive information without actually exfiltrating data.

Requirements addressed:
- 5.1: Search for sensitive data and confidential files
- 5.3: Record accessible data types and quantities
"""

import os
import re
import mimetypes
import hashlib
from typing import Dict, List, Set, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import logging
from enum import Enum


class SensitiveDataType(Enum):
    """Types of sensitive data that can be detected."""
    CREDIT_CARD = "credit_card"
    SSN = "ssn"  # Social Security Number
    EMAIL = "email"
    PHONE = "phone"
    PASSWORD = "password"
    API_KEY = "api_key"
    PRIVATE_KEY = "private_key"
    DATABASE_CONNECTION = "database_connection"
    FINANCIAL_DATA = "financial_data"
    PERSONAL_ID = "personal_id"
    MEDICAL_RECORD = "medical_record"
    CONFIDENTIAL_DOCUMENT = "confidential_document"


@dataclass
class SensitiveDataMatch:
    """Represents a match of sensitive data."""
    data_type: SensitiveDataType
    file_path: str
    line_number: int
    column_start: int
    column_end: int
    matched_text: str
    confidence: float  # 0.0 to 1.0
    context: str  # Surrounding text for context
    file_size: int
    file_modified: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "data_type": self.data_type.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "column_start": self.column_start,
            "column_end": self.column_end,
            "matched_text": self.matched_text[:50] + "..." if len(self.matched_text) > 50 else self.matched_text,
            "confidence": self.confidence,
            "context": self.context,
            "file_size": self.file_size,
            "file_modified": self.file_modified.isoformat()
        }


@dataclass
class ScanResult:
    """Results from sensitive data scanning."""
    scan_id: str
    target_path: str
    start_time: datetime
    end_time: Optional[datetime] = None
    files_scanned: int = 0
    files_with_sensitive_data: int = 0
    total_matches: int = 0
    matches: List[SensitiveDataMatch] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    scan_statistics: Dict[str, Any] = field(default_factory=dict)
    
    def add_match(self, match: SensitiveDataMatch) -> None:
        """Add a sensitive data match to results."""
        self.matches.append(match)
        self.total_matches += 1
    
    def get_matches_by_type(self) -> Dict[SensitiveDataType, List[SensitiveDataMatch]]:
        """Group matches by data type."""
        grouped = {}
        for match in self.matches:
            if match.data_type not in grouped:
                grouped[match.data_type] = []
            grouped[match.data_type].append(match)
        return grouped
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics."""
        matches_by_type = self.get_matches_by_type()
        return {
            "scan_id": self.scan_id,
            "target_path": self.target_path,
            "duration_seconds": (self.end_time - self.start_time).total_seconds() if self.end_time else 0,
            "files_scanned": self.files_scanned,
            "files_with_sensitive_data": self.files_with_sensitive_data,
            "total_matches": self.total_matches,
            "matches_by_type": {
                data_type.value: len(matches) 
                for data_type, matches in matches_by_type.items()
            },
            "error_count": len(self.errors)
        }


class SensitiveDataScanner:
    """
    Service for scanning file systems and identifying sensitive data.
    
    This scanner uses pattern matching and heuristics to identify various
    types of sensitive information in files without actually reading or
    exfiltrating the data.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._patterns = self._initialize_patterns()
        self._file_extensions = self._initialize_file_extensions()
        self._max_file_size = 100 * 1024 * 1024  # 100MB limit
        self._max_line_length = 10000  # Maximum line length to process
        
    def _initialize_patterns(self) -> Dict[SensitiveDataType, List[Tuple[re.Pattern, float]]]:
        """Initialize regex patterns for detecting sensitive data."""
        patterns = {
            SensitiveDataType.CREDIT_CARD: [
                # Visa, MasterCard, American Express, Discover
                (re.compile(r'\b4[0-9]{12}(?:[0-9]{3})?\b'), 0.9),
                (re.compile(r'\b5[1-5][0-9]{14}\b'), 0.9),
                (re.compile(r'\b3[47][0-9]{13}\b'), 0.9),
                (re.compile(r'\b6(?:011|5[0-9]{2})[0-9]{12}\b'), 0.9),
                # Generic credit card pattern
                (re.compile(r'\b[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}[-\s]?[0-9]{4}\b'), 0.7),
            ],
            
            SensitiveDataType.SSN: [
                # US Social Security Number
                (re.compile(r'\b[0-9]{3}-[0-9]{2}-[0-9]{4}\b'), 0.9),
                (re.compile(r'\b[0-9]{9}\b'), 0.6),  # Lower confidence for 9 digits
            ],
            
            SensitiveDataType.EMAIL: [
                (re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'), 0.9),
            ],
            
            SensitiveDataType.PHONE: [
                # Various phone number formats
                (re.compile(r'\b\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b'), 0.8),
                (re.compile(r'\b[0-9]{3}-[0-9]{3}-[0-9]{4}\b'), 0.9),
                (re.compile(r'\b\([0-9]{3}\)\s?[0-9]{3}-[0-9]{4}\b'), 0.9),
            ],
            
            SensitiveDataType.PASSWORD: [
                (re.compile(r'password\s*[:=]\s*["\']?([^"\'\s]+)["\']?', re.IGNORECASE), 0.8),
                (re.compile(r'pwd\s*[:=]\s*["\']?([^"\'\s]+)["\']?', re.IGNORECASE), 0.8),
                (re.compile(r'passwd\s*[:=]\s*["\']?([^"\'\s]+)["\']?', re.IGNORECASE), 0.8),
            ],
            
            SensitiveDataType.API_KEY: [
                (re.compile(r'api[_-]?key["\s]*[:=]["\s]*[A-Za-z0-9_-]{8,}', re.IGNORECASE), 0.9),
                (re.compile(r'secret[_-]?key["\s]*[:=]["\s]*[A-Za-z0-9_-]{8,}', re.IGNORECASE), 0.9),
                (re.compile(r'access[_-]?token["\s]*[:=]["\s]*[A-Za-z0-9_-]{8,}', re.IGNORECASE), 0.9),
                (re.compile(r'"api_key"\s*:\s*"[^"]+"', re.IGNORECASE), 0.9),
            ],
            
            SensitiveDataType.PRIVATE_KEY: [
                (re.compile(r'-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----', re.IGNORECASE), 0.95),
                (re.compile(r'-----BEGIN\s+OPENSSH\s+PRIVATE\s+KEY-----', re.IGNORECASE), 0.95),
                (re.compile(r'private[_-]?key\s*[:=]', re.IGNORECASE), 0.7),
            ],
            
            SensitiveDataType.DATABASE_CONNECTION: [
                (re.compile(r'mongodb://[^"\s]+', re.IGNORECASE), 0.9),
                (re.compile(r'mysql://[^"\s]+', re.IGNORECASE), 0.9),
                (re.compile(r'postgresql://[^"\s]+', re.IGNORECASE), 0.9),
                (re.compile(r'jdbc:[^"\s]+', re.IGNORECASE), 0.9),
                (re.compile(r'connection[_-]?string\s*[:=]', re.IGNORECASE), 0.8),
            ],
            
            SensitiveDataType.FINANCIAL_DATA: [
                (re.compile(r'account[_-]?number\s*[:=]\s*["\']?([0-9-]+)["\']?', re.IGNORECASE), 0.8),
                (re.compile(r'routing[_-]?number\s*[:=]\s*["\']?([0-9]{9})["\']?', re.IGNORECASE), 0.9),
                (re.compile(r'iban\s*[:=]\s*["\']?([A-Z]{2}[0-9]{2}[A-Z0-9]+)["\']?', re.IGNORECASE), 0.9),
            ],
            
            SensitiveDataType.PERSONAL_ID: [
                # Taiwan ID patterns
                (re.compile(r'\b[A-Z][12][0-9]{8}\b'), 0.8),  # Taiwan National ID
                (re.compile(r'id[_-]?number\s*[:=]', re.IGNORECASE), 0.7),
                (re.compile(r'national[_-]?id\s*[:=]', re.IGNORECASE), 0.7),
            ],
        }
        
        return patterns
    
    def _initialize_file_extensions(self) -> Dict[str, float]:
        """Initialize file extensions and their sensitivity scores."""
        return {
            # High sensitivity files
            '.key': 0.9,
            '.pem': 0.9,
            '.p12': 0.9,
            '.pfx': 0.9,
            '.crt': 0.8,
            '.cer': 0.8,
            
            # Configuration files
            '.config': 0.8,
            '.conf': 0.8,
            '.ini': 0.7,
            '.env': 0.9,
            '.properties': 0.7,
            
            # Database files
            '.db': 0.8,
            '.sqlite': 0.8,
            '.mdb': 0.8,
            
            # Document files
            '.doc': 0.6,
            '.docx': 0.6,
            '.pdf': 0.6,
            '.xls': 0.7,
            '.xlsx': 0.7,
            
            # Text files
            '.txt': 0.5,
            '.log': 0.6,
            '.csv': 0.7,
            '.json': 0.7,
            '.xml': 0.6,
            '.yaml': 0.6,
            '.yml': 0.6,
            
            # Source code (may contain secrets)
            '.py': 0.5,
            '.js': 0.5,
            '.java': 0.5,
            '.php': 0.5,
            '.rb': 0.5,
            '.go': 0.5,
            '.cpp': 0.5,
            '.c': 0.5,
            '.h': 0.5,
        }
    
    def scan_directory(self, target_path: str, recursive: bool = True, 
                      max_depth: int = 10) -> ScanResult:
        """
        Scan a directory for sensitive data.
        
        Args:
            target_path: Path to directory to scan
            recursive: Whether to scan subdirectories
            max_depth: Maximum directory depth to scan
            
        Returns:
            ScanResult: Results of the scan
        """
        scan_id = hashlib.md5(f"{target_path}_{datetime.now().isoformat()}".encode()).hexdigest()[:8]
        result = ScanResult(
            scan_id=scan_id,
            target_path=target_path,
            start_time=datetime.now()
        )
        
        try:
            if not os.path.exists(target_path):
                result.errors.append(f"Target path does not exist: {target_path}")
                return result
            
            if not os.path.isdir(target_path):
                result.errors.append(f"Target path is not a directory: {target_path}")
                return result
            
            self.logger.info(f"Starting sensitive data scan of {target_path}")
            
            # Walk through directory structure
            for root, dirs, files in os.walk(target_path):
                # Check depth limit
                current_depth = root.replace(target_path, '').count(os.sep)
                if current_depth >= max_depth:
                    dirs.clear()  # Don't recurse deeper
                    continue
                
                # Skip hidden directories and common non-sensitive directories
                dirs[:] = [d for d in dirs if not d.startswith('.') and 
                          d.lower() not in ['node_modules', '__pycache__', 'venv', 'env']]
                
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        self._scan_file(file_path, result)
                        result.files_scanned += 1
                    except Exception as e:
                        result.errors.append(f"Error scanning {file_path}: {str(e)}")
                        self.logger.warning(f"Error scanning {file_path}: {str(e)}")
                
                if not recursive:
                    break
            
            result.end_time = datetime.now()
            result.scan_statistics = self._calculate_statistics(result)
            
            self.logger.info(f"Scan completed. Found {result.total_matches} matches in "
                           f"{result.files_scanned} files")
            
        except Exception as e:
            result.errors.append(f"Scan failed: {str(e)}")
            result.end_time = datetime.now()
            self.logger.error(f"Scan failed: {str(e)}")
        
        return result
    
    def scan_file(self, file_path: str) -> ScanResult:
        """
        Scan a single file for sensitive data.
        
        Args:
            file_path: Path to file to scan
            
        Returns:
            ScanResult: Results of the scan
        """
        scan_id = hashlib.md5(f"{file_path}_{datetime.now().isoformat()}".encode()).hexdigest()[:8]
        result = ScanResult(
            scan_id=scan_id,
            target_path=file_path,
            start_time=datetime.now()
        )
        
        try:
            self._scan_file(file_path, result)
            result.files_scanned = 1
            result.end_time = datetime.now()
            result.scan_statistics = self._calculate_statistics(result)
            
        except Exception as e:
            result.errors.append(f"Error scanning {file_path}: {str(e)}")
            result.end_time = datetime.now()
            self.logger.error(f"Error scanning {file_path}: {str(e)}")
        
        return result
    
    def _scan_file(self, file_path: str, result: ScanResult) -> None:
        """
        Scan a single file and add matches to result.
        
        Args:
            file_path: Path to file to scan
            result: ScanResult to add matches to
        """
        if not os.path.isfile(file_path):
            return
        
        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size > self._max_file_size:
            result.errors.append(f"File too large, skipping: {file_path} ({file_size} bytes)")
            return
        
        # Get file info
        file_stat = os.stat(file_path)
        file_modified = datetime.fromtimestamp(file_stat.st_mtime)
        
        # Check if file extension suggests sensitive content
        file_ext = Path(file_path).suffix.lower()
        base_confidence = self._file_extensions.get(file_ext, 0.3)
        
        # Skip binary files that are unlikely to contain readable sensitive data
        if self._is_binary_file(file_path):
            # Only scan certain binary files
            if file_ext not in ['.db', '.sqlite', '.mdb', '.key', '.pem', '.p12', '.pfx']:
                return
        
        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                file_has_matches = False
                
                for line_num, line in enumerate(f, 1):
                    # Skip very long lines to avoid performance issues
                    if len(line) > self._max_line_length:
                        continue
                    
                    # Scan line for sensitive data patterns
                    line_matches = self._scan_line(line, line_num, file_path, 
                                                 file_size, file_modified, base_confidence)
                    
                    for match in line_matches:
                        result.add_match(match)
                        file_has_matches = True
                
                if file_has_matches:
                    result.files_with_sensitive_data += 1
                    
        except UnicodeDecodeError:
            # Try with different encoding
            try:
                with open(file_path, 'r', encoding='latin-1', errors='ignore') as f:
                    content = f.read()
                    if len(content) <= self._max_line_length:
                        matches = self._scan_line(content, 1, file_path, 
                                                file_size, file_modified, base_confidence)
                        for match in matches:
                            result.add_match(match)
                        if matches:
                            result.files_with_sensitive_data += 1
            except Exception as e:
                result.errors.append(f"Encoding error reading {file_path}: {str(e)}")
        
        except Exception as e:
            result.errors.append(f"Error reading {file_path}: {str(e)}")
    
    def _scan_line(self, line: str, line_num: int, file_path: str, 
                   file_size: int, file_modified: datetime, 
                   base_confidence: float) -> List[SensitiveDataMatch]:
        """
        Scan a line of text for sensitive data patterns.
        
        Args:
            line: Line of text to scan
            line_num: Line number in file
            file_path: Path to the file
            file_size: Size of the file
            file_modified: File modification time
            base_confidence: Base confidence from file extension
            
        Returns:
            List of SensitiveDataMatch objects
        """
        matches = []
        
        for data_type, patterns in self._patterns.items():
            for pattern, pattern_confidence in patterns:
                for match in pattern.finditer(line):
                    # Calculate final confidence (weighted average)
                    final_confidence = (base_confidence + pattern_confidence) / 2
                    
                    # Get context (surrounding text)
                    start_pos = max(0, match.start() - 20)
                    end_pos = min(len(line), match.end() + 20)
                    context = line[start_pos:end_pos].strip()
                    
                    # Create match object
                    sensitive_match = SensitiveDataMatch(
                        data_type=data_type,
                        file_path=file_path,
                        line_number=line_num,
                        column_start=match.start(),
                        column_end=match.end(),
                        matched_text=match.group(),
                        confidence=final_confidence,
                        context=context,
                        file_size=file_size,
                        file_modified=file_modified
                    )
                    
                    matches.append(sensitive_match)
        
        return matches
    
    def _is_binary_file(self, file_path: str) -> bool:
        """
        Check if file is binary.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if file appears to be binary
        """
        try:
            # Check MIME type first
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type:
                if mime_type.startswith('text/'):
                    return False
                # Allow some specific types that might contain text
                text_mime_types = {
                    'application/json', 'application/xml', 'application/javascript',
                    'application/vnd.ms-excel',  # CSV files
                    'text/csv', 'text/plain'
                }
                if mime_type in text_mime_types:
                    return False
                # Most other application types are binary
                if mime_type.startswith('application/'):
                    return True
            
            # Check file extension for common text files
            file_ext = Path(file_path).suffix.lower()
            text_extensions = {'.txt', '.csv', '.json', '.xml', '.yaml', '.yml', '.conf', '.config', 
                             '.ini', '.log', '.md', '.py', '.js', '.html', '.css', '.sql', '.sh', '.bat'}
            if file_ext in text_extensions:
                return False
            
            # Check first few bytes for null bytes (but be more lenient)
            with open(file_path, 'rb') as f:
                chunk = f.read(1024)
                # Count null bytes - if more than 1% are null, consider it binary
                null_count = chunk.count(b'\x00')
                if len(chunk) > 0 and null_count / len(chunk) > 0.01:
                    return True
            
            return False
            
        except Exception:
            return True  # Assume binary if we can't read it
    
    def _calculate_statistics(self, result: ScanResult) -> Dict[str, Any]:
        """
        Calculate scan statistics.
        
        Args:
            result: ScanResult to calculate statistics for
            
        Returns:
            Dictionary of statistics
        """
        matches_by_type = result.get_matches_by_type()
        
        # Calculate confidence distribution
        confidence_ranges = {
            'high': len([m for m in result.matches if m.confidence >= 0.8]),
            'medium': len([m for m in result.matches if 0.5 <= m.confidence < 0.8]),
            'low': len([m for m in result.matches if m.confidence < 0.5])
        }
        
        # Calculate file type distribution
        file_types = {}
        for match in result.matches:
            ext = Path(match.file_path).suffix.lower() or 'no_extension'
            file_types[ext] = file_types.get(ext, 0) + 1
        
        return {
            'matches_by_type': {
                data_type.value: len(matches) 
                for data_type, matches in matches_by_type.items()
            },
            'confidence_distribution': confidence_ranges,
            'file_type_distribution': file_types,
            'average_confidence': sum(m.confidence for m in result.matches) / len(result.matches) if result.matches else 0,
            'unique_files_with_matches': len(set(m.file_path for m in result.matches)),
            'scan_efficiency': result.files_with_sensitive_data / result.files_scanned if result.files_scanned > 0 else 0
        }
    
    def get_supported_data_types(self) -> List[str]:
        """Get list of supported sensitive data types."""
        return [data_type.value for data_type in SensitiveDataType]
    
    def validate_scan_target(self, target_path: str) -> Tuple[bool, List[str]]:
        """
        Validate that a scan target is appropriate and safe.
        
        Args:
            target_path: Path to validate
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not target_path:
            errors.append("Target path cannot be empty")
            return False, errors
        
        if not os.path.exists(target_path):
            errors.append(f"Target path does not exist: {target_path}")
            return False, errors
        
        # Check for system directories that should not be scanned
        system_paths = ['/proc', '/sys', '/dev', '/boot', 'C:\\Windows', 'C:\\System32']
        normalized_path = os.path.normpath(target_path).lower()
        
        for sys_path in system_paths:
            if normalized_path.startswith(sys_path.lower()):
                errors.append(f"Cannot scan system directory: {target_path}")
                return False, errors
        
        # Check permissions
        if not os.access(target_path, os.R_OK):
            errors.append(f"No read permission for: {target_path}")
            return False, errors
        
        return len(errors) == 0, errors