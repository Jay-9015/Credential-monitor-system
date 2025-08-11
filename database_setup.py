import pyodbc
import logging

# Database configuration
DB_CONFIG = {
    'server': 'credential-monitor-server-8374.database.windows.net',
    'database': 'credential-monitoring-db',
    'username': 'sqladmin',
    'password': 'Admin23121997',
    'driver': '{ODBC Driver 18 for SQL Server}'
}

def create_connection():
    """Create database connection"""
    try:
        conn_str = f"""
        DRIVER={DB_CONFIG['driver']};
        SERVER={DB_CONFIG['server']};
        DATABASE={DB_CONFIG['database']};
        UID={DB_CONFIG['username']};
        PWD={DB_CONFIG['password']};
        Encrypt=yes;
        TrustServerCertificate=no;
        Connection Timeout=30;
        """
        return pyodbc.connect(conn_str)
    except Exception as e:
        logging.error(f"Database connection failed: {e}")
        return None

def create_tables():
    """Create all required tables"""
    conn = create_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    
    try:
        # Employees table
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='employees' AND xtype='U')
        CREATE TABLE employees (
            id INT IDENTITY(1,1) PRIMARY KEY,
            email NVARCHAR(255) UNIQUE NOT NULL,
            name NVARCHAR(255),
            department NVARCHAR(100),
            created_date DATETIME DEFAULT GETDATE(),
            status NVARCHAR(20) DEFAULT 'active'
        )
        """)
        
        # Breaches table
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='breaches' AND xtype='U')
        CREATE TABLE breaches (
            id INT IDENTITY(1,1) PRIMARY KEY,
            breach_name NVARCHAR(255) NOT NULL,
            domain NVARCHAR(255),
            breach_date DATETIME,
            added_date DATETIME,
            modified_date DATETIME,
            pwn_count INT,
            description NTEXT,
            data_classes NTEXT,
            is_verified BIT,
            is_fabricated BIT,
            is_sensitive BIT,
            is_retired BIT,
            is_spam_list BIT,
            logo_path NVARCHAR(500),
            created_date DATETIME DEFAULT GETDATE()
        )
        """)
        
        # Alerts table
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='alerts' AND xtype='U')
        CREATE TABLE alerts (
            id INT IDENTITY(1,1) PRIMARY KEY,
            employee_id INT FOREIGN KEY REFERENCES employees(id),
            breach_id INT FOREIGN KEY REFERENCES breaches(id),
            alert_type NVARCHAR(50),
            severity NVARCHAR(20),
            status NVARCHAR(20) DEFAULT 'new',
            message NTEXT,
            created_date DATETIME DEFAULT GETDATE(),
            resolved_date DATETIME,
            resolved_by NVARCHAR(255)
        )
        """)
        
        # Audit logs table
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='audit_logs' AND xtype='U')
        CREATE TABLE audit_logs (
            id INT IDENTITY(1,1) PRIMARY KEY,
            action NVARCHAR(100),
            details NTEXT,
            user_agent NVARCHAR(500),
            ip_address NVARCHAR(45),
            created_date DATETIME DEFAULT GETDATE()
        )
        """)
        
        # Employee breaches tracking table
        cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='employee_breaches' AND xtype='U')
        CREATE TABLE employee_breaches (
            id INT IDENTITY(1,1) PRIMARY KEY,
            employee_id INT FOREIGN KEY REFERENCES employees(id),
            breach_id INT FOREIGN KEY REFERENCES breaches(id),
            discovered_date DATETIME DEFAULT GETDATE(),
            notified_date DATETIME,
            status NVARCHAR(20) DEFAULT 'active'
        )
        """)
        
        conn.commit()
        print("✅ All database tables created successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()

def insert_sample_employees():
    """Insert sample employees for testing"""
    conn = create_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    
    try:
        sample_employees = [
            ('kumar.shibu.shivam@gmail.com', 'Jay Admin', 'IT Security'),
            ('test.user@company.com', 'Test User', 'Development'),
            ('security@company.com', 'Security Team', 'IT Security'),
            ('admin@company.com', 'System Admin', 'IT Operations'),
            ('sh913516@gmail.com', 'SDE', 'developer')
        ]
        
        for email, name, dept in sample_employees:
            cursor.execute("""
            IF NOT EXISTS (SELECT 1 FROM employees WHERE email = ?)
            INSERT INTO employees (email, name, department) VALUES (?, ?, ?)
            """, email, email, name, dept)
        
        conn.commit()
        print("✅ Sample employees inserted successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error inserting sample employees: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    print("Setting up credential monitoring database...")
    if create_tables():
        insert_sample_employees()
        print("🎉 Database setup completed successfully!")
    else:
        print("❌ Database setup failed!")
