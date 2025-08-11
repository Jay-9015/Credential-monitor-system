import schedule
import time
import logging
from monitoring_service import MonitoringService

class SchedulerService:
    def __init__(self):
        self.monitoring = MonitoringService()
        self.setup_logging()
    
    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('scheduler.log'),
                logging.StreamHandler()
            ]
        )
    
    def start_scheduler(self):
        """Start the scheduled monitoring"""
        logging.info("🚀 Starting Credential Monitoring Scheduler...")
        
        # Schedule monitoring every 30 minutes
        schedule.every(30).minutes.do(self.monitoring.run_monitoring_cycle)
        
        # Schedule daily summary at 9 AM
        schedule.every().day.at("09:00").do(self.monitoring.send_daily_summary)
        
        # Run initial check
        logging.info("🔍 Running initial monitoring check...")
        self.monitoring.run_monitoring_cycle()
        
        logging.info("✅ Scheduler started successfully!")
        logging.info("📅 Monitoring checks will run every 30 minutes")
        logging.info("📧 Daily summaries will be sent at 09:00")
        
        # Keep the scheduler running
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute

if __name__ == "__main__":
    scheduler = SchedulerService()
    scheduler.start_scheduler()
