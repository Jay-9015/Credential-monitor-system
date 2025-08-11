import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging
from config import Config

class EmailService:
    def __init__(self):
        self.config = Config.EMAIL_CONFIG
    
    def send_combined_breach_alert(self, employee_email, employee_name, all_breaches, severity):
        """Send ONE email with ALL breaches for an employee"""
        try:
            breach_count = len(all_breaches)
            
            msg = MIMEMultipart()
            msg['From'] = self.config['username']
            msg['To'] = self.config['alert_recipient']
            msg['Subject'] = f"🚨 SECURITY ALERT: {employee_name} - {breach_count} Breach(es) - {severity.upper()} Risk"
            
            body = self._create_combined_breach_email(employee_email, employee_name, all_breaches, severity)
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port'])
            server.starttls()
            server.login(self.config['username'], self.config['password'])
            text = msg.as_string()
            server.sendmail(self.config['username'], self.config['alert_recipient'], text)
            server.quit()
            
            logging.info(f"✅ Combined breach alert sent for {employee_email}")
            return True
            
        except Exception as e:
            logging.error(f"❌ Combined alert email error: {e}")
            return False
    
    def _create_combined_breach_email(self, employee_email, employee_name, all_breaches, severity):
        """Create email body for combined breach alert"""
        severity_colors = {
            'low': '#28a745',
            'medium': '#ffc107', 
            'high': '#dc3545'
        }
        
        breach_count = len(all_breaches)
        
        # Risk descriptions
        if severity == 'low':
            risk_desc = "Low Risk - 1 breach detected"
        elif severity == 'medium':
            risk_desc = "Medium Risk - 2 breaches detected"
        else:
            risk_desc = "HIGH RISK - 3+ breaches detected"
        
        # Create breach summary table
        breach_summary = ""
        total_accounts = 0
        
        for i, breach in enumerate(all_breaches[:10], 1):  # Show max 10 breaches
            pwn_count = breach.get('PwnCount', 0)
            try:
                if isinstance(pwn_count, (int, float)) and pwn_count > 0:
                    accounts = int(pwn_count)
                    total_accounts += accounts
                    accounts_str = f"{accounts:,}"
                else:
                    accounts_str = "Unknown"
            except:
                accounts_str = "Unknown"
            
            data_classes = breach.get('DataClasses', [])
            if isinstance(data_classes, list):
                data_str = ', '.join(data_classes[:3])
                if len(data_classes) > 3:
                    data_str += f" (+{len(data_classes)-3} more)"
            else:
                data_str = str(data_classes)[:50] if data_classes else "Not specified"
            
            breach_summary += f"""
            <tr style="{'background-color: #f8f9fa;' if i % 2 == 0 else ''}">
                <td style="padding: 8px; font-weight: bold; border: 1px solid #ddd;">#{i}</td>
                <td style="padding: 8px; color: #dc3545; font-weight: bold; border: 1px solid #ddd;">{breach.get('Name', 'Unknown')}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{breach.get('Domain', 'Unknown')}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">{breach.get('BreachDate', 'Unknown')}</td>
                <td style="padding: 8px; font-weight: bold; border: 1px solid #ddd;">{accounts_str}</td>
                <td style="padding: 8px; font-size: 12px; border: 1px solid #ddd;">{data_str}</td>
            </tr>
            """
        
        if len(all_breaches) > 10:
            breach_summary += f"""
            <tr>
                <td colspan="6" style="padding: 8px; text-align: center; font-weight: bold; color: #dc3545; border: 1px solid #ddd;">
                    ... and {len(all_breaches) - 10} more breaches
                </td>
            </tr>
            """
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
            <div style="max-width: 900px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; background-color: white; box-shadow: 0 4px 8px rgba(0,0,0,0.1);">
                <div style="background-color: {severity_colors.get(severity, '#dc3545')}; color: white; padding: 25px; border-radius: 8px 8px 0 0;">
                    <h1 style="margin: 0; font-size: 28px;">🚨 CREDENTIAL BREACH ALERT</h1>
                    <p style="margin: 5px 0 0 0; font-size: 20px; font-weight: bold;">{risk_desc}</p>
                    <p style="margin: 5px 0 0 0; font-size: 18px;">Total Breaches Found: {breach_count}</p>
                </div>
                
                <div style="padding: 25px;">
                    <div style="background-color: #f8d7da; border: 1px solid #f5c6cb; border-radius: 5px; padding: 20px; margin-bottom: 25px;">
                        <h3 style="margin: 0 0 10px 0; color: #721c24; font-size: 18px;">⚠️ IMMEDIATE ACTION REQUIRED</h3>
                        <p style="margin: 0; color: #721c24; font-weight: bold; font-size: 16px;">
                            Employee credentials have been found in {breach_count} different data breaches. 
                            Risk Level: <span style="font-size: 18px;">{severity.upper()}</span>
                        </p>
                    </div>
                    
                    <h2 style="color: #333; border-bottom: 3px solid #007bff; padding-bottom: 8px; margin-bottom: 20px;">👤 Employee Information</h2>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 25px; border: 2px solid #007bff;">
                        <tr style="background-color: #007bff; color: white;">
                            <th style="padding: 15px; text-align: left; font-size: 16px;">Field</th>
                            <th style="padding: 15px; text-align: left; font-size: 16px;">Value</th>
                        </tr>
                        <tr>
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd; background-color: #f8f9fa;">Employee Name</td>
                            <td style="padding: 12px; border: 1px solid #ddd; font-size: 16px;">{employee_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd; background-color: #f8f9fa;">Email Address</td>
                            <td style="padding: 12px; color: #007bff; font-weight: bold; border: 1px solid #ddd; font-size: 16px;">{employee_email}</td>
                        </tr>
                        <tr>
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd; background-color: #f8f9fa;">Total Breaches</td>
                            <td style="padding: 12px; color: #dc3545; font-weight: bold; font-size: 20px; border: 1px solid #ddd;">{breach_count}</td>
                        </tr>
                        <tr>
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd; background-color: #f8f9fa;">Risk Level</td>
                            <td style="padding: 12px; color: {severity_colors.get(severity, '#dc3545')}; font-weight: bold; font-size: 18px; border: 1px solid #ddd;">{severity.upper()}</td>
                        </tr>
                        <tr>
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd; background-color: #f8f9fa;">Total Affected Accounts</td>
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd; font-size: 16px;">{total_accounts:,} accounts</td>
                        </tr>
                    </table>
                    
                    <h2 style="color: #333; border-bottom: 3px solid #dc3545; padding-bottom: 8px; margin-bottom: 20px;">🔍 Complete Breach Details</h2>
                    <div style="overflow-x: auto; margin-bottom: 25px;">
                        <table style="width: 100%; border-collapse: collapse; border: 2px solid #dc3545; font-size: 14px;">
                            <tr style="background-color: #dc3545; color: white;">
                                <th style="padding: 12px; text-align: left; font-weight: bold;">#</th>
                                <th style="padding: 12px; text-align: left; font-weight: bold;">Breach Name</th>
                                <th style="padding: 12px; text-align: left; font-weight: bold;">Domain</th>
                                <th style="padding: 12px; text-align: left; font-weight: bold;">Date</th>
                                <th style="padding: 12px; text-align: left; font-weight: bold;">Accounts</th>
                                <th style="padding: 12px; text-align: left; font-weight: bold;">Data Compromised</th>
                            </tr>
                            {breach_summary}
                        </table>
                    </div>
                    
                    <div style="background-color: #d1ecf1; border: 2px solid #0c5460; border-radius: 8px; padding: 25px; margin-bottom: 20px;">
                        <h3 style="margin-top: 0; color: #0c5460; font-size: 20px;">🛡️ IMMEDIATE ACTIONS REQUIRED:</h3>
                        <ol style="margin: 15px 0; color: #0c5460; line-height: 2; font-weight: bold; font-size: 15px;">
                            <li>🔒 <strong>Contact {employee_name} IMMEDIATELY</strong> at {employee_email}</li>
                            <li>🔄 <strong>Force password reset</strong> on ALL company accounts</li>
                            <li>🛡️ <strong>Enable Multi-Factor Authentication</strong> on all accounts</li>
                            <li>🔍 <strong>Monitor for suspicious activity</strong> on all systems</li>
                            <li>📋 <strong>Review access logs</strong> for unauthorized access</li>
                            <li>🚫 <strong>Consider temporarily disabling</strong> affected accounts</li>
                            <li>📚 <strong>Provide security awareness training</strong></li>
                            <li>📊 <strong>Document this incident</strong> for compliance</li>
                        </ol>
                    </div>
                    
                    <div style="background-color: #fff3cd; border: 2px solid #856404; border-radius: 8px; padding: 20px; margin-bottom: 20px;">
                        <h4 style="margin: 0 0 15px 0; color: #856404; font-size: 18px;">📊 Risk Assessment Logic:</h4>
                        <table style="width: 100%; border-collapse: collapse;">
                            <tr style="background-color: #28a745; color: white;">
                                <td style="padding: 10px; font-weight: bold;">1 Breach</td>
                                <td style="padding: 10px; font-weight: bold;">LOW RISK</td>
                            </tr>
                            <tr style="background-color: #ffc107; color: black;">
                                <td style="padding: 10px; font-weight: bold;">2 Breaches</td>
                                <td style="padding: 10px; font-weight: bold;">MEDIUM RISK</td>
                            </tr>
                            <tr style="background-color: #dc3545; color: white;">
                                <td style="padding: 10px; font-weight: bold;">3+ Breaches</td>
                                <td style="padding: 10px; font-weight: bold;">HIGH RISK</td>
                            </tr>
                        </table>
                        <p style="margin: 15px 0 0 0; color: #856404; font-weight: bold; font-size: 16px; text-align: center;">
                            This Employee: {breach_count} breaches = <span style="color: {severity_colors.get(severity, '#dc3545')}; font-size: 18px;">{severity.upper()} RISK</span>
                        </p>
                    </div>
                    
                    <div style="background-color: #e2e3e5; border: 1px solid #d6d8db; border-radius: 5px; padding: 15px;">
                        <h4 style="margin: 0 0 10px 0; color: #383d41;">📞 Next Steps:</h4>
                        <p style="margin: 0; color: #383d41; font-weight: bold;">
                            1. Contact the employee within the next hour<br>
                            2. Initiate password reset procedures<br>
                            3. Monitor systems for any suspicious activity<br>
                            4. Update security incident log<br>
                            5. Schedule follow-up security review
                        </p>
                    </div>
                </div>
                
                <div style="background-color: #6c757d; color: white; padding: 20px; border-radius: 0 0 8px 8px; text-align: center;">
                    <p style="margin: 0; font-size: 14px; line-height: 1.5;">
                        🔒 <strong>Credential Monitoring System</strong><br>
                        📅 Alert Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}<br>
                        🌐 System Status: Operational | 🔄 Auto-monitoring: Active
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def send_summary_email(self, summary_data):
        """Send daily/weekly summary email"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.config['username']
            msg['To'] = self.config['alert_recipient']
            msg['Subject'] = f"📊 Credential Monitoring Summary - {datetime.now().strftime('%Y-%m-%d')}"
            
            body = self._create_summary_email_body(summary_data)
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port'])
            server.starttls()
            server.login(self.config['username'], self.config['password'])
            text = msg.as_string()
            server.sendmail(self.config['username'], self.config['alert_recipient'], text)
            server.quit()
            
            logging.info("✅ Summary email sent successfully")
            return True
            
        except Exception as e:
            logging.error(f"❌ Error sending summary email: {e}")
            return False
    
    def _create_summary_email_body(self, summary_data):
        """Create HTML email body for summary reports"""
        total_employees = summary_data.get('total_employees', 0)
        affected_employees = summary_data.get('affected_employees', 0)
        total_breaches = summary_data.get('total_breaches', 0)
        high_alerts = summary_data.get('high_alerts', 0)
        medium_alerts = summary_data.get('medium_alerts', 0)
        low_alerts = summary_data.get('low_alerts', 0)
        system_status = summary_data.get('system_status', 'Operational')
        
        # Determine overall status color
        if high_alerts > 0:
            status_color = '#dc3545'
            status_text = 'HIGH RISK'
        elif medium_alerts > 0:
            status_color = '#ffc107'
            status_text = 'MEDIUM RISK'
        elif low_alerts > 0:
            status_color = '#28a745'
            status_text = 'LOW RISK'
        else:
            status_color = '#28a745'
            status_text = 'ALL CLEAR'
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5;">
            <div style="max-width: 700px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; background-color: white; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                <div style="background-color: #007bff; color: white; padding: 25px; border-radius: 8px 8px 0 0;">
                    <h1 style="margin: 0; font-size: 26px;">📊 Credential Monitoring Summary</h1>
                    <p style="margin: 5px 0 0 0; font-size: 18px;">Daily Security Report - {datetime.now().strftime('%Y-%m-%d')}</p>
                </div>
                
                <div style="padding: 25px;">
                    <div style="background-color: #e7f3ff; border: 2px solid {status_color}; border-radius: 8px; padding: 20px; margin-bottom: 25px; text-align: center;">
                        <h3 style="margin: 0 0 10px 0; color: #004085; font-size: 20px;">🛡️ Overall Security Status</h3>
                        <p style="margin: 0; font-size: 24px; font-weight: bold; color: {status_color};">● {status_text}</p>
                    </div>
                    
                    <h2 style="color: #333; border-bottom: 2px solid #007bff; padding-bottom: 8px; margin-bottom: 20px;">📈 Summary Statistics</h2>
                    
                    <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; margin-bottom: 25px;">
                        <div style="background-color: #f8f9fa; border: 2px solid #007bff; border-radius: 8px; padding: 20px; text-align: center;">
                            <h3 style="margin: 0; color: #007bff; font-size: 32px;">{total_employees}</h3>
                            <p style="margin: 5px 0 0 0; color: #6c757d; font-weight: bold;">Total Employees Monitored</p>
                        </div>
                        
                        <div style="background-color: #f8f9fa; border: 2px solid #dc3545; border-radius: 8px; padding: 20px; text-align: center;">
                            <h3 style="margin: 0; color: #dc3545; font-size: 32px;">{affected_employees}</h3>
                            <p style="margin: 5px 0 0 0; color: #6c757d; font-weight: bold;">Employees with Breaches</p>
                        </div>
                        
                        <div style="background-color: #f8f9fa; border: 2px solid #ffc107; border-radius: 8px; padding: 20px; text-align: center;">
                            <h3 style="margin: 0; color: #ffc107; font-size: 32px;">{total_breaches}</h3>
                            <p style="margin: 5px 0 0 0; color: #6c757d; font-weight: bold;">Total Breaches Found</p>
                        </div>
                        
                        <div style="background-color: #f8f9fa; border: 2px solid #28a745; border-radius: 8px; padding: 20px; text-align: center;">
                            <h3 style="margin: 0; color: #28a745; font-size: 32px;">{total_employees - affected_employees}</h3>
                            <p style="margin: 5px 0 0 0; color: #6c757d; font-weight: bold;">Secure Employees</p>
                        </div>
                    </div>
                    
                    <h2 style="color: #333; border-bottom: 2px solid #dc3545; padding-bottom: 8px; margin-bottom: 20px;">⚠️ Risk Breakdown</h2>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 25px; border: 1px solid #ddd;">
                        <tr style="background-color: #343a40; color: white;">
                            <th style="padding: 15px; text-align: left; font-size: 16px;">Risk Level</th>
                            <th style="padding: 15px; text-align: center; font-size: 16px;">Count</th>
                            <th style="padding: 15px; text-align: left; font-size: 16px;">Status</th>
                        </tr>
                        <tr style="background-color: #dc354540;">
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd;">🔴 HIGH RISK (3+ breaches)</td>
                            <td style="padding: 12px; text-align: center; font-weight: bold; font-size: 18px; border: 1px solid #ddd;">{high_alerts}</td>
                            <td style="padding: 12px; border: 1px solid #ddd;">{'Immediate action required' if high_alerts > 0 else 'None detected'}</td>
                        </tr>
                        <tr style="background-color: #ffc10740;">
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd;">🟡 MEDIUM RISK (2 breaches)</td>
                            <td style="padding: 12px; text-align: center; font-weight: bold; font-size: 18px; border: 1px solid #ddd;">{medium_alerts}</td>
                            <td style="padding: 12px; border: 1px solid #ddd;">{'Review required' if medium_alerts > 0 else 'None detected'}</td>
                        </tr>
                        <tr style="background-color: #28a74540;">
                            <td style="padding: 12px; font-weight: bold; border: 1px solid #ddd;">🟢 LOW RISK (1 breach)</td>
                            <td style="padding: 12px; text-align: center; font-weight: bold; font-size: 18px; border: 1px solid #ddd;">{low_alerts}</td>
                            <td style="padding: 12px; border: 1px solid #ddd;">{'Monitor closely' if low_alerts > 0 else 'None detected'}</td>
                        </tr>
                    </table>
                    
                    <div style="background-color: #d4edda; border: 2px solid #c3e6cb; border-radius: 8px; padding: 20px; margin-bottom: 20px;">
                        <h3 style="margin: 0 0 15px 0; color: #155724; font-size: 18px;">✅ System Performance</h3>
                        <ul style="margin: 0; color: #155724; line-height: 1.8; font-weight: bold;">
                            <li>🔄 All monitoring services operational</li>
                            <li>🔍 Real-time breach detection active</li>
                            <li>📧 Email notifications functioning</li>
                            <li>💾 Database and blob storage operational</li>
                            <li>🌐 API integrations working correctly</li>
                        </ul>
                    </div>
                    
                    {self._generate_summary_recommendations(high_alerts, medium_alerts, low_alerts)}
                </div>
                
                <div style="background-color: #6c757d; color: white; padding: 20px; border-radius: 0 0 8px 8px; text-align: center;">
                    <p style="margin: 0; font-size: 14px; line-height: 1.5;">
                        🔒 <strong>Credential Monitoring System</strong> - Automated Daily Report<br>
                        📅 Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}<br>
                        🔄 Next Monitoring Cycle: Every 30 minutes | 📊 Next Report: Tomorrow 09:00 UTC
                    </p>
                </div>
            </div>
        </body>
        </html>
        """
    
    def _generate_summary_recommendations(self, high_alerts, medium_alerts, low_alerts):
        """Generate recommendations section for summary email"""
        if high_alerts > 0:
            return f"""
            <div style="background-color: #f8d7da; border: 2px solid #f5c6cb; border-radius: 8px; padding: 20px;">
                <h3 style="margin: 0 0 15px 0; color: #721c24; font-size: 18px;">🚨 URGENT RECOMMENDATIONS</h3>
                <ul style="margin: 0; color: #721c24; line-height: 1.8; font-weight: bold;">
                    <li>🔒 <strong>{high_alerts} employee(s)</strong> require immediate password resets</li>
                    <li>🛡️ Enable MFA on all high-risk accounts immediately</li>
                    <li>🔍 Conduct thorough security review for affected employees</li>
                    <li>📋 Review and update incident response procedures</li>
                    <li>📚 Schedule mandatory security training</li>
                </ul>
            </div>
            """
        elif medium_alerts > 0:
            return f"""
            <div style="background-color: #fff3cd; border: 2px solid #ffeaa7; border-radius: 8px; padding: 20px;">
                <h3 style="margin: 0 0 15px 0; color: #856404; font-size: 18px;">⚠️ RECOMMENDATIONS</h3>
                <ul style="margin: 0; color: #856404; line-height: 1.8; font-weight: bold;">
                    <li>🔄 <strong>{medium_alerts} employee(s)</strong> should reset passwords within 24 hours</li>
                    <li>🛡️ Consider enabling MFA on medium-risk accounts</li>
                    <li>📋 Monitor these accounts for suspicious activity</li>
                    <li>📚 Provide security awareness guidance</li>
                </ul>
            </div>
            """
        elif low_alerts > 0:
            return f"""
            <div style="background-color: #d1ecf1; border: 2px solid #bee5eb; border-radius: 8px; padding: 20px;">
                <h3 style="margin: 0 0 15px 0; color: #0c5460; font-size: 18px;">ℹ️ RECOMMENDATIONS</h3>
                <ul style="margin: 0; color: #0c5460; line-height: 1.8; font-weight: bold;">
                    <li>🔄 <strong>{low_alerts} employee(s)</strong> should consider password updates</li>
                    <li>🔍 Monitor these accounts periodically</li>
                    <li>📚 Include in next security awareness training</li>
                </ul>
            </div>
            """
        else:
            return f"""
            <div style="background-color: #d4edda; border: 2px solid #c3e6cb; border-radius: 8px; padding: 20px;">
                <h3 style="margin: 0 0 15px 0; color: #155724; font-size: 18px;">🎉 EXCELLENT SECURITY STATUS</h3>
                <p style="margin: 0; color: #155724; font-weight: bold; line-height: 1.6;">
                    No credential breaches detected for any monitored employees. 
                    All systems secure and functioning normally. 
                    Continue regular monitoring and maintain current security practices.
                </p>
            </div>
            """
    
    def send_test_email(self):
        """Send a test email to verify email configuration"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.config['username']
            msg['To'] = self.config['alert_recipient']
            msg['Subject'] = "🧪 Credential Monitoring System - Test Email"
            
            body = f"""
            <html>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; border: 1px solid #ddd; border-radius: 8px; padding: 20px;">
                    <h2 style="color: #28a745;">✅ Email Configuration Test</h2>
                    <p>This is a test email from the Credential Monitoring System.</p>
                    <table style="border-collapse: collapse; width: 100%;">
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Configuration Status:</td>
                            <td style="padding: 8px; color: #28a745;">Working correctly ✅</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Test Time:</td>
                            <td style="padding: 8px;">{datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Sending From:</td>
                            <td style="padding: 8px;">{self.config['username']}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px; font-weight: bold;">Sending To:</td>
                            <td style="padding: 8px;">{self.config['alert_recipient']}</td>
                        </tr>
                    </table>
                    <p style="color: #28a745; font-weight: bold;">If you received this email, the system is configured properly!</p>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(body, 'html'))
            
            server = smtplib.SMTP(self.config['smtp_server'], self.config['smtp_port'])
            server.starttls()
            server.login(self.config['username'], self.config['password'])
            text = msg.as_string()
            server.sendmail(self.config['username'], self.config['alert_recipient'], text)
            server.quit()
            
            logging.info("✅ Test email sent successfully")
            return True
            
        except Exception as e:
            logging.error(f"❌ Test email failed: {e}")
            return False
