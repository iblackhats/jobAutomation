# Quick Start Guide - Job Search Automation

## 🚀 Get Running in 5 Minutes

### 1. Install Dependencies
```bash
# Run the setup script (Windows)
setup.bat

# Or install manually
pip install requests beautifulsoup4 selenium pandas python-dotenv flask lxml fake-useragent schedule openpyxl
```

### 2. Configure Settings
```bash
# Copy the example config
copy .env.example .env

# Edit .env with your details
# EMAIL_ADDRESS=your_email@gmail.com
# EMAIL_PASSWORD=your_app_password
# KEYWORDS=software engineer,developer
# LOCATIONS=Remote,New York
```

### 3. Start the Tool
```bash
# Start the web dashboard
python run.py --mode dashboard

# Or run a one-time search
python run.py --mode search

# Or start continuous automation
python run.py --mode automation
```

### 4. Access Dashboard
Open your browser to: **http://localhost:5000**

## 🎯 What You Can Do Immediately

1. **Run Job Search**: Click "Run Search Now" on dashboard
2. **Browse Jobs**: View all found jobs in the Jobs tab
3. **Track Applications**: Mark jobs as applied with notes
4. **Export Data**: Download job listings as Excel
5. **Set Automation**: Configure search intervals in Settings

## 🔧 ChromeDriver Setup (Required)

1. Download ChromeDriver: https://chromedriver.chromium.org/
2. Add to your system PATH, or place in the project folder
3. Test: `chromedriver --version`

## 📧 Gmail Setup for Notifications

1. Enable 2-factor authentication on Gmail
2. Generate App Password: Google Account → Security → App Passwords
3. Use app password in `.env` file (not regular password!)

## ⚡ Quick Commands

```bash
# Dashboard mode (recommended)
python run.py --mode dashboard

# One-time search
python run.py --mode search

# Continuous automation
python run.py --mode automation

# Custom port
python run.py --mode dashboard --port 8080

# Debug mode
python run.py --mode dashboard --debug
```

## 🎨 Dashboard Features

- **Real-time Statistics**: Track total jobs, new jobs, applications
- **Smart Filtering**: Filter by status, source, keywords
- **Bulk Operations**: Apply to multiple jobs at once
- **Application Tracking**: Keep detailed notes on each application
- **Email Alerts**: Get notified when new jobs are found

## 📊 What Gets Automated

- ✅ Scrapes Indeed, LinkedIn automatically
- ✅ Removes duplicate job postings
- ✅ Filters by your keywords and locations
- ✅ Saves all jobs to local database
- ✅ Runs on schedule (every 6 hours by default)
- ✅ Sends email notifications for new jobs

## 🛠️ Troubleshooting

**ChromeDriver Error**: Install ChromeDriver and add to PATH
**Email Not Working**: Check Gmail app password setup
**No Jobs Found**: Try different keywords/locations
**Dashboard Won't Load**: Check port 5000 is available

## 📈 Next Steps

1. Configure your job preferences in Settings
2. Run initial search to populate database
3. Set up email notifications
4. Enable automation for continuous searching
5. Track your applications and follow-ups

**Need help?** Check the full README.md for detailed instructions.
