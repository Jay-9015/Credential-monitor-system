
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

print('🔧 Adding new columns for combined approach...')

try:
    cursor.execute('ALTER TABLE alerts ADD breach_data NTEXT')
    print('✅ Added breach_data column')
except:
    print('⚠️ breach_data column already exists')

try:
    cursor.execute('ALTER TABLE alerts ADD breach_count INT DEFAULT 0')
    print('✅ Added breach_count column')
except:
    print('⚠️ breach_count column already exists')

conn.commit()
conn.close()
print('✅ Database schema updated')
