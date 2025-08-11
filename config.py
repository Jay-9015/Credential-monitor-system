import os

class Config:
    # Database Configuration
    DB_CONFIG = {
        'server': 'credential-monitor-server-8374.database.windows.net',
        'database': 'credential-monitoring-db',
        'username': 'sqladmin',
        'password': 'Admin23121997',
        'driver': '{ODBC Driver 18 for SQL Server}'
    }
    
    # HaveIBeenPwned API Configuration
    HIBP_API_KEY = '3bea25d69a9847a288280b2f6a7c7dc4'
    HIBP_BASE_URL = 'https://haveibeenpwned.com/api/v3'
    
    # Email Configuration
    EMAIL_CONFIG = {
        'smtp_server': 'smtp.gmail.com',
        'smtp_port': 587,
        'username': 'sh23121997@gmail.com',
        'password': 'pilw bdiv pztf xljj',
        'alert_recipient': 'sh913516@gmail.com'
    }
    
    # Application Configuration
    APP_CONFIG = {
        'secret_key': 'credential-monitoring-secret-key-2024',
        'debug': True,
        'host': '0.0.0.0',
        'port': 5000
    }
    
    # Monitoring Configuration
    MONITORING_CONFIG = {
        'check_interval_minutes': 30,
        'max_api_requests_per_minute': 10,
        'alert_severity_levels': ['low', 'medium', 'high', 'critical']
    }
   # Azure Blob Storage Configuration
    BLOB_CONFIG = {
        'account_name': 'credentialstore8374',
        'account_key': 'pcFoLQo91UGQNuObtwu6J2qBIuihXy5YQ91e53S+eC6bjhyJA5sYzp4PdJhP9Ir2NJziOsATF1Ad+ASt4TSosw==',
        'connection_string': 'DefaultEndpointsProtocol=https;AccountName=credentialstore8374;AccountKey=pcFoLQo91UGQNuObtwu6J2qBIuihXy5YQ91e53S+eC6bjhyJA5sYzp4PdJhP9Ir2NJziOsATF1Ad+ASt4TSosw==;EndpointSuffix=core.windows.net',
        'containers': {
           'breach_data': 'breach-data',
           'logs': 'logs',
           'backups': 'backups'
         }
    }

