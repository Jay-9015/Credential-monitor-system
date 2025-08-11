import requests
import time
import logging
from config import Config

class HIBPService:
    def __init__(self):
        self.api_key = Config.HIBP_API_KEY
        self.base_url = Config.HIBP_BASE_URL
        self.headers = {
            'hibp-api-key': self.api_key,
            'User-Agent': 'CredentialMonitoringSystem'
        }
    
    def check_email_breaches(self, email):
        """Check if email appears in any breaches"""
        try:
            url = f"{self.base_url}/breachedaccount/{email}"
            response = requests.get(url, headers=self.headers, timeout=30)
            
            # Rate limiting
            time.sleep(1.5)
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                return []  # No breaches found
            elif response.status_code == 429:
                logging.warning("Rate limited by HIBP API")
                time.sleep(60)  # Wait 1 minute
                return self.check_email_breaches(email)
            else:
                logging.error(f"HIBP API error: {response.status_code}")
                return None
                
        except Exception as e:
            logging.error(f"Error checking email breaches: {e}")
            return None
    
    def get_breach_details(self, breach_name):
        """Get detailed information about a specific breach"""
        try:
            url = f"{self.base_url}/breach/{breach_name}"
            response = requests.get(url, headers=self.headers, timeout=30)
            
            time.sleep(1.5)  # Rate limiting
            
            if response.status_code == 200:
                return response.json()
            else:
                logging.error(f"Error fetching breach details: {response.status_code}")
                return None
                
        except Exception as e:
            logging.error(f"Error getting breach details: {e}")
            return None
    
    def get_all_breaches(self):
        """Get all breaches from HIBP"""
        try:
            url = f"{self.base_url}/breaches"
            response = requests.get(url, headers=self.headers, timeout=30)
            
            time.sleep(1.5)
            
            if response.status_code == 200:
                return response.json()
            else:
                logging.error(f"Error fetching all breaches: {response.status_code}")
                return None
                
        except Exception as e:
            logging.error(f"Error getting all breaches: {e}")
            return None
