import logging
import time
from datetime import datetime
from hibp_service import HIBPService
from database_service import DatabaseService
from email_service import EmailService
from azure.storage.blob import BlobServiceClient
from config import Config
import json

class MonitoringService:
    def __init__(self):
        self.hibp = HIBPService()
        self.db = DatabaseService()
        self.email = EmailService()
        self.setup_logging()
        
        # Initialize blob storage
        try:
            self.blob_client = BlobServiceClient(
                account_url=f"https://{Config.BLOB_CONFIG['account_name']}.blob.core.windows.net", 
                credential=Config.BLOB_CONFIG['account_key']
            )
            logging.info("✅ Blob storage initialized")
        except Exception as e:
            logging.error(f"❌ Blob storage failed: {e}")
            self.blob_client = None
    
    def setup_logging(self):
        """Setup logging configuration"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('monitoring.log'),
                logging.StreamHandler()
            ]
        )
    
    def run_monitoring_cycle(self):
        """Run monitoring cycle - ONE alert per employee with ALL breaches combined"""
        logging.info("🔍 Starting simplified monitoring cycle...")
        
        try:
            employees = self.db.get_all_employees()
            logging.info(f"👥 Monitoring {len(employees)} employees")
            
            new_alerts = 0
            
            for employee in employees:
                logging.info(f"🔍 Checking {employee['email']}...")
                
                # Skip if already processed
                if self.db.employee_already_processed(employee['id']):
                    logging.info(f"✅ {employee['email']} already processed - skipping")
                    continue
                
                # Get ALL breaches for this employee
                breaches = self.hibp.check_email_breaches(employee['email'])
                
                if breaches is None:
                    logging.warning(f"⚠️ API error for {employee['email']}")
                    continue
                
                if len(breaches) == 0:
                    logging.info(f"✅ No breaches for {employee['email']}")
                    continue
                
                # Process ALL breaches for this employee
                logging.warning(f"🚨 Found {len(breaches)} breaches for {employee['email']}")
                
                all_breach_details = []
                
                for breach_item in breaches:
                    if isinstance(breach_item, dict):
                        breach_name = breach_item.get('Name', 'Unknown')
                        breach_details = breach_item
                    else:
                        breach_name = str(breach_item)
                        breach_details = self.hibp.get_breach_details(breach_name)
                    
                    if breach_details:
                        all_breach_details.append(breach_details)
                        logging.info(f"  - {breach_name}")
                    
                    time.sleep(1.5)  # Rate limiting
                
                if all_breach_details:
                    # Calculate severity based on total breach count
                    breach_count = len(all_breach_details)
                    severity = self.db.calculate_severity(breach_count)
                    
                    # Create ONE alert with ALL breach data
                    alert_id = self.db.create_combined_alert(
                        employee['id'], 
                        all_breach_details, 
                        severity
                    )
                    
                    if alert_id:
                        # Store ONE JSON file with ALL breach data
                        self.store_combined_breach_data(employee, all_breach_details, severity)
                        
                        # Send ONE email with ALL breach information
                        self.send_combined_alert_email(employee, all_breach_details, severity)
                        
                        new_alerts += 1
                        
                        # Log audit
                        breach_names = [b.get('Name', 'Unknown') for b in all_breach_details]
                        self.db.log_audit(
                            'employee_processed',
                            f"{employee['email']}: {breach_count} breaches ({', '.join(breach_names)}) - Severity: {severity}"
                        )
                        
                        logging.info(f"🚨 ALERT CREATED: {employee['email']} - {breach_count} breaches ({severity})")
                
                time.sleep(2)  # Rate limiting between employees
            
            logging.info(f"✅ Monitoring completed. {new_alerts} employees processed.")
            
            self.db.log_audit(
                'monitoring_cycle_completed', 
                f"Processed {len(employees)} employees, {new_alerts} new alerts created"
            )
            
            return True
            
        except Exception as e:
            logging.error(f"❌ Monitoring error: {e}")
            return False
    
    def store_combined_breach_data(self, employee, all_breaches, severity):
        """Store ALL breach data for employee in ONE JSON file"""
        try:
            combined_data = {
                'timestamp': datetime.now().isoformat(),
                'employee': {
                    'email': employee['email'],
                    'name': employee['name'],
                    'department': employee['department']
                },
                'summary': {
                    'total_breaches': len(all_breaches),
                    'severity': severity,
                    'breach_names': [b.get('Name', 'Unknown') for b in all_breaches]
                },
                'all_breaches': all_breaches,
                'system_info': {
                    'detected_by': 'credential_monitoring_system',
                    'version': '1.0'
                }
            }
            
            # ONE file per employee with ALL their breach data
            blob_name = f"employee_{employee['email'].replace('@', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            if self.blob_client:
                try:
                    blob_client = self.blob_client.get_blob_client(container='breach-data', blob=blob_name)
                    blob_client.upload_blob(json.dumps(combined_data, indent=2), overwrite=True)
                    logging.info(f"📁 Combined breach data stored: {blob_name}")
                except Exception as e:
                    logging.error(f"❌ Blob storage failed: {e}")
            
        except Exception as e:
            logging.error(f"Error storing combined breach data: {e}")
    
    def send_combined_alert_email(self, employee, all_breaches, severity):
        """Send ONE email with ALL breach information for employee"""
        try:
            success = self.email.send_combined_breach_alert(
                employee['email'],
                employee['name'], 
                all_breaches,
                severity
            )
            
            if success:
                logging.info(f"✅ Combined alert email sent to admin for {employee['email']}")
            else:
                logging.error(f"❌ Failed to send email for {employee['email']}")
                
        except Exception as e:
            logging.error(f"❌ Email error: {e}")
    
    def send_daily_summary(self):
        """Send daily summary"""
        try:
            summary = self.db.get_alert_summary()
            self.email.send_summary_email(summary)
            logging.info("📧 Daily summary sent")
        except Exception as e:
            logging.error(f"Summary email error: {e}")

if __name__ == "__main__":
    monitor = MonitoringService()
    monitor.run_monitoring_cycle()
