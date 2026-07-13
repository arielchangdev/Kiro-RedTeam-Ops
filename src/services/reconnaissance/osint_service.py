"""
OSINT (Open Source Intelligence) service for gathering public information.
"""
import requests
import json
import logging
import re
from typing import Dict, Any, List, Optional
from datetime import datetime
from urllib.parse import urlparse, urljoin
import time
import hashlib
from bs4 import BeautifulSoup
import concurrent.futures


class OSINTService:
    """
    Service for performing OSINT operations and gathering public information.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Rate limiting
        self.request_delay = 1  # seconds between requests
        self.last_request_time = 0
        
        # Common sensitive patterns
        self.sensitive_patterns = {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'phone': r'(\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})',
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'credit_card': r'\b(?:\d{4}[-\s]?){3}\d{4}\b',
            'api_key': r'(?i)(api[_-]?key|apikey|access[_-]?token|secret[_-]?key)["\']?\s*[:=]\s*["\']?([a-zA-Z0-9_-]{20,})',
            'aws_key': r'AKIA[0-9A-Z]{16}',
            'private_key': r'-----BEGIN (RSA |EC |DSA )?PRIVATE KEY-----',
            'password': r'(?i)(password|passwd|pwd)["\']?\s*[:=]\s*["\']?([^\s"\']{6,})',
            'database_url': r'(?i)(database_url|db_url|connection_string)["\']?\s*[:=]\s*["\']?([^\s"\']+)',
            'jwt_token': r'eyJ[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*\.[A-Za-z0-9_-]*'
        }
    
    def gather_domain_intelligence(self, domain: str) -> Dict[str, Any]:
        """
        Gather comprehensive OSINT for a domain.
        
        Args:
            domain: Target domain
            
        Returns:
            Dictionary containing OSINT findings
        """
        intelligence = {
            'domain': domain,
            'timestamp': datetime.now().isoformat(),
            'web_presence': {},
            'social_media': {},
            'code_repositories': {},
            'leaked_credentials': {},
            'sensitive_exposures': {},
            'company_information': {},
            'employee_information': {},
            'technology_stack': {},
            'security_headers': {},
            'certificate_info': {},
            'subdomain_takeover': {},
            'metadata_leaks': {}
        }
        
        try:
            # Web presence analysis
            intelligence['web_presence'] = self._analyze_web_presence(domain)
            
            # Social media presence
            intelligence['social_media'] = self._search_social_media(domain)
            
            # Code repositories
            intelligence['code_repositories'] = self._search_code_repositories(domain)
            
            # Search for leaked credentials
            intelligence['leaked_credentials'] = self._search_leaked_credentials(domain)
            
            # Sensitive information exposure
            intelligence['sensitive_exposures'] = self._detect_sensitive_exposures(domain)
            
            # Company information
            intelligence['company_information'] = self._gather_company_info(domain)
            
            # Employee information
            intelligence['employee_information'] = self._gather_employee_info(domain)
            
            # Technology stack analysis
            intelligence['technology_stack'] = self._analyze_technology_stack(domain)
            
            # Security headers analysis
            intelligence['security_headers'] = self._analyze_security_headers(domain)
            
            # Certificate transparency
            intelligence['certificate_info'] = self._analyze_certificate_transparency(domain)
            
            # Subdomain takeover possibilities
            intelligence['subdomain_takeover'] = self._check_subdomain_takeover(domain)
            
            # Metadata leaks
            intelligence['metadata_leaks'] = self._check_metadata_leaks(domain)
            
        except Exception as e:
            self.logger.error(f"OSINT gathering failed for {domain}: {e}")
            intelligence['error'] = str(e)
        
        return intelligence
    
    def search_leaked_data(self, query: str, search_type: str = 'email') -> List[Dict[str, Any]]:
        """
        Search for leaked data using various sources.
        
        Args:
            query: Search query (email, domain, etc.)
            search_type: Type of search (email, domain, username)
            
        Returns:
            List of leaked data findings
        """
        findings = []
        
        try:
            # Simulate breach database searches
            # In real implementation, integrate with HaveIBeenPwned API, etc.
            simulated_findings = self._simulate_breach_search(query, search_type)
            findings.extend(simulated_findings)
            
            # Search paste sites
            paste_findings = self._search_paste_sites(query)
            findings.extend(paste_findings)
            
            # Search code repositories for exposed credentials
            code_findings = self._search_exposed_credentials(query)
            findings.extend(code_findings)
            
        except Exception as e:
            self.logger.error(f"Leaked data search failed for {query}: {e}")
        
        return findings
    
    def analyze_social_footprint(self, target: str) -> Dict[str, Any]:
        """
        Analyze social media footprint for a target.
        
        Args:
            target: Target (person, company, domain)
            
        Returns:
            Social media analysis results
        """
        footprint = {
            'target': target,
            'platforms': {},
            'profiles_found': [],
            'posts_analyzed': [],
            'connections': [],
            'sentiment_analysis': {},
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Search major social platforms
            platforms = ['linkedin', 'twitter', 'facebook', 'instagram', 'github']
            
            for platform in platforms:
                platform_results = self._search_social_platform(target, platform)
                footprint['platforms'][platform] = platform_results
                
                if platform_results.get('profiles'):
                    footprint['profiles_found'].extend(platform_results['profiles'])
            
            # Analyze posts and content
            footprint['posts_analyzed'] = self._analyze_social_posts(target)
            
            # Map connections and relationships
            footprint['connections'] = self._map_social_connections(target)
            
            # Sentiment analysis
            footprint['sentiment_analysis'] = self._analyze_sentiment(target)
            
        except Exception as e:
            self.logger.error(f"Social footprint analysis failed for {target}: {e}")
            footprint['error'] = str(e)
        
        return footprint
    
    def detect_data_leaks(self, domain: str) -> List[Dict[str, Any]]:
        """
        Detect potential data leaks for a domain.
        
        Args:
            domain: Target domain
            
        Returns:
            List of detected data leaks
        """
        leaks = []
        
        try:
            # Check for exposed directories
            directory_leaks = self._check_exposed_directories(domain)
            leaks.extend(directory_leaks)
            
            # Check for configuration file leaks
            config_leaks = self._check_configuration_leaks(domain)
            leaks.extend(config_leaks)
            
            # Check for backup file leaks
            backup_leaks = self._check_backup_file_leaks(domain)
            leaks.extend(backup_leaks)
            
            # Check for database dumps
            db_leaks = self._check_database_leaks(domain)
            leaks.extend(db_leaks)
            
            # Check for source code leaks
            source_leaks = self._check_source_code_leaks(domain)
            leaks.extend(source_leaks)
            
            # Check for API documentation leaks
            api_leaks = self._check_api_documentation_leaks(domain)
            leaks.extend(api_leaks)
            
        except Exception as e:
            self.logger.error(f"Data leak detection failed for {domain}: {e}")
        
        return leaks
    
    def _rate_limit(self):
        """Implement rate limiting for requests."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.request_delay:
            time.sleep(self.request_delay - time_since_last)
        
        self.last_request_time = time.time()
    
    def _make_request(self, url: str, **kwargs) -> Optional[requests.Response]:
        """Make a rate-limited HTTP request."""
        try:
            self._rate_limit()
            response = self.session.get(url, timeout=10, **kwargs)
            return response
        except Exception as e:
            self.logger.debug(f"Request failed for {url}: {e}")
            return None
    
    def _analyze_web_presence(self, domain: str) -> Dict[str, Any]:
        """Analyze web presence of domain."""
        presence = {
            'main_site': {},
            'subdomains': [],
            'technologies': [],
            'cms_detection': {},
            'robots_txt': {},
            'sitemap': {},
            'wayback_machine': {}
        }
        
        try:
            # Analyze main website
            main_url = f"https://{domain}"
            response = self._make_request(main_url)
            
            if response and response.status_code == 200:
                presence['main_site'] = {
                    'status': 'active',
                    'title': self._extract_title(response.text),
                    'description': self._extract_description(response.text),
                    'technologies': self._detect_technologies(response),
                    'forms': self._extract_forms(response.text),
                    'external_links': self._extract_external_links(response.text, domain)
                }
            
            # Check robots.txt
            robots_response = self._make_request(f"https://{domain}/robots.txt")
            if robots_response and robots_response.status_code == 200:
                presence['robots_txt'] = self._analyze_robots_txt(robots_response.text)
            
            # Check sitemap
            sitemap_response = self._make_request(f"https://{domain}/sitemap.xml")
            if sitemap_response and sitemap_response.status_code == 200:
                presence['sitemap'] = self._analyze_sitemap(sitemap_response.text)
            
            # Wayback Machine analysis (simulated)
            presence['wayback_machine'] = self._analyze_wayback_machine(domain)
            
        except Exception as e:
            self.logger.debug(f"Web presence analysis failed: {e}")
        
        return presence
    
    def _search_social_media(self, domain: str) -> Dict[str, Any]:
        """Search for social media presence."""
        social_media = {
            'linkedin': self._search_linkedin(domain),
            'twitter': self._search_twitter(domain),
            'facebook': self._search_facebook(domain),
            'instagram': self._search_instagram(domain),
            'youtube': self._search_youtube(domain)
        }
        
        return social_media
    
    def _search_code_repositories(self, domain: str) -> Dict[str, Any]:
        """Search for code repositories."""
        repositories = {
            'github': self._search_github(domain),
            'gitlab': self._search_gitlab(domain),
            'bitbucket': self._search_bitbucket(domain),
            'exposed_repos': []
        }
        
        return repositories
    
    def _search_leaked_credentials(self, domain: str) -> Dict[str, Any]:
        """Search for leaked credentials."""
        # Simulated breach database search
        return {
            'breaches_found': [],
            'paste_sites': [],
            'credential_dumps': [],
            'note': 'This is a simulated search. In production, integrate with actual breach databases.'
        }
    
    def _detect_sensitive_exposures(self, domain: str) -> Dict[str, Any]:
        """Detect sensitive information exposures."""
        exposures = {
            'exposed_files': [],
            'sensitive_directories': [],
            'configuration_leaks': [],
            'api_keys_found': [],
            'database_credentials': []
        }
        
        try:
            # Check common sensitive files
            sensitive_files = [
                '.env', '.git/config', 'config.php', 'wp-config.php',
                'database.yml', 'secrets.json', 'credentials.json',
                'id_rsa', 'id_dsa', 'private.key'
            ]
            
            for file_path in sensitive_files:
                url = f"https://{domain}/{file_path}"
                response = self._make_request(url)
                
                if response and response.status_code == 200:
                    content = response.text
                    
                    # Check for sensitive patterns
                    for pattern_name, pattern in self.sensitive_patterns.items():
                        matches = re.findall(pattern, content)
                        if matches:
                            exposures['exposed_files'].append({
                                'file': file_path,
                                'type': pattern_name,
                                'matches': len(matches),
                                'url': url
                            })
            
        except Exception as e:
            self.logger.debug(f"Sensitive exposure detection failed: {e}")
        
        return exposures
    
    def _gather_company_info(self, domain: str) -> Dict[str, Any]:
        """Gather company information."""
        company_info = {
            'whois_data': {},
            'business_registration': {},
            'financial_info': {},
            'news_mentions': [],
            'press_releases': []
        }
        
        # Simulated company information gathering
        company_name = domain.split('.')[0].replace('-', ' ').title()
        
        company_info['estimated_info'] = {
            'company_name': company_name,
            'industry': 'Technology',  # This would be determined through analysis
            'size': 'Unknown',
            'founded': 'Unknown'
        }
        
        return company_info
    
    def _gather_employee_info(self, domain: str) -> Dict[str, Any]:
        """Gather employee information."""
        employee_info = {
            'linkedin_employees': [],
            'email_patterns': [],
            'key_personnel': [],
            'organizational_chart': {},
            'contact_information': []
        }
        
        # This would involve LinkedIn scraping and other OSINT techniques
        # For now, return simulated data
        
        return employee_info
    
    def _analyze_technology_stack(self, domain: str) -> Dict[str, Any]:
        """Analyze technology stack."""
        tech_stack = {
            'web_server': 'Unknown',
            'programming_languages': [],
            'frameworks': [],
            'databases': [],
            'cdn': [],
            'analytics': [],
            'third_party_services': []
        }
        
        try:
            response = self._make_request(f"https://{domain}")
            if response:
                tech_stack.update(self._detect_technologies(response))
        except Exception as e:
            self.logger.debug(f"Technology stack analysis failed: {e}")
        
        return tech_stack
    
    def _analyze_security_headers(self, domain: str) -> Dict[str, Any]:
        """Analyze security headers."""
        security_headers = {
            'headers_present': {},
            'missing_headers': [],
            'security_score': 0,
            'recommendations': []
        }
        
        try:
            response = self._make_request(f"https://{domain}")
            if response:
                headers = response.headers
                
                # Check for important security headers
                security_header_checks = {
                    'Strict-Transport-Security': 'HSTS not implemented',
                    'Content-Security-Policy': 'CSP not implemented',
                    'X-Frame-Options': 'Clickjacking protection missing',
                    'X-Content-Type-Options': 'MIME type sniffing protection missing',
                    'Referrer-Policy': 'Referrer policy not set',
                    'Permissions-Policy': 'Permissions policy not set'
                }
                
                for header, warning in security_header_checks.items():
                    if header in headers:
                        security_headers['headers_present'][header] = headers[header]
                        security_headers['security_score'] += 1
                    else:
                        security_headers['missing_headers'].append(header)
                        security_headers['recommendations'].append(warning)
                
                # Calculate security score (out of 6)
                security_headers['security_score'] = (security_headers['security_score'] / 6) * 100
                
        except Exception as e:
            self.logger.debug(f"Security headers analysis failed: {e}")
        
        return security_headers
    
    def _analyze_certificate_transparency(self, domain: str) -> Dict[str, Any]:
        """Analyze certificate transparency logs."""
        cert_info = {
            'certificates_found': [],
            'subdomains_discovered': [],
            'certificate_authorities': [],
            'expired_certificates': []
        }
        
        # This would integrate with CT log APIs like crt.sh
        # For now, return simulated data
        
        return cert_info
    
    def _check_subdomain_takeover(self, domain: str) -> Dict[str, Any]:
        """Check for subdomain takeover possibilities."""
        takeover_check = {
            'vulnerable_subdomains': [],
            'dangling_cnames': [],
            'service_providers': [],
            'risk_level': 'low'
        }
        
        # This would involve checking DNS records and service responses
        # For now, return empty results
        
        return takeover_check
    
    def _check_metadata_leaks(self, domain: str) -> Dict[str, Any]:
        """Check for metadata leaks in documents."""
        metadata_leaks = {
            'documents_found': [],
            'metadata_extracted': [],
            'sensitive_info': [],
            'software_versions': []
        }
        
        # This would involve finding and analyzing PDF, Office docs, etc.
        # For now, return empty results
        
        return metadata_leaks
    
    def _simulate_breach_search(self, query: str, search_type: str) -> List[Dict[str, Any]]:
        """Simulate breach database search."""
        # In real implementation, integrate with HaveIBeenPwned, etc.
        return []
    
    def _search_paste_sites(self, query: str) -> List[Dict[str, Any]]:
        """Search paste sites for leaked information."""
        # In real implementation, search Pastebin, GitHub Gists, etc.
        return []
    
    def _search_exposed_credentials(self, query: str) -> List[Dict[str, Any]]:
        """Search for exposed credentials in code repositories."""
        # In real implementation, use GitHub API, GitLab API, etc.
        return []
    
    def _search_social_platform(self, target: str, platform: str) -> Dict[str, Any]:
        """Search specific social media platform."""
        # Simulated social media search
        return {
            'platform': platform,
            'profiles': [],
            'posts': [],
            'connections': []
        }
    
    def _analyze_social_posts(self, target: str) -> List[Dict[str, Any]]:
        """Analyze social media posts."""
        return []
    
    def _map_social_connections(self, target: str) -> List[Dict[str, Any]]:
        """Map social media connections."""
        return []
    
    def _analyze_sentiment(self, target: str) -> Dict[str, Any]:
        """Analyze sentiment of social media mentions."""
        return {
            'positive': 0,
            'negative': 0,
            'neutral': 0,
            'overall_sentiment': 'neutral'
        }
    
    def _check_exposed_directories(self, domain: str) -> List[Dict[str, Any]]:
        """Check for exposed directories."""
        exposed = []
        
        common_dirs = [
            '.git', '.svn', 'admin', 'backup', 'config', 'database',
            'logs', 'temp', 'uploads', 'files', 'documents'
        ]
        
        for directory in common_dirs:
            url = f"https://{domain}/{directory}/"
            response = self._make_request(url)
            
            if response and response.status_code == 200:
                if 'Index of' in response.text or 'Directory listing' in response.text:
                    exposed.append({
                        'type': 'exposed_directory',
                        'path': directory,
                        'url': url,
                        'risk': 'high' if directory in ['.git', 'admin', 'config'] else 'medium'
                    })
        
        return exposed
    
    def _check_configuration_leaks(self, domain: str) -> List[Dict[str, Any]]:
        """Check for configuration file leaks."""
        leaks = []
        
        config_files = [
            '.env', 'config.php', 'wp-config.php', 'database.yml',
            'settings.py', 'app.config', 'web.config'
        ]
        
        for config_file in config_files:
            url = f"https://{domain}/{config_file}"
            response = self._make_request(url)
            
            if response and response.status_code == 200:
                # Check for sensitive patterns in config files
                content = response.text
                sensitive_found = []
                
                for pattern_name, pattern in self.sensitive_patterns.items():
                    if re.search(pattern, content):
                        sensitive_found.append(pattern_name)
                
                if sensitive_found:
                    leaks.append({
                        'type': 'configuration_leak',
                        'file': config_file,
                        'url': url,
                        'sensitive_data': sensitive_found,
                        'risk': 'critical'
                    })
        
        return leaks
    
    def _check_backup_file_leaks(self, domain: str) -> List[Dict[str, Any]]:
        """Check for backup file leaks."""
        leaks = []
        
        backup_extensions = ['.bak', '.backup', '.old', '.orig', '.tmp', '.zip', '.tar.gz']
        common_files = ['index', 'config', 'database', 'backup', 'site']
        
        for file_name in common_files:
            for ext in backup_extensions:
                url = f"https://{domain}/{file_name}{ext}"
                response = self._make_request(url)
                
                if response and response.status_code == 200:
                    leaks.append({
                        'type': 'backup_file_leak',
                        'file': f"{file_name}{ext}",
                        'url': url,
                        'size': len(response.content),
                        'risk': 'high'
                    })
        
        return leaks
    
    def _check_database_leaks(self, domain: str) -> List[Dict[str, Any]]:
        """Check for database dump leaks."""
        leaks = []
        
        db_files = [
            'database.sql', 'backup.sql', 'dump.sql', 'db.sql',
            'users.sql', 'data.sql', 'mysql.sql', 'postgres.sql'
        ]
        
        for db_file in db_files:
            url = f"https://{domain}/{db_file}"
            response = self._make_request(url)
            
            if response and response.status_code == 200:
                content = response.text
                
                # Check for SQL patterns
                if re.search(r'(CREATE TABLE|INSERT INTO|DROP TABLE)', content, re.IGNORECASE):
                    leaks.append({
                        'type': 'database_leak',
                        'file': db_file,
                        'url': url,
                        'size': len(response.content),
                        'risk': 'critical'
                    })
        
        return leaks
    
    def _check_source_code_leaks(self, domain: str) -> List[Dict[str, Any]]:
        """Check for source code leaks."""
        leaks = []
        
        # Check for .git directory exposure
        git_url = f"https://{domain}/.git/config"
        response = self._make_request(git_url)
        
        if response and response.status_code == 200:
            leaks.append({
                'type': 'git_repository_leak',
                'path': '.git',
                'url': f"https://{domain}/.git/",
                'risk': 'critical',
                'description': 'Git repository exposed'
            })
        
        return leaks
    
    def _check_api_documentation_leaks(self, domain: str) -> List[Dict[str, Any]]:
        """Check for API documentation leaks."""
        leaks = []
        
        api_paths = [
            'api/docs', 'api/swagger', 'swagger-ui', 'docs',
            'api-docs', 'documentation', 'graphql'
        ]
        
        for api_path in api_paths:
            url = f"https://{domain}/{api_path}"
            response = self._make_request(url)
            
            if response and response.status_code == 200:
                content = response.text.lower()
                
                if any(keyword in content for keyword in ['swagger', 'api', 'endpoint', 'graphql']):
                    leaks.append({
                        'type': 'api_documentation_leak',
                        'path': api_path,
                        'url': url,
                        'risk': 'medium',
                        'description': 'API documentation exposed'
                    })
        
        return leaks
    
    def _extract_title(self, html: str) -> str:
        """Extract title from HTML."""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            title_tag = soup.find('title')
            return title_tag.text.strip() if title_tag else 'No title found'
        except:
            return 'Error extracting title'
    
    def _extract_description(self, html: str) -> str:
        """Extract description from HTML."""
        try:
            soup = BeautifulSoup(html, 'html.parser')
            desc_tag = soup.find('meta', attrs={'name': 'description'})
            return desc_tag.get('content', '').strip() if desc_tag else 'No description found'
        except:
            return 'Error extracting description'
    
    def _detect_technologies(self, response: requests.Response) -> Dict[str, Any]:
        """Detect technologies from HTTP response."""
        technologies = {
            'web_server': 'Unknown',
            'programming_languages': [],
            'frameworks': [],
            'cms': 'Unknown'
        }
        
        try:
            headers = response.headers
            content = response.text.lower()
            
            # Web server detection
            if 'server' in headers:
                technologies['web_server'] = headers['server']
            
            # Framework detection
            if 'django' in content:
                technologies['frameworks'].append('Django')
            if 'rails' in content:
                technologies['frameworks'].append('Ruby on Rails')
            if 'laravel' in content:
                technologies['frameworks'].append('Laravel')
            if 'react' in content:
                technologies['frameworks'].append('React')
            if 'angular' in content:
                technologies['frameworks'].append('Angular')
            
            # CMS detection
            if 'wp-content' in content or 'wordpress' in content:
                technologies['cms'] = 'WordPress'
            elif 'drupal' in content:
                technologies['cms'] = 'Drupal'
            elif 'joomla' in content:
                technologies['cms'] = 'Joomla'
            
        except Exception as e:
            self.logger.debug(f"Technology detection failed: {e}")
        
        return technologies
    
    def _extract_forms(self, html: str) -> List[Dict[str, Any]]:
        """Extract forms from HTML."""
        forms = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            form_tags = soup.find_all('form')
            
            for form in form_tags:
                form_data = {
                    'action': form.get('action', ''),
                    'method': form.get('method', 'GET').upper(),
                    'inputs': []
                }
                
                inputs = form.find_all(['input', 'textarea', 'select'])
                for input_tag in inputs:
                    input_data = {
                        'type': input_tag.get('type', 'text'),
                        'name': input_tag.get('name', ''),
                        'required': input_tag.has_attr('required')
                    }
                    form_data['inputs'].append(input_data)
                
                forms.append(form_data)
                
        except Exception as e:
            self.logger.debug(f"Form extraction failed: {e}")
        
        return forms
    
    def _extract_external_links(self, html: str, domain: str) -> List[str]:
        """Extract external links from HTML."""
        external_links = []
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            links = soup.find_all('a', href=True)
            
            for link in links:
                href = link['href']
                if href.startswith('http') and domain not in href:
                    external_links.append(href)
                    
        except Exception as e:
            self.logger.debug(f"External link extraction failed: {e}")
        
        return list(set(external_links))  # Remove duplicates
    
    def _analyze_robots_txt(self, robots_content: str) -> Dict[str, Any]:
        """Analyze robots.txt content."""
        analysis = {
            'disallowed_paths': [],
            'allowed_paths': [],
            'sitemaps': [],
            'crawl_delay': None,
            'interesting_paths': []
        }
        
        try:
            lines = robots_content.split('\n')
            
            for line in lines:
                line = line.strip()
                
                if line.startswith('Disallow:'):
                    path = line.split(':', 1)[1].strip()
                    analysis['disallowed_paths'].append(path)
                    
                    # Check for interesting paths
                    if any(keyword in path.lower() for keyword in ['admin', 'private', 'secret', 'config']):
                        analysis['interesting_paths'].append(path)
                
                elif line.startswith('Allow:'):
                    path = line.split(':', 1)[1].strip()
                    analysis['allowed_paths'].append(path)
                
                elif line.startswith('Sitemap:'):
                    sitemap = line.split(':', 1)[1].strip()
                    analysis['sitemaps'].append(sitemap)
                
                elif line.startswith('Crawl-delay:'):
                    delay = line.split(':', 1)[1].strip()
                    analysis['crawl_delay'] = delay
                    
        except Exception as e:
            self.logger.debug(f"Robots.txt analysis failed: {e}")
        
        return analysis
    
    def _analyze_sitemap(self, sitemap_content: str) -> Dict[str, Any]:
        """Analyze sitemap content."""
        analysis = {
            'urls_found': [],
            'total_urls': 0,
            'last_modified': None,
            'interesting_urls': []
        }
        
        try:
            # Simple XML parsing for URLs
            url_pattern = r'<loc>(.*?)</loc>'
            urls = re.findall(url_pattern, sitemap_content)
            
            analysis['urls_found'] = urls[:50]  # Limit to first 50
            analysis['total_urls'] = len(urls)
            
            # Find interesting URLs
            for url in urls:
                if any(keyword in url.lower() for keyword in ['admin', 'login', 'api', 'private']):
                    analysis['interesting_urls'].append(url)
                    
        except Exception as e:
            self.logger.debug(f"Sitemap analysis failed: {e}")
        
        return analysis
    
    def _analyze_wayback_machine(self, domain: str) -> Dict[str, Any]:
        """Analyze Wayback Machine data."""
        # Simulated Wayback Machine analysis
        return {
            'snapshots_found': 0,
            'first_snapshot': None,
            'last_snapshot': None,
            'interesting_snapshots': [],
            'note': 'Wayback Machine integration not implemented in this simulation'
        }
    
    def _search_linkedin(self, domain: str) -> Dict[str, Any]:
        """Search LinkedIn for company information."""
        return {
            'company_page': None,
            'employees_found': 0,
            'key_personnel': [],
            'note': 'LinkedIn integration not implemented in this simulation'
        }
    
    def _search_twitter(self, domain: str) -> Dict[str, Any]:
        """Search Twitter for mentions."""
        return {
            'official_account': None,
            'mentions': 0,
            'recent_tweets': [],
            'note': 'Twitter integration not implemented in this simulation'
        }
    
    def _search_facebook(self, domain: str) -> Dict[str, Any]:
        """Search Facebook for company presence."""
        return {
            'company_page': None,
            'posts': [],
            'note': 'Facebook integration not implemented in this simulation'
        }
    
    def _search_instagram(self, domain: str) -> Dict[str, Any]:
        """Search Instagram for company presence."""
        return {
            'account': None,
            'posts': 0,
            'note': 'Instagram integration not implemented in this simulation'
        }
    
    def _search_youtube(self, domain: str) -> Dict[str, Any]:
        """Search YouTube for company content."""
        return {
            'channel': None,
            'videos': 0,
            'note': 'YouTube integration not implemented in this simulation'
        }
    
    def _search_github(self, domain: str) -> Dict[str, Any]:
        """Search GitHub for repositories."""
        return {
            'organization': None,
            'repositories': [],
            'exposed_secrets': [],
            'note': 'GitHub integration not implemented in this simulation'
        }
    
    def _search_gitlab(self, domain: str) -> Dict[str, Any]:
        """Search GitLab for repositories."""
        return {
            'organization': None,
            'repositories': [],
            'note': 'GitLab integration not implemented in this simulation'
        }
    
    def _search_bitbucket(self, domain: str) -> Dict[str, Any]:
        """Search Bitbucket for repositories."""
        return {
            'organization': None,
            'repositories': [],
            'note': 'Bitbucket integration not implemented in this simulation'
        }