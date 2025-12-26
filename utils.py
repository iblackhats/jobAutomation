import re
from datetime import datetime, timedelta

def highlight_text(text, query):
    """Highlight search query in text"""
    if not query:
        return text
    
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    highlighted = pattern.sub(f'<span class="highlight">{query}</span>', text)
    return highlighted

def format_date(date_string):
    """Format date string to human readable format"""
    try:
        if isinstance(date_string, str):
            date_obj = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
        else:
            date_obj = date_string
        
        now = datetime.now()
        diff = now - date_obj
        
        if diff.days == 0:
            return "Today"
        elif diff.days == 1:
            return "Yesterday"
        elif diff.days < 7:
            return f"{diff.days} days ago"
        elif diff.days < 30:
            weeks = diff.days // 7
            return f"{weeks} week{'s' if weeks > 1 else ''} ago"
        else:
            return date_obj.strftime("%B %d, %Y")
    except:
        return str(date_string)

def extract_salary_from_text(text):
    """Extract salary information from job description text"""
    if not text:
        return None
    
    # Common salary patterns
    patterns = [
        r'\$(\d{1,3}(?:,\d{3})*\s*-\s*\d{1,3}(?:,\d{3})*)\s*(?:per\s*year|yearly|annual)',
        r'\$(\d{1,3}(?:,\d{3})*)\s*-\s*\$(\d{1,3}(?:,\d{3})*)\s*k',
        r'(\d{1,3})\s*-\s*(\d{1,3})\s*k',
        r'\$(\d{1,3}(?:,\d{3})*)\s*\+\s*(?:per\s*year|yearly|annual)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    
    return None

def is_remote_job(location_text):
    """Check if job is remote based on location text"""
    if not location_text:
        return False
    
    remote_keywords = ['remote', 'work from home', 'wfh', 'telecommute', 'virtual']
    location_lower = location_text.lower()
    
    return any(keyword in location_lower for keyword in remote_keywords)

def calculate_match_score(job_title, job_description, keywords):
    """Calculate how well a job matches given keywords"""
    if not keywords:
        return 0
    
    score = 0
    keyword_list = [k.strip().lower() for k in keywords.split(',')]
    
    # Check title match (higher weight)
    title_lower = job_title.lower() if job_title else ""
    for keyword in keyword_list:
        if keyword in title_lower:
            score += 10
    
    # Check description match
    desc_lower = job_description.lower() if job_description else ""
    for keyword in keyword_list:
        if keyword in desc_lower:
            score += 5
    
    return score

def clean_text(text):
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Strip and return
    return text.strip()

def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def generate_job_id(title, company, location):
    """Generate a unique job ID from job details"""
    import hashlib
    
    # Create a normalized string
    job_string = f"{title.lower()}_{company.lower()}_{location.lower()}"
    
    # Generate hash
    hash_object = hashlib.md5(job_string.encode())
    return hash_object.hexdigest()[:12]

def filter_old_jobs(jobs, days_old=30):
    """Filter out jobs older than specified days"""
    cutoff_date = datetime.now() - timedelta(days=days_old)
    
    filtered_jobs = []
    for job in jobs:
        try:
            job_date = datetime.fromisoformat(job.get('created_at', '').replace('Z', '+00:00'))
            if job_date >= cutoff_date:
                filtered_jobs.append(job)
        except:
            # If date parsing fails, keep the job
            filtered_jobs.append(job)
    
    return filtered_jobs

def export_to_csv(jobs, filename):
    """Export jobs to CSV file"""
    import csv
    
    if not jobs:
        return False
    
    fieldnames = ['title', 'company', 'location', 'salary', 'source', 'status', 'created_at', 'url']
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for job in jobs:
                row = {field: job.get(field, '') for field in fieldnames}
                writer.writerow(row)
        
        return True
    except Exception as e:
        print(f"Error exporting to CSV: {e}")
        return False

def get_job_statistics(jobs):
    """Calculate statistics for a list of jobs"""
    if not jobs:
        return {}
    
    stats = {
        'total': len(jobs),
        'by_status': {},
        'by_source': {},
        'by_location': {},
        'recent': 0,
        'remote': 0
    }
    
    now = datetime.now()
    week_ago = now - timedelta(days=7)
    
    for job in jobs:
        # By status
        status = job.get('status', 'unknown')
        stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
        
        # By source
        source = job.get('source', 'unknown')
        stats['by_source'][source] = stats['by_source'].get(source, 0) + 1
        
        # By location
        location = job.get('location', 'unknown')
        if is_remote_job(location):
            stats['remote'] += 1
            location = 'Remote'
        stats['by_location'][location] = stats['by_location'].get(location, 0) + 1
        
        # Recent jobs
        try:
            job_date = datetime.fromisoformat(job.get('created_at', '').replace('Z', '+00:00'))
            if job_date >= week_ago:
                stats['recent'] += 1
        except:
            pass
    
    return stats
