import pyodbc
import logging
import json
from datetime import datetime
from config import Config

class DatabaseService:
    def __init__(self):
        self.config = Config.DB_CONFIG
    
    def get_connection(self):
        """Create database connection"""
        try:
            conn_str = f"""
            DRIVER={self.config['driver']};
            SERVER={self.config['server']};
            DATABASE={self.config['database']};
            UID={self.config['username']};
            PWD={self.config['password']};
            Encrypt=yes;
            TrustServerCertificate=no;
            Connection Timeout=30;
            """
            return pyodbc.connect(conn_str)
        except Exception as e:
            logging.error(f"Database connection failed: {e}")
            return None
    
    def get_all_employees(self):
        """Get all active employees"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, email, name, department FROM employees WHERE status = 'active'")
            employees = cursor.fetchall()
            return [{'id': emp[0], 'email': emp[1], 'name': emp[2], 'department': emp[3]} for emp in employees]
        except Exception as e:
            logging.error(f"Error fetching employees: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def employee_already_processed(self, employee_id):
        """Check if employee already has any alert (already processed)"""
        conn = self.get_connection()
        if not conn:
            return False
        
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM alerts WHERE employee_id = ?", employee_id)
            count = cursor.fetchone()[0]
            return count > 0
        except Exception as e:
            logging.error(f"Error checking processed employee: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    
    def create_combined_alert(self, employee_id, all_breaches_data, severity):
        """Create ONE alert for employee with ALL their breaches combined"""
        conn = self.get_connection()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            
            # Check if already exists
            if self.employee_already_processed(employee_id):
                logging.info(f"Employee {employee_id} already processed")
                return None
            
            breach_count = len(all_breaches_data)
            breach_names = [breach.get('Name', 'Unknown') for breach in all_breaches_data]
            
            # Create combined message
            message = f"Employee found in {breach_count} breaches: {', '.join(breach_names[:5])}"
            if breach_count > 5:
                message += f" (+{breach_count-5} more)"
            
            # Store all breach data as JSON
            breaches_json = json.dumps(all_breaches_data)
            
            # Create the single alert with NULL breach_id (since it's a combined alert)
            cursor.execute("""
            INSERT INTO alerts (employee_id, breach_id, alert_type, severity, message, breach_data, breach_count)
            VALUES (?, NULL, ?, ?, ?, ?, ?)
            """, (employee_id, 'credential_breach_summary', severity, message, breaches_json, breach_count))
            
            conn.commit()
            cursor.execute("SELECT @@IDENTITY")
            alert_id = cursor.fetchone()[0]
            
            logging.info(f"✅ Created combined alert {alert_id} for employee {employee_id} with {breach_count} breaches")
            return alert_id
            
        except Exception as e:
            logging.error(f"Error creating combined alert: {e}")
            return None
        finally:
            cursor.close()
            conn.close()
    
    def calculate_severity(self, breach_count):
        """Calculate severity based on number of breaches"""
        if breach_count == 1:
            return 'low'
        elif breach_count == 2:
            return 'medium'
        elif breach_count >= 3:
            return 'high'
        else:
            return 'low'
    
    def get_or_create_breach(self, breach_data):
        """Get existing breach or create new one, return breach_id"""
        conn = self.get_connection()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            breach_name = breach_data.get('Name')
            
            # Check if breach already exists
            cursor.execute("SELECT id FROM breaches WHERE breach_name = ?", breach_name)
            existing = cursor.fetchone()
            
            if existing:
                return existing[0]
            
            # Insert new breach
            cursor.execute("""
            INSERT INTO breaches (breach_name, domain, breach_date, added_date, modified_date, 
                                pwn_count, description, data_classes, is_verified, is_fabricated, 
                                is_sensitive, is_retired, is_spam_list, logo_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                breach_data.get('Name'),
                breach_data.get('Domain'),
                breach_data.get('BreachDate'),
                breach_data.get('AddedDate'),
                breach_data.get('ModifiedDate'),
                breach_data.get('PwnCount'),
                breach_data.get('Description'),
                ','.join(breach_data.get('DataClasses', [])),
                breach_data.get('IsVerified'),
                breach_data.get('IsFabricated'),
                breach_data.get('IsSensitive'),
                breach_data.get('IsRetired'),
                breach_data.get('IsSpamList'),
                breach_data.get('LogoPath')
            ))
            conn.commit()
            cursor.execute("SELECT @@IDENTITY")
            breach_id = cursor.fetchone()[0]
            return breach_id
        except Exception as e:
            logging.error(f"Error getting/creating breach: {e}")
            return None
        finally:
            cursor.close()
            conn.close()
    
    def log_audit(self, action, details, user_agent='System', ip_address='127.0.0.1'):
        """Log audit entry"""
        conn = self.get_connection()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO audit_logs (action, details, user_agent, ip_address)
            VALUES (?, ?, ?, ?)
            """, (action, details, user_agent, ip_address))
            conn.commit()
            return True
        except Exception as e:
            logging.error(f"Error logging audit: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    
    def get_recent_alerts(self, limit=10):
        """Get recent alerts for dashboard"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT TOP (?) a.id, e.email, e.name, a.severity, a.status, 
                   a.created_date, a.message, a.breach_count
            FROM alerts a
            JOIN employees e ON a.employee_id = e.id
            ORDER BY a.created_date DESC
            """, limit)
            alerts = cursor.fetchall()
            return [{
                'id': alert[0], 'email': alert[1], 'name': alert[2], 
                'severity': alert[3], 'status': alert[4], 
                'created_date': alert[5], 'message': alert[6],
                'breach_count': alert[7] if alert[7] else 0
            } for alert in alerts]
        except Exception as e:
            logging.error(f"Error fetching recent alerts: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def get_alert_summary(self):
        """Get alert summary statistics"""
        conn = self.get_connection()
        if not conn:
            return {}
        
        try:
            cursor = conn.cursor()
            
            # Get total alerts (each alert represents one employee)
            cursor.execute("SELECT COUNT(*) FROM alerts")
            total_alerts = cursor.fetchone()[0]
            
            # Get alerts by severity
            cursor.execute("""
            SELECT severity, COUNT(*) as count 
            FROM alerts 
            GROUP BY severity
            """)
            severity_counts = {row[0]: row[1] for row in cursor.fetchall()}
            
            # Get total breach count across all employees
            cursor.execute("SELECT SUM(ISNULL(breach_count, 0)) FROM alerts")
            total_breaches = cursor.fetchone()[0] or 0
            
            # Get alerts in last 24 hours
            cursor.execute("""
            SELECT COUNT(*) FROM alerts 
            WHERE created_date >= DATEADD(day, -1, GETDATE())
            """)
            alerts_24h = cursor.fetchone()[0]
            
            # Get total employees
            cursor.execute("SELECT COUNT(*) FROM employees WHERE status = 'active'")
            total_employees = cursor.fetchone()[0]
            
            return {
                'total_alerts': total_alerts,
                'total_employees': total_employees,
                'affected_employees': total_alerts,  # Same as total alerts now
                'total_breaches': total_breaches,
                'high_alerts': severity_counts.get('high', 0),
                'medium_alerts': severity_counts.get('medium', 0),
                'low_alerts': severity_counts.get('low', 0),
                'alerts_24h': alerts_24h,
                'severity_breakdown': severity_counts
            }
        except Exception as e:
            logging.error(f"Error getting alert summary: {e}")
            return {}
        finally:
            cursor.close()
            conn.close()
    
    def get_employee_breach_details(self, employee_id):
        """Get detailed breach information for a specific employee"""
        conn = self.get_connection()
        if not conn:
            return None
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT breach_data, breach_count, severity, created_date
            FROM alerts 
            WHERE employee_id = ?
            """, employee_id)
            
            result = cursor.fetchone()
            if result:
                breach_data_json = result[0]
                breach_count = result[1]
                severity = result[2]
                created_date = result[3]
                
                # Parse JSON breach data
                try:
                    breach_data = json.loads(breach_data_json) if breach_data_json else []
                except:
                    breach_data = []
                
                return {
                    'breach_data': breach_data,
                    'breach_count': breach_count,
                    'severity': severity,
                    'created_date': created_date
                }
            
            return None
            
        except Exception as e:
            logging.error(f"Error getting employee breach details: {e}")
            return None
        finally:
            cursor.close()
            conn.close()
    
    def get_employee_breach_summary(self):
        """Get breach summary per employee"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT e.email, e.name, e.department, 
                   ISNULL(a.breach_count, 0) as breach_count,
                   ISNULL(a.severity, 'none') as severity,
                   a.created_date
            FROM employees e
            LEFT JOIN alerts a ON e.id = a.employee_id
            WHERE e.status = 'active'
            ORDER BY ISNULL(a.breach_count, 0) DESC, e.email
            """)
            
            results = cursor.fetchall()
            return [{
                'email': row[0],
                'name': row[1], 
                'department': row[2],
                'breach_count': row[3],
                'severity': row[4],
                'created_date': row[5]
            } for row in results]
        except Exception as e:
            logging.error(f"Error getting employee breach summary: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def cleanup_duplicate_alerts(self):
        """Clean up any duplicate alerts (shouldn't happen with new logic)"""
        conn = self.get_connection()
        if not conn:
            return 0
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            WITH CTE AS (
                SELECT id, ROW_NUMBER() OVER (
                    PARTITION BY employee_id 
                    ORDER BY created_date
                ) as rn
                FROM alerts
            )
            DELETE FROM alerts WHERE id IN (
                SELECT id FROM CTE WHERE rn > 1
            )
            """)
            deleted_count = cursor.rowcount
            conn.commit()
            if deleted_count > 0:
                logging.info(f"Cleaned up {deleted_count} duplicate alerts")
            return deleted_count
        except Exception as e:
            logging.error(f"Error cleaning duplicate alerts: {e}")
            return 0
        finally:
            cursor.close()
            conn.close()
    
    def get_breach_statistics(self):
        """Get comprehensive breach statistics"""
        conn = self.get_connection()
        if not conn:
            return {}
        
        try:
            cursor = conn.cursor()
            
            # Get total unique breaches from all alerts
            cursor.execute("""
            SELECT COUNT(DISTINCT JSON_VALUE(breach_data, '$[0].Name'))
            FROM alerts 
            WHERE breach_data IS NOT NULL
            """)
            unique_breaches = cursor.fetchone()[0] or 0
            
            # Get most common breach types
            cursor.execute("""
            SELECT TOP 5 
                JSON_VALUE(value, '$.Name') as breach_name,
                COUNT(*) as occurrence_count
            FROM alerts a
            CROSS APPLY OPENJSON(a.breach_data) 
            WHERE breach_data IS NOT NULL
            GROUP BY JSON_VALUE(value, '$.Name')
            ORDER BY occurrence_count DESC
            """)
            
            common_breaches = []
            try:
                for row in cursor.fetchall():
                    if row[0]:  # Only if breach_name is not None
                        common_breaches.append({
                            'breach_name': row[0],
                            'occurrence_count': row[1]
                        })
            except:
                pass  # Skip if JSON parsing fails
            
            return {
                'total_unique_breaches': unique_breaches,
                'most_common_breaches': common_breaches
            }
        except Exception as e:
            logging.error(f"Error getting breach statistics: {e}")
            return {'total_unique_breaches': 0, 'most_common_breaches': []}
        finally:
            cursor.close()
            conn.close()
    
    def update_alert_status(self, alert_id, new_status, resolved_by=None):
        """Update alert status (e.g., mark as resolved)"""
        conn = self.get_connection()
        if not conn:
            return False
        
        try:
            cursor = conn.cursor()
            
            if new_status == 'resolved':
                cursor.execute("""
                UPDATE alerts 
                SET status = ?, resolved_date = GETDATE(), resolved_by = ?
                WHERE id = ?
                """, new_status, resolved_by, alert_id)
            else:
                cursor.execute("""
                UPDATE alerts 
                SET status = ?
                WHERE id = ?
                """, new_status, alert_id)
            
            conn.commit()
            affected_rows = cursor.rowcount
            return affected_rows > 0
            
        except Exception as e:
            logging.error(f"Error updating alert status: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    
    def get_system_health(self):
        """Get system health and performance metrics"""
        conn = self.get_connection()
        if not conn:
            return {}
        
        try:
            cursor = conn.cursor()
            
            # Get various system metrics
            metrics = {}
            
            # Database connection test
            cursor.execute("SELECT 1")
            metrics['database_connection'] = 'healthy'
            
            # Recent activity
            cursor.execute("""
            SELECT COUNT(*) FROM audit_logs 
            WHERE created_date >= DATEADD(hour, -1, GETDATE())
            """)
            metrics['recent_activity_1h'] = cursor.fetchone()[0]
            
            # Last monitoring cycle
            cursor.execute("""
            SELECT TOP 1 created_date FROM audit_logs 
            WHERE action = 'monitoring_cycle_completed'
            ORDER BY created_date DESC
            """)
            last_cycle = cursor.fetchone()
            metrics['last_monitoring_cycle'] = last_cycle[0] if last_cycle else None
            
            # Alert trends
            cursor.execute("""
            SELECT 
                COUNT(CASE WHEN created_date >= DATEADD(day, -1, GETDATE()) THEN 1 END) as alerts_24h,
                COUNT(CASE WHEN created_date >= DATEADD(day, -7, GETDATE()) THEN 1 END) as alerts_7d,
                COUNT(*) as alerts_total
            FROM alerts
            """)
            trends = cursor.fetchone()
            if trends:
                metrics['alerts_24h'] = trends[0]
                metrics['alerts_7d'] = trends[1]
                metrics['alerts_total'] = trends[2]
            
            return metrics
            
        except Exception as e:
            logging.error(f"Error getting system health: {e}")
            return {'database_connection': 'error', 'error': str(e)}
        finally:
            cursor.close()
            conn.close()
    
    def search_employees(self, search_term):
        """Search employees by email or name"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT e.id, e.email, e.name, e.department, 
                   ISNULL(a.breach_count, 0) as breach_count,
                   ISNULL(a.severity, 'none') as severity
            FROM employees e
            LEFT JOIN alerts a ON e.id = a.employee_id
            WHERE e.status = 'active' 
            AND (e.email LIKE ? OR e.name LIKE ?)
            ORDER BY e.email
            """, f'%{search_term}%', f'%{search_term}%')
            
            results = cursor.fetchall()
            return [{
                'id': row[0],
                'email': row[1],
                'name': row[2],
                'department': row[3],
                'breach_count': row[4],
                'severity': row[5]
            } for row in results]
            
        except Exception as e:
            logging.error(f"Error searching employees: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
    
    def get_audit_logs(self, limit=50):
        """Get recent audit logs"""
        conn = self.get_connection()
        if not conn:
            return []
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT TOP (?) action, details, created_date, user_agent, ip_address
            FROM audit_logs 
            ORDER BY created_date DESC
            """, limit)
            
            logs = cursor.fetchall()
            return [{
                'action': log[0],
                'details': log[1],
                'created_date': log[2],
                'user_agent': log[3],
                'ip_address': log[4]
            } for log in logs]
            
        except Exception as e:
            logging.error(f"Error fetching audit logs: {e}")
            return []
        finally:
            cursor.close()
            conn.close()
