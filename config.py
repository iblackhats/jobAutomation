import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Configuration class for the Job Search Automation Tool"""
    
    # Database
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///job_search.db')
    
    # Email Settings
    EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS', '')
    EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD', '')
    SMTP_SERVER = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
    
    # Job Search Settings
    KEYWORDS = os.getenv('KEYWORDS', 'software engineer,developer,programmer')
    LOCATIONS = os.getenv('LOCATIONS', 'Remote,New York,San Francisco')
    COMPANIES = os.getenv('COMPANIES', '')
    MAX_RESULTS_PER_SITE = int(os.getenv('MAX_RESULTS_PER_SITE', '50'))
    SEARCH_INTERVAL_HOURS = int(os.getenv('SEARCH_INTERVAL_HOURS', '6'))
    
    
    # Scraping Settings
    REQUEST_DELAY_MIN = float(os.getenv('REQUEST_DELAY_MIN', '1.0'))
    REQUEST_DELAY_MAX = float(os.getenv('REQUEST_DELAY_MAX', '3.0'))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', '3'))
    TIMEOUT_SECONDS = int(os.getenv('TIMEOUT_SECONDS', '30'))
    
    # Job Filtering
    MIN_SALARY = int(os.getenv('MIN_SALARY', '0'))
    EXCLUDE_COMPANIES = os.getenv('EXCLUDE_COMPANIES', '').split(',') if os.getenv('EXCLUDE_COMPANIES') else []
    REQUIRED_KEYWORDS = os.getenv('REQUIRED_KEYWORDS', '').split(',') if os.getenv('REQUIRED_KEYWORDS') else []
    
    # Automation Settings
    AUTO_APPLY_ENABLED = os.getenv('AUTO_APPLY_ENABLED', 'False').lower() == 'true'
    EMAIL_NOTIFICATIONS_ENABLED = os.getenv('EMAIL_NOTIFICATIONS_ENABLED', 'True').lower() == 'true'
    CLEANUP_OLD_JOBS_DAYS = int(os.getenv('CLEANUP_OLD_JOBS_DAYS', '90'))
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'job_search.log')
    
    @classmethod
    def validate_email_config(cls):
        """Validate email configuration"""
        if not cls.EMAIL_ADDRESS or not cls.EMAIL_PASSWORD:
            return False, "Email address and password are required for email functionality"
        
        if not validate_email(cls.EMAIL_ADDRESS):
            return False, "Invalid email address format"
        
        return True, "Email configuration is valid"
    
    @classmethod
    def get_search_params(cls):
        """Get search parameters as dictionary"""
        return {
            'keywords': cls.KEYWORDS,
            'locations': cls.LOCATIONS,
            'companies': cls.COMPANIES,
            'max_results': cls.MAX_RESULTS_PER_SITE
        }
    
    @classmethod
    def is_production(cls):
        """Check if running in production mode"""
        return False  # Production check disabled

def validate_email(email):
    """Validate email format"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def get_config_summary():
    """Get a summary of current configuration"""
    return {
        'email_configured': bool(Config.EMAIL_ADDRESS and Config.EMAIL_PASSWORD),
        'search_keywords': Config.KEYWORDS,
        'search_locations': Config.LOCATIONS,
        'search_interval': Config.SEARCH_INTERVAL_HOURS,
        'max_results': Config.MAX_RESULTS_PER_SITE,
        'auto_apply': Config.AUTO_APPLY_ENABLED,
        'email_notifications': Config.EMAIL_NOTIFICATIONS_ENABLED,
        'debug_mode': False
    }
