# Job Search Automation Tool

A comprehensive job search automation system that scrapes multiple job boards, tracks applications, and provides a web dashboard for managing your job search process.

## Features

- **Multi-Platform Job Scraping**: Automatically scrapes jobs from Indeed, LinkedIn, and other job boards
- **Smart Filtering**: Filter jobs by keywords, location, salary, and other criteria
- **Application Tracking**: Track which jobs you've applied to and manage application status
- **Automated Email**: Send automated application emails and notifications
- **Web Dashboard**: Beautiful, responsive dashboard for monitoring your job search
- **Scheduled Searches**: Run automated searches at regular intervals
- **Data Export**: Export job data to Excel for analysis
- **Bulk Operations**: Apply to multiple jobs at once

## Installation

### Prerequisites

- Python 3.8 or higher
- Chrome browser (for web scraping)
- Gmail account (for email notifications)

### Setup Steps

1. **Clone or download the project files**
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install ChromeDriver**:
   - Download ChromeDriver from https://chromedriver.chromium.org/
   - Add ChromeDriver to your system PATH

4. **Configure environment variables**:
   - Copy `.env.example` to `.env`
   - Update the `.env` file with your settings:
     ```env
     # Email Settings
     EMAIL_ADDRESS=your_email@gmail.com
     EMAIL_PASSWORD=your_app_password
     SMTP_SERVER=smtp.gmail.com
     SMTP_PORT=587
     
     # Job Search Parameters
     KEYWORDS=software engineer,developer,programmer
     LOCATIONS=New York,Remote,San Francisco
     MAX_RESULTS_PER_SITE=50
     SEARCH_INTERVAL_HOURS=6
     ```

5. **Set up Gmail App Password**:
   - Go to your Google Account settings
   - Enable 2-factor authentication
   - Generate an app password for use with this tool

## Usage

### Running the Application

1. **Start the web dashboard**:
   ```bash
   python dashboard.py
   ```
   The dashboard will be available at http://localhost:5000

2. **Run job searches manually**:
   ```bash
   python job_search_automation.py
   ```

3. **Start automated searches**:
   The automation script will run continuously, searching for jobs at the specified intervals.

### Using the Web Dashboard

1. **Dashboard**: Overview of job statistics and recent listings
2. **Jobs**: Browse and filter all job listings
3. **Job Details**: View detailed information and track applications
4. **Settings**: Configure search parameters and automation settings

### Key Features

- **Search Configuration**: Set keywords, locations, and search frequency
- **Bulk Apply**: Select multiple jobs and mark them as applied
- **Application Tracking**: Keep track of application methods and dates
- **Email Notifications**: Get alerts when new jobs are found
- **Data Export**: Download job data as Excel files

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `EMAIL_ADDRESS` | Your email address for notifications | Required |
| `EMAIL_PASSWORD` | App password for email | Required |
| `KEYWORDS` | Job search keywords (comma-separated) | software engineer |
| `LOCATIONS` | Job locations (comma-separated) | Remote |
| `MAX_RESULTS_PER_SITE` | Max results per job board | 50 |
| `SEARCH_INTERVAL_HOURS` | Hours between automated searches | 6 |

### Customization

- **Add new job boards**: Modify the `search_indeed()` and `search_linkedin()` methods
- **Custom email templates**: Edit the email content in `send_application_email()`
- **Additional filters**: Extend the database schema and dashboard filters

## Troubleshooting

### Common Issues

1. **ChromeDriver errors**:
   - Ensure ChromeDriver is installed and in your PATH
   - Check that Chrome browser version matches ChromeDriver version

2. **Email sending failures**:
   - Verify Gmail app password is correctly set
   - Check that 2-factor authentication is enabled
   - Ensure SMTP settings are correct

3. **Scraping errors**:
   - Job sites may block scraping - use proper delays and user agents
   - Check internet connection and site accessibility
   - Monitor logs for specific error messages

4. **Database issues**:
   - Ensure write permissions in the project directory
   - Check that SQLite is properly installed

### Logging

The application creates detailed logs in `job_search.log` for debugging:
```bash
tail -f job_search.log
```

## Security Considerations

- Never commit your `.env` file to version control
- Use app passwords instead of regular passwords for email
- Be respectful of job board terms of service
- Don't overload servers with too many requests

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational and personal use only. Please respect the terms of service of job boards and use responsibly.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the log files
3. Ensure all dependencies are properly installed
4. Verify configuration settings

---

**Note**: This tool automates job searching for efficiency, but always review job postings carefully before applying. Personalization and quality applications are key to successful job hunting!
