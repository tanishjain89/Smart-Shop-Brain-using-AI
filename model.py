import sqlite3
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict


DATABASE = 'database.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database with tables"""
    conn = get_db()
    cursor = conn.cursor()

    # --- USERS TABLE (RESET CLEAN) ---
    cursor.execute("DROP TABLE IF EXISTS users")
    cursor.execute('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    # --- PRODUCTS TABLE ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            cost_price REAL NOT NULL,
            selling_price REAL NOT NULL,
            current_stock INTEGER NOT NULL,
            reorder_point INTEGER DEFAULT 10,
            lead_time_days INTEGER DEFAULT 7,
            storage_cost REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # --- SALES TABLE ---
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            sale_price REAL NOT NULL,
            sale_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    ''')

    # --- DEFAULT ADMIN USER ---
    cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", ('admin', 'admin123'))

    conn.commit()
    conn.close()


def authenticate_user(username, password):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = cursor.fetchone()
    conn.close()
    return user is not None



def get_all_products():
    """Get all products"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM products ORDER BY name')
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products

def get_fast_selling_products(days=7):
    """
    Calculate and return fast-selling products based on sales velocity
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Get sales data for the last N days
    start_date = datetime.now() - timedelta(days=days)
    
    query = '''
        SELECT 
            p.id,
            p.name,
            p.category,
            p.selling_price,
            p.current_stock,
            SUM(s.quantity) as total_sold,
            COUNT(DISTINCT DATE(s.sale_date)) as days_active
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id
        WHERE s.sale_date >= ?
        GROUP BY p.id
        HAVING total_sold > 0
        ORDER BY total_sold DESC
        LIMIT 10
    '''
    
    cursor.execute(query, (start_date,))
    products = []
    
    for row in cursor.fetchall():
        product = dict(row)
        # Calculate sales velocity (units per day)
        product['velocity'] = round(product['total_sold'] / max(product['days_active'], 1), 2)
        product['revenue'] = round(product['total_sold'] * product['selling_price'], 2)
        products.append(product)
    
    conn.close()
    return products

def get_reorder_alerts():
    """
    Calculate which products need reordering based on stock levels and sales velocity
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Get products with their recent sales data
    query = '''
        SELECT 
            p.id,
            p.name,
            p.current_stock,
            p.reorder_point,
            p.lead_time_days,
            p.cost_price,
            COALESCE(SUM(s.quantity), 0) as sales_last_30_days
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id 
            AND s.sale_date >= datetime('now', '-30 days')
        GROUP BY p.id
    '''
    
    cursor.execute(query)
    alerts = []
    
    for row in cursor.fetchall():
        product = dict(row)
        
        # Calculate average daily sales
        avg_daily_sales = product['sales_last_30_days'] / 30.0
        
        # Calculate dynamic reorder point
        # Reorder Point = (Avg Daily Sales × Lead Time) + Safety Stock
        safety_stock = avg_daily_sales * 3  # 3 days of safety stock
        dynamic_reorder_point = (avg_daily_sales * product['lead_time_days']) + safety_stock
        
        # Check if current stock is below reorder point
        if product['current_stock'] <= dynamic_reorder_point:
            # Calculate recommended order quantity (EOQ simplified)
            recommended_qty = int(avg_daily_sales * (product['lead_time_days'] + 14))  # 2 weeks extra
            
            alerts.append({
                'product_id': product['id'],
                'name': product['name'],
                'current_stock': product['current_stock'],
                'reorder_point': round(dynamic_reorder_point, 0),
                'recommended_qty': recommended_qty,
                'urgency': 'HIGH' if product['current_stock'] < avg_daily_sales * 3 else 'MEDIUM',
                'daily_sales': round(avg_daily_sales, 2),
                'estimated_cost': round(recommended_qty * product['cost_price'], 2)
            })
    
    conn.close()
    # Sort by urgency and stock level
    alerts.sort(key=lambda x: (x['urgency'] == 'HIGH', -x['current_stock']), reverse=True)
    return alerts

def get_profit_killers(margin_threshold=10):
    """
    Identify products with low profit margins that are hurting overall profitability
    """
    conn = get_db()
    cursor = conn.cursor()
    
    query = '''
        SELECT 
            p.id,
            p.name,
            p.category,
            p.cost_price,
            p.selling_price,
            p.storage_cost,
            p.current_stock,
            COALESCE(SUM(s.quantity), 0) as units_sold,
            COALESCE(SUM(s.quantity * s.sale_price), 0) as revenue
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id 
            AND s.sale_date >= datetime('now', '-30 days')
        GROUP BY p.id
    '''
    
    cursor.execute(query)
    killers = []
    
    for row in cursor.fetchall():
        product = dict(row)
        
        # Calculate profit margin percentage
        margin = ((product['selling_price'] - product['cost_price']) / product['selling_price']) * 100
        
        # Calculate total profit/loss
        total_cost = product['units_sold'] * product['cost_price']
        total_storage = product['current_stock'] * product['storage_cost']
        total_profit = product['revenue'] - total_cost - total_storage
        
        if margin < margin_threshold or total_profit < 0:
            recommendation = 'DISCONTINUE' if margin < 5 else 'INCREASE PRICE' if margin < 15 else 'REDUCE STOCK'
            
            killers.append({
                'product_id': product['id'],
                'name': product['name'],
                'category': product['category'],
                'margin_percent': round(margin, 2),
                'units_sold': product['units_sold'],
                'revenue': round(product['revenue'], 2),
                'total_profit': round(total_profit, 2),
                'current_stock': product['current_stock'],
                'recommendation': recommendation,
                'potential_price': round(product['cost_price'] * 1.3, 2)  # 30% markup
            })
    
    conn.close()
    # Sort by worst performers first
    killers.sort(key=lambda x: x['margin_percent'])
    return killers

def get_price_optimization():
    """
    AI-driven price optimization recommendations
    """
    conn = get_db()
    cursor = conn.cursor()
    
    query = '''
        SELECT 
            p.id,
            p.name,
            p.cost_price,
            p.selling_price,
            AVG(s.sale_price) as avg_sale_price,
            COUNT(s.id) as sale_count,
            SUM(s.quantity) as total_quantity
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id 
            AND s.sale_date >= datetime('now', '-60 days')
        GROUP BY p.id
        HAVING sale_count > 5
    '''
    
    cursor.execute(query)
    recommendations = []
    
    for row in cursor.fetchall():
        product = dict(row)
        
        current_margin = ((product['selling_price'] - product['cost_price']) / product['selling_price']) * 100
        
        # Simple price elasticity estimation
        # If average sale price varies from listing price, there's price sensitivity
        price_variance = abs(product['avg_sale_price'] - product['selling_price'])
        
        # Recommend price based on sales volume and margin
        if current_margin < 20:
            recommended_price = product['cost_price'] * 1.35  # Target 35% margin
            action = 'INCREASE'
        elif current_margin > 50 and product['total_quantity'] < 10:
            recommended_price = product['selling_price'] * 0.9  # Reduce by 10%
            action = 'DECREASE'
        else:
            recommended_price = product['selling_price']
            action = 'MAINTAIN'
        
        if action != 'MAINTAIN':
            potential_margin = ((recommended_price - product['cost_price']) / recommended_price) * 100
            
            recommendations.append({
                'product_id': product['id'],
                'name': product['name'],
                'current_price': round(product['selling_price'], 2),
                'recommended_price': round(recommended_price, 2),
                'current_margin': round(current_margin, 2),
                'potential_margin': round(potential_margin, 2),
                'action': action,
                'price_change': round(recommended_price - product['selling_price'], 2),
                'recent_sales': product['total_quantity']
            })
    
    conn.close()
    return recommendations

def predict_sales(period='week'):
    """
    Predict sales for the next week or month using simple moving average
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Determine the lookback period
    days_back = 60  # Use 60 days of historical data
    days_forward = 7 if period == 'week' else 30
    
    query = '''
        SELECT 
            p.id,
            p.name,
            p.selling_price,
            s.sale_date,
            SUM(s.quantity) as daily_quantity
        FROM products p
        JOIN sales s ON p.id = s.product_id
        WHERE s.sale_date >= datetime('now', '-' || ? || ' days')
        GROUP BY p.id, DATE(s.sale_date)
        ORDER BY p.id, s.sale_date
    '''
    
    cursor.execute(query, (days_back,))
    
    # Organize data by product
    product_sales = defaultdict(list)
    product_info = {}
    
    for row in cursor.fetchall():
        product_id = row['id']
        product_sales[product_id].append(row['daily_quantity'])
        product_info[product_id] = {
            'name': row['name'],
            'price': row['selling_price']
        }
    
    predictions = []
    
    for product_id, sales_data in product_sales.items():
        if len(sales_data) < 7:  # Need at least a week of data
            continue
        
        # Simple moving average with trend adjustment
        recent_avg = np.mean(sales_data[-14:])  # Last 2 weeks
        overall_avg = np.mean(sales_data)
        
        # Calculate trend
        trend = (recent_avg - overall_avg) / max(overall_avg, 1)
        
        # Predict with trend adjustment
        base_prediction = recent_avg
        trend_adjusted = base_prediction * (1 + (trend * 0.5))  # Conservative trend application
        
        predicted_quantity = int(trend_adjusted * days_forward)
        predicted_revenue = predicted_quantity * product_info[product_id]['price']
        
        predictions.append({
            'product_id': product_id,
            'name': product_info[product_id]['name'],
            'period': period,
            'predicted_quantity': predicted_quantity,
            'predicted_revenue': round(predicted_revenue, 2),
            'confidence': 'HIGH' if len(sales_data) > 30 else 'MEDIUM',
            'trend': 'INCREASING' if trend > 0.1 else 'DECREASING' if trend < -0.1 else 'STABLE',
            'daily_average': round(trend_adjusted, 2)
        })
    
    conn.close()
    # Sort by predicted revenue
    predictions.sort(key=lambda x: x['predicted_revenue'], reverse=True)
    return predictions

def get_dashboard_stats():
    """
    Get overall dashboard statistics
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Total revenue today
    cursor.execute('''
        SELECT COALESCE(SUM(quantity * sale_price), 0) as revenue
        FROM sales
        WHERE DATE(sale_date) = DATE('now')
    ''')
    today_revenue = cursor.fetchone()['revenue']
    
    # Total revenue this month
    cursor.execute('''
        SELECT COALESCE(SUM(quantity * sale_price), 0) as revenue
        FROM sales
        WHERE strftime('%Y-%m', sale_date) = strftime('%Y-%m', 'now')
    ''')
    month_revenue = cursor.fetchone()['revenue']
    
    # Total products
    cursor.execute('SELECT COUNT(*) as count FROM products')
    total_products = cursor.fetchone()['count']
    
    # Low stock items
    cursor.execute('''
        SELECT COUNT(*) as count 
        FROM products 
        WHERE current_stock <= reorder_point
    ''')
    low_stock_count = cursor.fetchone()['count']
    
    # Total profit (simplified)
    cursor.execute('''
        SELECT 
            SUM(s.quantity * (s.sale_price - p.cost_price)) as profit
        FROM sales s
        JOIN products p ON s.product_id = p.id
        WHERE strftime('%Y-%m', s.sale_date) = strftime('%Y-%m', 'now')
    ''')
    month_profit = cursor.fetchone()['profit'] or 0
    
    conn.close()
    
    return {
        'today_revenue': round(today_revenue, 2),
        'month_revenue': round(month_revenue, 2),
        'month_profit': round(month_profit, 2),
        'total_products': total_products,
        'low_stock_count': low_stock_count
    }

def add_sale(product_id, quantity, sale_price=None):
    """
    Add a new sale and update inventory
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Get product info
    cursor.execute('SELECT * FROM products WHERE id = ?', (product_id,))
    product = cursor.fetchone()
    
    if not product:
        conn.close()
        return {'success': False, 'error': 'Product not found'}
    
    if product['current_stock'] < quantity:
        conn.close()
        return {'success': False, 'error': 'Insufficient stock'}
    
    # Use product selling price if not specified
    if sale_price is None:
        sale_price = product['selling_price']
    
    # Add sale
    cursor.execute('''
        INSERT INTO sales (product_id, quantity, sale_price)
        VALUES (?, ?, ?)
    ''', (product_id, quantity, sale_price))
    
    # Update stock
    cursor.execute('''
        UPDATE products 
        SET current_stock = current_stock - ?
        WHERE id = ?
    ''', (quantity, product_id))
    
    conn.commit()
    conn.close()
    
    return {'success': True, 'message': 'Sale recorded successfully'}

def add_sample_data():
    """
    Add sample products and sales data for testing
    """
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if data already exists
    cursor.execute('SELECT COUNT(*) as count FROM products')
    if cursor.fetchone()['count'] > 0:
        conn.close()
        return
    
    # Sample products
    products = [
        ('Wireless Mouse', 'Electronics', 10, 25, 150, 20, 5, 0.5),
        ('USB Cable', 'Electronics', 2, 8, 300, 50, 3, 0.1),
        ('Laptop Stand', 'Electronics', 15, 35, 45, 10, 7, 1.0),
        ('Phone Case', 'Accessories', 3, 15, 200, 30, 5, 0.2),
        ('Notebook', 'Stationery', 1, 5, 500, 100, 7, 0.05),
        ('Pen Set', 'Stationery', 2, 8, 250, 50, 5, 0.1),
        ('Desk Lamp', 'Electronics', 20, 45, 30, 8, 10, 1.5),
        ('Water Bottle', 'Accessories', 5, 18, 100, 25, 7, 0.3),
        ('Headphones', 'Electronics', 25, 60, 40, 10, 7, 1.0),
        ('Backpack', 'Accessories', 30, 70, 25, 8, 14, 2.0)
    ]
    
    cursor.executemany('''
        INSERT INTO products (name, category, cost_price, selling_price, current_stock, 
                            reorder_point, lead_time_days, storage_cost)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', products)
    
    # Generate sample sales for the last 30 days
    import random
    from datetime import datetime, timedelta
    
    cursor.execute('SELECT id, selling_price FROM products')
    product_list = cursor.fetchall()
    
    sales_data = []
    for i in range(200):  # 200 random sales
        product = random.choice(product_list)
        quantity = random.randint(1, 5)
        days_ago = random.randint(0, 30)
        sale_date = datetime.now() - timedelta(days=days_ago)
        
        sales_data.append((
            product['id'],
            quantity,
            product['selling_price'],
            sale_date
        ))
    
    cursor.executemany('''
        INSERT INTO sales (product_id, quantity, sale_price, sale_date)
        VALUES (?, ?, ?, ?)
    ''', sales_data)
    
    conn.commit()
    conn.close()
    
def register_user(username, password):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        conn.close()
        return True
    except:
        conn.close()
        return False
