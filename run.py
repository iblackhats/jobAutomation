#!/usr/bin/env python3
"""
Job Search Automation - Main Entry Point
This script provides a simple way to start the job search automation tool.
"""

import sys
import os
import argparse
from job_search_automation import JobSearchAutomation

def main():
    parser = argparse.ArgumentParser(description='Job Search Automation Tool')
    parser.add_argument('--mode', choices=['search', 'automation'], 
                       default='search', help='Run mode: search, or automation')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    print("🚀 Job Search Automation Tool")
    print("=" * 50)
            
    if args.mode == 'search':
        print("🔍 Running one-time job search...")
        try:
            automation = JobSearchAutomation()
            automation.run_search()
            automation.cleanup()
            print("✅ Job search completed!")
        except Exception as e:
            print(f"❌ Error during search: {e}")
            sys.exit(1)
            
    elif args.mode == 'automation':
        print("🤖 Starting continuous job search automation...")
        print("💡 Use Ctrl+C to stop the automation")
        try:
            automation = JobSearchAutomation()
            automation.schedule_searches()
        except KeyboardInterrupt:
            print("\n👋 Automation stopped by user")
        except Exception as e:
            print(f"❌ Error during automation: {e}")
            sys.exit(1)
        finally:
            automation.cleanup()

if __name__ == "__main__":
    main()
