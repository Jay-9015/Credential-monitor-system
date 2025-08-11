from flask import Flask, render_template, jsonify, request
import logging
from datetime import datetime, timedelta
from database_service import DatabaseService
from monitoring_service import MonitoringService
from config import Config

app = Flask(__name__)
app.config['SECRET_KEY'] = Config.APP_CONFIG['secret_key']

# Initialize services
db_service = DatabaseService()
monitoring_service = MonitoringService()

@app.route('/')
def dashboard():
    """Main dashboard page"""
    try:
        # Get dashboard statistics
        employees = db_service.get_all_employees()
        recent_alerts = db_service.get_recent_alerts(10)
        
        # Calculate statistics
        total_employees = len(employees)
        total_alerts = len(recent_alerts)
        critical_alerts = len([alert for alert in recent_alerts if alert['severity'] == 'critical'])
        
        # Get alerts from last 24 hours
        yesterday = datetime.now() - timedelta(days=1)
        recent_alerts_24h = [alert for alert in recent_alerts 
                           if alert['created_date'] > yesterday]
        
        stats = {
            'total_employees': total_employees,
            'total_alerts': total_alerts,
            'critical_alerts': critical_alerts,
            'alerts_24h': len(recent_alerts_24h),
            'system_status': 'Operational'
        }
        
        return render_template('dashboard.html', stats=stats, alerts=recent_alerts)
        
    except Exception as e:
        logging.error(f"Dashboard error: {e}")
        return render_template('error.html', error=str(e))

@app.route('/api/stats')
def api_stats():
    """API endpoint for dashboard statistics"""
    try:
        employees = db_service.get_all_employees()
        alerts = db_service.get_recent_alerts(100)
        
        # Calculate various statistics
        stats = {
            'total_employees': len(employees),
            'total_alerts': len(alerts),
            'critical_alerts': len([a for a in alerts if a['severity'] == 'critical']),
            'high_alerts': len([a for a in alerts if a['severity'] == 'high']),
            'medium_alerts': len([a for a in alerts if a['severity'] == 'medium']),
            'low_alerts': len([a for a in alerts if a['severity'] == 'low']),
            'last_update': datetime.now().isoformat()
        }
        
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/alerts')
def api_alerts():
    """API endpoint for recent alerts"""
    try:
        limit = request.args.get('limit', 20, type=int)
        alerts = db_service.get_recent_alerts(limit)
        
        # Convert datetime objects to strings
        for alert in alerts:
            if alert['created_date']:
                alert['created_date'] = alert['created_date'].isoformat()
        
        return jsonify(alerts)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/run-check')
def api_run_check():
    """API endpoint to manually trigger monitoring check"""
    try:
        success = monitoring_service.run_monitoring_cycle()
        return jsonify({'success': success, 'message': 'Monitoring check completed'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/employees')
def employees():
    """Employees management page"""
    try:
        employees_list = db_service.get_all_employees()
        return render_template('employees.html', employees=employees_list)
    except Exception as e:
        return render_template('error.html', error=str(e))

if __name__ == '__main__':
    app.run(
        host=Config.APP_CONFIG['host'],
        port=Config.APP_CONFIG['port'],
        debug=Config.APP_CONFIG['debug']
    )
