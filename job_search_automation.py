import os
import time
import random
import sqlite3
import schedule
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from fake_useragent import UserAgent
import pandas as pd
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import logging

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('job_search.log'),
        logging.StreamHandler()
    ]
)

class JobSearchAutomation:
    def __init__(self):
        self.setup_database()
        self.ua = None
        self.driver = None
        try:
            self.ua = UserAgent()
            self.setup_driver()
        except Exception as e:
            logging.warning(f"Could not initialize components: {e}")
            # Continue without user agent and driver
        
    def setup_database(self):
        """Initialize SQLite database for job tracking"""
        conn = sqlite3.connect('job_search.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT,
                salary TEXT,
                description TEXT,
                url TEXT UNIQUE,
                source TEXT,
                posted_date TEXT,
                applied_date TEXT,
                status TEXT DEFAULT 'new',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER,
                application_date TEXT,
                method TEXT,
                notes TEXT,
                FOREIGN KEY (job_id) REFERENCES jobs (id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def setup_driver(self):
        """Setup Chrome WebDriver with stealth options"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--headless')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Add user agent if available
            if self.ua:
                chrome_options.add_argument(f'--user-agent={self.ua.random}')
            else:
                chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
            
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            logging.info("Chrome driver initialized successfully")
            
        except Exception as e:
            logging.error(f"Failed to setup Chrome driver: {e}")
            self.driver = None
            
    def search_indeed(self, keywords, location, max_results=50):
        """Scrape job listings from Indeed"""
        jobs = []
        base_url = "https://www.indeed.com/jobs"
        
        for keyword in keywords.split(','):
            for loc in location.split(','):
                params = {
                    'q': keyword.strip(),
                    'l': loc.strip(),
                    'limit': min(max_results, 50)
                }
                
                try:
                    response = requests.get(base_url, params=params, headers={'User-Agent': self.ua.random if self.ua else 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'})
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    job_cards = soup.find_all('div', class_='job_seen_beacon')
                    
                    for card in job_cards[:max_results]:
                        try:
                            title_elem = card.find('h2', class_='jobTitle')
                            company_elem = card.find('span', class_='companyName')
                            location_elem = card.find('div', class_='companyLocation')
                            salary_elem = card.find('div', class_='salary-snippet-container')
                            snippet_elem = card.find('div', class_='job-snippet')
                            link_elem = card.find('a', class_='jcs-JobTitle')
                            
                            if title_elem and company_elem:
                                job = {
                                    'title': title_elem.get_text(strip=True),
                                    'company': company_elem.get_text(strip=True),
                                    'location': location_elem.get_text(strip=True) if location_elem else '',
                                    'salary': salary_elem.get_text(strip=True) if salary_elem else '',
                                    'description': snippet_elem.get_text(" ", strip=True) if snippet_elem else '',
                                    'url': 'https://www.indeed.com' + link_elem['href'] if link_elem else '',
                                    'source': 'Indeed',
                                    'posted_date': datetime.now().strftime('%Y-%m-%d')
                                }
                                jobs.append(job)
                                
                        except Exception as e:
                            logging.warning(f"Error parsing job card: {e}")
                            continue
                            
                    time.sleep(random.uniform(1, 3))
                    
                except Exception as e:
                    logging.error(f"Error searching Indeed for {keyword} in {loc}: {e}")
                    continue
                    
        return jobs

    def _keyword_match(self, text, keywords):
        """Basic keyword match: returns True if any keyword token appears in text."""
        if not keywords:
            return True
        if not text:
            return False
        text_l = text.lower()
        for kw in str(keywords).split(','):
            kw = kw.strip().lower()
            if not kw:
                continue
            if kw in text_l:
                return True
        return False

    def _location_match(self, job_location, locations):
        """Basic location match: if any location token appears in job_location."""
        if not locations:
            return True
        job_location_l = (job_location or "").lower()
        for loc in str(locations).split(','):
            loc = loc.strip().lower()
            if not loc:
                continue
            if loc in job_location_l:
                return True
        return False

    def search_remoteok(self, keywords, location, max_results=50):
        """Fetch job listings from RemoteOK JSON feed."""
        jobs = []
        url = "https://remoteok.com/api"

        try:
            response = requests.get(
                url,
                headers={
                    'User-Agent': self.ua.random if self.ua else 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                },
                timeout=30,
            )
            response.raise_for_status()
            data = response.json()

            # First element is metadata/legal; jobs are the rest
            for item in data:
                if isinstance(item, dict) and 'legal' in item:
                    continue

                title = (item.get('position') or '').strip()
                company = (item.get('company') or '').strip()
                job_loc = (item.get('location') or '').strip() or 'Remote'
                job_url = (item.get('url') or item.get('apply_url') or '').strip()
                posted_date = (item.get('date') or '')[:10] if item.get('date') else datetime.now().strftime('%Y-%m-%d')

                description_html = item.get('description') or ''
                description = BeautifulSoup(description_html, 'html.parser').get_text(' ', strip=True) if description_html else ''

                combined_text = f"{title} {company} {job_loc} {description}"
                if not self._keyword_match(combined_text, keywords):
                    continue
                if not self._location_match(job_loc, location):
                    continue

                salary = ''
                try:
                    salary_min = item.get('salary_min')
                    salary_max = item.get('salary_max')
                    if salary_min and salary_max:
                        salary = f"${salary_min} - ${salary_max}"
                except Exception:
                    salary = ''

                jobs.append(
                    {
                        'title': title,
                        'company': company,
                        'location': job_loc,
                        'salary': salary,
                        'description': description,
                        'url': job_url,
                        'source': 'RemoteOK',
                        'posted_date': posted_date,
                    }
                )

                if len(jobs) >= max_results:
                    break

        except Exception as e:
            logging.error(f"Error searching RemoteOK: {e}")

        return jobs

    def search_arbeitnow(self, keywords, location, max_results=50):
        """Fetch job listings from Arbeitnow Job Board API."""
        jobs = []
        url = "https://www.arbeitnow.com/api/job-board-api"

        try:
            response = requests.get(
                url,
                headers={
                    'User-Agent': self.ua.random if self.ua else 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                },
                timeout=30,
            )
            response.raise_for_status()
            payload = response.json() or {}
            items = payload.get('data') or []

            for item in items:
                title = (item.get('title') or '').strip()
                company = (item.get('company_name') or item.get('company') or '').strip()
                job_loc = (item.get('location') or '').strip()
                is_remote = bool(item.get('remote'))
                if is_remote and not job_loc:
                    job_loc = 'Remote'
                job_url = (item.get('url') or '').strip()

                description_html = item.get('description') or ''
                description = BeautifulSoup(description_html, 'html.parser').get_text(' ', strip=True) if description_html else ''

                combined_text = f"{title} {company} {job_loc} {description}"
                if not self._keyword_match(combined_text, keywords):
                    continue

                # If user asks for Remote, allow remote flagged jobs
                if location:
                    wants_remote = any(l.strip().lower() == 'remote' for l in str(location).split(','))
                    if not (self._location_match(job_loc, location) or (wants_remote and is_remote)):
                        continue

                jobs.append(
                    {
                        'title': title,
                        'company': company,
                        'location': job_loc,
                        'salary': '',
                        'description': description,
                        'url': job_url,
                        'source': 'Arbeitnow',
                        'posted_date': datetime.now().strftime('%Y-%m-%d'),
                    }
                )

                if len(jobs) >= max_results:
                    break

        except Exception as e:
            logging.error(f"Error searching Arbeitnow: {e}")

        return jobs
    
    def search_linkedin(self, keywords, location, max_results=50):
        """Scrape job listings from LinkedIn"""
        jobs = []
        
        if not self.driver:
            logging.error("Chrome driver not available for LinkedIn scraping")
            return jobs
            
        for keyword in keywords.split(','):
            for loc in location.split(','):
                url = f"https://www.linkedin.com/jobs/search"
                params = {
                    'keywords': keyword.strip(),
                    'location': loc.strip(),
                    'f_TPR': 'r86400'  # Past 24 hours
                }
                
                try:
                    self.driver.get(url + '?' + '&'.join([f"{k}={v}" for k, v in params.items()]))
                    time.sleep(random.uniform(2, 4))
                    
                    job_cards = self.driver.find_elements(By.CLASS_NAME, 'base-card')
                    
                    for card in job_cards[:max_results]:
                        try:
                            title_elem = card.find_element(By.CLASS_NAME, 'base-search-card__title')
                            company_elem = card.find_element(By.CLASS_NAME, 'base-search-card__subtitle')
                            location_elem = card.find_element(By.CLASS_NAME, 'job-search-card__location')
                            link_elem = card.find_element(By.TAG_NAME, 'a')
                            
                            job = {
                                'title': title_elem.text.strip(),
                                'company': company_elem.text.strip(),
                                'location': location_elem.text.strip(),
                                'salary': '',
                                'url': link_elem.get_attribute('href'),
                                'source': 'LinkedIn',
                                'posted_date': datetime.now().strftime('%Y-%m-%d')
                            }
                            jobs.append(job)
                            
                        except Exception as e:
                            logging.warning(f"Error parsing LinkedIn job card: {e}")
                            continue
                            
                    time.sleep(random.uniform(2, 4))
                    
                except Exception as e:
                    logging.error(f"Error searching LinkedIn for {keyword} in {loc}: {e}")
                    continue
                    
        return jobs
    
    def save_jobs(self, jobs):
        """Save jobs to database, avoiding duplicates"""
        conn = sqlite3.connect('job_search.db')
        cursor = conn.cursor()
        
        new_jobs = 0
        for job in jobs:
            try:
                cursor.execute('''
                    INSERT OR IGNORE INTO jobs 
                    (title, company, location, salary, description, url, source, posted_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    job['title'], job['company'], job['location'], 
                    job.get('salary', ''), job.get('description', ''), job.get('url', ''), job.get('source', ''), job.get('posted_date', '')
                ))
                
                if cursor.rowcount > 0:
                    new_jobs += 1
                    
            except Exception as e:
                logging.error(f"Error saving job: {e}")
                
        conn.commit()
        conn.close()
        logging.info(f"Saved {new_jobs} new jobs to database")
        return new_jobs
    
    def get_new_jobs(self):
        """Retrieve jobs that haven't been applied to yet"""
        conn = sqlite3.connect('job_search.db')
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM jobs 
            WHERE status = 'new' 
            ORDER BY created_at DESC
        ''')
        
        jobs = cursor.fetchall()
        conn.close()
        return jobs
    
    def send_application_email(self, job, resume_path=None):
        """Send automated application email"""
        try:
            msg = MIMEMultipart()
            msg['From'] = os.getenv('EMAIL_ADDRESS')
            msg['Subject'] = f"Application: {job[1]} at {job[2]}"
            
            body = f"""
Dear Hiring Manager,

I am writing to express my interest in the {job[1]} position at {job[2]}.

With my background and skills, I believe I would be a valuable addition to your team. I have attached my resume for your review.

I look forward to discussing this opportunity further.

Best regards,
[Your Name]
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            if resume_path and os.path.exists(resume_path):
                with open(resume_path, 'rb') as f:
                    part = MIMEApplication(f.read(), Name=os.path.basename(resume_path))
                part['Content-Disposition'] = f'attachment; filename="{os.path.basename(resume_path)}"'
                msg.attach(part)
            
            server = smtplib.SMTP(os.getenv('SMTP_SERVER'), int(os.getenv('SMTP_PORT')))
            server.starttls()
            server.login(os.getenv('EMAIL_ADDRESS'), os.getenv('EMAIL_PASSWORD'))
            
            # Note: You'll need to add recipient email logic here
            # server.send_message(msg)
            server.quit()
            
            return True
            
        except Exception as e:
            logging.error(f"Error sending email: {e}")
            return False
    
    def run_search(self):
        """Main search function"""
        logging.info("Starting job search...")
        
        keywords = os.getenv('KEYWORDS', 'software engineer')
        locations = os.getenv('LOCATIONS', 'Remote')
        max_results = int(os.getenv('MAX_RESULTS_PER_SITE', '50'))
        
        all_jobs = []
        
        # Search Indeed
        indeed_jobs = self.search_indeed(keywords, locations, max_results)
        all_jobs.extend(indeed_jobs)
        logging.info(f"Found {len(indeed_jobs)} jobs on Indeed")
        
        # Search LinkedIn
        linkedin_jobs = self.search_linkedin(keywords, locations, max_results)
        all_jobs.extend(linkedin_jobs)
        logging.info(f"Found {len(linkedin_jobs)} jobs on LinkedIn")
        
        # Save to database
        new_jobs = self.save_jobs(all_jobs)
        
        # Send notification email
        if new_jobs > 0:
            self.send_notification_email(new_jobs)
        
        logging.info(f"Job search completed. Found {new_jobs} new jobs.")
        
    def send_notification_email(self, new_jobs_count):
        """Send email notification about new jobs"""
        try:
            # Get the actual new jobs to include in email
            conn = sqlite3.connect('job_search.db')
            cursor = conn.cursor()
            cursor.execute('''
                SELECT title, company, location, url, source, posted_date 
                FROM jobs 
                WHERE status = 'new' 
                ORDER BY created_at DESC 
                LIMIT 10
            ''')
            new_jobs = cursor.fetchall()
            conn.close()
            
            msg = MIMEMultipart()
            msg['From'] = os.getenv('EMAIL_ADDRESS')
            msg['To'] = os.getenv('EMAIL_ADDRESS')
            msg['Subject'] = f"Job Search Alert: {new_jobs_count} New Jobs Found"
            
            # Create email body with job details and links
            body = f"""
Hi,

Your job search automation found {new_jobs_count} new job opportunities!

 RECENT JOB LISTINGS:
{chr(10).join([f"""
{i+1}. {job[0]} at {job[1]}
   Location: {job[2]}
   Source: {job[4]}
   Link: {job[3]}
   Posted: {job[5]}
   {"─"*40}
""" for i, job in enumerate(new_jobs)])}

 ACTIONS:
• View all jobs in your dashboard: http://localhost:5000
• Click the links above to apply directly
• Mark jobs as applied in the dashboard to track progress

 Tip: Set up automation to run searches automatically!

Best regards,
Job Search Bot
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(os.getenv('SMTP_SERVER'), int(os.getenv('SMTP_PORT')))
            server.starttls()
            server.login(os.getenv('EMAIL_ADDRESS'), os.getenv('EMAIL_PASSWORD'))
            
            server.send_message(msg)
            server.quit()
            
            logging.info(f"Notification email sent for {new_jobs_count} new jobs")
            
        except Exception as e:
            logging.error(f"Error sending notification email: {e}")
    
    def export_to_excel(self):
        """Export jobs to Excel file"""
        conn = sqlite3.connect('job_search.db')
        df = pd.read_sql_query("SELECT * FROM jobs ORDER BY created_at DESC", conn)
        conn.close()
        
        filename = f"job_search_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        df.to_excel(filename, index=False)
        logging.info(f"Jobs exported to {filename}")
        return filename
    
    def schedule_searches(self):
        """Schedule periodic job searches"""
        interval_hours = int(os.getenv('SEARCH_INTERVAL_HOURS', '6'))
        
        schedule.every(interval_hours).hours.do(self.run_search)
        logging.info(f"Job search scheduled every {interval_hours} hours")
        
        while True:
            schedule.run_pending()
            time.sleep(60)
    
    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()

if __name__ == "__main__":
    automation = JobSearchAutomation()
    
    try:
        # Run initial search
        automation.run_search()
        
        # Start scheduled searches
        automation.schedule_searches()
        
    except KeyboardInterrupt:
        logging.info("Job search automation stopped by user")
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
    finally:
        automation.cleanup()
