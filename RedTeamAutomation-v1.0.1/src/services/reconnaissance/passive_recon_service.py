"""
Passive reconnaissance service for DNS queries, WHOIS lookups, and subdomain discovery.
"""
import dns.resolver
import dns.reversename
import whois
import requests
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import socket
import ssl
import concurrent.futures
from urllib.parse import urlparse




class PassiveReconService:
    """
    Service for performing passive reconnaissance operations.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def perform_dns_reconnaissance(self, domain: str) -> Dict[str, Any]:
        """
        Perform comprehensive DNS reconnaissance.
        
        Args:
            domain: Target domain
            
        Returns:
            Dictionary containing DNS information
        """
        dns_info = {
            'domain': domain,
            'records': {},
            'reverse_dns': {},
            'zone_transfer': None,
            'timestamp': datetime.now().isoformat()
        }
        
        # DNS record types to query
        record_types = ['A', 'AAAA', 'MX', 'NS', 'TXT', 'CNAME', 'SOA', 'PTR']
        
        for record_type in record_types:
            try:
                answers = dns.resolver.resolve(domain, record_type)
                dns_info['records'][record_type] = []
                
                for answer in answers:
                    record_data = {
                        'value': str(answer),
                        'ttl': answers.rrset.ttl if hasattr(answers, 'rrset') else None
                    }
                    
                    # Add additional info for specific record types
                    if record_type == 'MX':
                        record_data['priority'] = answer.preference
                        record_data['exchange'] = str(answer.exchange)
                    elif record_type == 'SOA':
                        record_data['mname'] = str(answer.mname)
                        record_data['rname'] = str(answer.rname)
                        record_data['serial'] = answer.serial
                    
                    dns_info['records'][record_type].append(record_data)
                    
            except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, Exception) as e:
                self.logger.debug(f"No {record_type} record found for {domain}: {e}")
                dns_info['records'][record_type] = []
        
        # Perform reverse DNS lookups for A records
        if 'A' in dns_info['records']:
            for a_record in dns_info['records']['A']:
                ip = a_record['value']
                try:
                    reverse_name = dns.reversename.from_address(ip)
                    reverse_dns = str(dns.resolver.resolve(reverse_name, 'PTR')[0])
                    dns_info['reverse_dns'][ip] = reverse_dns
                except Exception as e:
                    self.logger.debug(f"Reverse DNS lookup failed for {ip}: {e}")
        
        # Attempt zone transfer (usually fails but worth trying)
        dns_info['zone_transfer'] = self._attempt_zone_transfer(domain)
        
        return dns_info
    
    def discover_subdomains(self, domain: str) -> List[str]:
        """
        Discover subdomains using passive methods.
        
        Args:
            domain: Target domain
            
        Returns:
            List of discovered subdomains
        """
        subdomains = set()
        
        # Certificate Transparency logs
        ct_subdomains = self._query_certificate_transparency(domain)
        subdomains.update(ct_subdomains)
        
        # DNS brute force with common subdomain names
        common_subdomains = self._brute_force_subdomains(domain)
        subdomains.update(common_subdomains)
        
        # Search engine dorking (simulated)
        search_subdomains = self._search_engine_subdomains(domain)
        subdomains.update(search_subdomains)
        
        # Remove duplicates and sort
        unique_subdomains = sorted(list(subdomains))
        
        self.logger.info(f"Discovered {len(unique_subdomains)} subdomains for {domain}")
        return unique_subdomains
    
    def perform_whois_lookup(self, domain: str) -> Dict[str, Any]:
        """
        Perform WHOIS lookup for domain.
        
        Args:
            domain: Target domain
            
        Returns:
            WHOIS information dictionary
        """
        try:
            whois_data = whois.whois(domain)
            
            # Convert datetime objects to strings for JSON serialization
            whois_info = {}
            for key, value in whois_data.items():
                if isinstance(value, datetime):
                    whois_info[key] = value.isoformat()
                elif isinstance(value, list):
                    whois_info[key] = [str(item) for item in value]
                else:
                    whois_info[key] = str(value) if value else None
            
            return whois_info
            
        except Exception as e:
            self.logger.error(f"WHOIS lookup failed for {domain}: {e}")
            return {'error': str(e)}
    
    def gather_public_information(self, domain: str) -> Dict[str, Any]:
        """
        Gather publicly available information about the domain.
        
        Args:
            domain: Target domain
            
        Returns:
            Public information dictionary
        """
        public_info = {
            'domain': domain,
            'technologies': self._detect_technologies(domain),
            'ssl_certificate': self._analyze_ssl_certificate(domain),
            'email_addresses': self._find_email_addresses(domain),
            'social_media': self._find_social_media(domain),
            'metadata': self._gather_metadata(domain),
            'timestamp': datetime.now().isoformat()
        }
        
        return public_info
    
    def _attempt_zone_transfer(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Attempt DNS zone transfer.
        
        Args:
            domain: Target domain
            
        Returns:
            Zone transfer results or None if failed
        """
        try:
            # Get NS records first
            ns_records = dns.resolver.resolve(domain, 'NS')
            
            for ns in ns_records:
                try:
                    zone = dns.zone.from_xfr(dns.query.xfr(str(ns), domain))
                    if zone:
                        return {
                            'success': True,
                            'nameserver': str(ns),
                            'records_count': len(zone.nodes)
                        }
                except Exception as e:
                    self.logger.debug(f"Zone transfer failed for NS {ns}: {e}")
            
            return {'success': False, 'message': 'Zone transfer not allowed'}
            
        except Exception as e:
            self.logger.debug(f"Zone transfer attempt failed: {e}")
            return None
    
    def _query_certificate_transparency(self, domain: str) -> List[str]:
        """
        Query Certificate Transparency logs for subdomains.
        
        Args:
            domain: Target domain
            
        Returns:
            List of subdomains found in CT logs
        """
        subdomains = []
        
        try:
            # Use crt.sh API
            url = f"https://crt.sh/?q=%.{domain}&output=json"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                certificates = response.json()
                
                for cert in certificates:
                    name_value = cert.get('name_value', '')
                    if name_value:
                        # Split by newlines as multiple domains can be in one field
                        names = name_value.split('\n')
                        for name in names:
                            name = name.strip()
                            if name.endswith(f'.{domain}') or name == domain:
                                subdomains.append(name)
                                
        except Exception as e:
            self.logger.debug(f"Certificate Transparency query failed: {e}")
        
        return list(set(subdomains))
    
    def _brute_force_subdomains(self, domain: str) -> List[str]:
        """
        Brute force common subdomain names.
        
        Args:
            domain: Target domain
            
        Returns:
            List of valid subdomains
        """
        common_subdomains = [
            'www', 'mail', 'ftp', 'admin', 'test', 'dev', 'staging', 'api',
            'blog', 'shop', 'store', 'support', 'help', 'docs', 'portal',
            'secure', 'vpn', 'remote', 'login', 'dashboard', 'panel',
            'cpanel', 'webmail', 'mx', 'ns1', 'ns2', 'dns', 'cdn'
        ]
        
        valid_subdomains = []
        
        def check_subdomain(subdomain):
            full_domain = f"{subdomain}.{domain}"
            try:
                dns.resolver.resolve(full_domain, 'A')
                return full_domain
            except:
                return None
        
        # Use threading for faster checks
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            future_to_subdomain = {
                executor.submit(check_subdomain, sub): sub 
                for sub in common_subdomains
            }
            
            for future in concurrent.futures.as_completed(future_to_subdomain):
                result = future.result()
                if result:
                    valid_subdomains.append(result)
        
        return valid_subdomains
    
    def _search_engine_subdomains(self, domain: str) -> List[str]:
        """
        Simulate search engine dorking for subdomains.
        
        Args:
            domain: Target domain
            
        Returns:
            List of subdomains (simulated)
        """
        # In a real implementation, this would use search engine APIs
        # or web scraping with proper rate limiting and respect for robots.txt
        simulated_subdomains = [
            f'mobile.{domain}',
            f'app.{domain}',
            f'beta.{domain}',
            f'old.{domain}'
        ]
        
        return simulated_subdomains
    
    def _detect_technologies(self, domain: str) -> List[str]:
        """
        Detect technologies used by the domain.
        
        Args:
            domain: Target domain
            
        Returns:
            List of detected technologies
        """
        technologies = []
        
        try:
            url = f"http://{domain}"
            response = self.session.get(url, timeout=10, allow_redirects=True)
            
            # Check headers for technology indicators
            headers = response.headers
            
            if 'Server' in headers:
                technologies.append(f"Server: {headers['Server']}")
            
            if 'X-Powered-By' in headers:
                technologies.append(f"X-Powered-By: {headers['X-Powered-By']}")
            
            # Check content for technology indicators
            content = response.text.lower()
            
            if 'wordpress' in content:
                technologies.append('WordPress')
            if 'drupal' in content:
                technologies.append('Drupal')
            if 'joomla' in content:
                technologies.append('Joomla')
            if 'react' in content:
                technologies.append('React')
            if 'angular' in content:
                technologies.append('Angular')
            if 'vue' in content:
                technologies.append('Vue.js')
                
        except Exception as e:
            self.logger.debug(f"Technology detection failed for {domain}: {e}")
        
        return technologies
    
    def _analyze_ssl_certificate(self, domain: str) -> Dict[str, Any]:
        """
        Analyze SSL certificate information.
        
        Args:
            domain: Target domain
            
        Returns:
            SSL certificate information
        """
        ssl_info = {}
        
        try:
            context = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=10) as sock:
                with context.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()
                    
                    ssl_info = {
                        'subject': dict(cert['subject']),
                        'issuer': dict(cert['issuer']),
                        'version': cert['version'],
                        'serial_number': cert['serialNumber'],
                        'not_before': cert['notBefore'],
                        'not_after': cert['notAfter'],
                        'subject_alt_names': []
                    }
                    
                    # Extract Subject Alternative Names
                    if 'subjectAltName' in cert:
                        ssl_info['subject_alt_names'] = [
                            name[1] for name in cert['subjectAltName']
                        ]
                        
        except Exception as e:
            self.logger.debug(f"SSL certificate analysis failed for {domain}: {e}")
            ssl_info['error'] = str(e)
        
        return ssl_info
    
    def _find_email_addresses(self, domain: str) -> List[str]:
        """
        Find email addresses associated with the domain.
        
        Args:
            domain: Target domain
            
        Returns:
            List of email addresses
        """
        # Simulated email discovery
        # In real implementation, use OSINT tools and APIs
        common_emails = [
            f'info@{domain}',
            f'admin@{domain}',
            f'support@{domain}',
            f'contact@{domain}',
            f'sales@{domain}'
        ]
        
        return common_emails
    
    def _find_social_media(self, domain: str) -> Dict[str, str]:
        """
        Find social media profiles associated with the domain.
        
        Args:
            domain: Target domain
            
        Returns:
            Dictionary of social media profiles
        """
        # Simulated social media discovery
        company_name = domain.split('.')[0]
        
        social_media = {
            'linkedin': f'https://linkedin.com/company/{company_name}',
            'facebook': f'https://facebook.com/{company_name}',
            'twitter': f'https://twitter.com/{company_name}',
            'instagram': f'https://instagram.com/{company_name}'
        }
        
        return social_media
    
    def _gather_metadata(self, domain: str) -> Dict[str, Any]:
        """
        Gather metadata about the domain.
        
        Args:
            domain: Target domain
            
        Returns:
            Metadata dictionary
        """
        metadata = {
            'domain_length': len(domain),
            'subdomain_count': len(domain.split('.')) - 2,
            'tld': domain.split('.')[-1],
            'creation_date': None,
            'last_updated': datetime.now().isoformat()
        }
        
        return metadata