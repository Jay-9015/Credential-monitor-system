
import pyodbc
conn = pyodbc.connect('''
DRIVER={ODBC Driver 18 for SQL Server};
SERVER=credential-monitor-server-8374.database.windows.net;
DATABASE=credential-monitoring-db;
UID=sqladmin;
PWD=Admin23121997;
Encrypt=yes;
TrustServerCertificate=no;
Connection Timeout=30;
''')
cursor = conn.cursor()

print('🧹 CLEANING ALL DATABASE TABLES...')

# Delete all alerts
cursor.execute('DELETE FROM alerts')
alerts_deleted = cursor.rowcount
print(f'✅ Deleted {alerts_deleted} alerts')

# Delete all employee_breaches
cursor.execute('DELETE FROM employee_breaches') 
eb_deleted = cursor.rowcount
print(f'✅ Deleted {eb_deleted} employee_breaches records')

# Delete all breaches
cursor.execute('DELETE FROM breaches')
breaches_deleted = cursor.rowcount
print(f'✅ Deleted {breaches_deleted} breaches')

# Delete all audit logs
cursor.execute('DELETE FROM audit_logs')
audit_deleted = cursor.rowcount
print(f'✅ Deleted {audit_deleted} audit logs')

cursor.execute('DELETE FROM employees')
employees_deleted = cursor.rowcount
print(f'✅ Deleted {employees_deleted} employees')

# Reset identity columns
cursor.execute('DBCC CHECKIDENT (\"alerts\", RESEED, 0)')
cursor.execute('DBCC CHECKIDENT (\"breaches\", RESEED, 0)')
cursor.execute('DBCC CHECKIDENT (\"employee_breaches\", RESEED, 0)')
cursor.execute('DBCC CHECKIDENT (\"audit_logs\", RESEED, 0)')
cursor.execute('DBCC CHECKIDENT (\"employees\", RESEED, 0)')

conn.commit()
print('🎉 DATABASE COMPLETELY CLEANED!')
print(f'📊 Total records deleted: {alerts_deleted + eb_deleted + breaches_deleted + audit_deleted}')

# Verify cleanup
cursor.execute('SELECT COUNT(*) FROM alerts')
alert_count = cursor.fetchone()[0]
cursor.execute('SELECT COUNT(*) FROM breaches')
breach_count = cursor.fetchone()[0]
cursor.execute('SELECT COUNT(*) FROM employees')
emp_count = cursor.fetchone()[0]

print(f'\\n✅ VERIFICATION:')
print(f'  - Alerts: {alert_count}')
print(f'  - Breaches: {breach_count}') 
print(f'  - Employees: {emp_count} (kept)')

conn.close()

