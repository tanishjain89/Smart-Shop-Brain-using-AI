from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from datetime import datetime, timedelta
from model import register_user
import json
from model import (
    init_db, 
    add_sample_data, 
    get_fast_selling_products,
    get_reorder_alerts,
    get_profit_killers,
    get_price_optimization,
    predict_sales,
    get_dashboard_stats,
    add_sale,
    authenticate_user,
    get_all_products,
    get_db
)

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production-2024'

# Initialize database
init_db()

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if authenticate_user(username, password):
            session['user'] = username
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        from model import register_user
        if register_user(username, password):
            return redirect(url_for('login'))
        else:
            return render_template('register.html', error='Username already exists')

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    stats = get_dashboard_stats()
    return render_template('dashboard.html', stats=stats)

@app.route('/add_sales')
def add_sales():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    products = get_all_products()
    return render_template('add_sales.html', products=products)

@app.route('/manage_products')
def manage_products():
    if 'user' not in session:
        return redirect(url_for('login'))
    
    products = get_all_products()
    return render_template('manage_products.html', products=products)

# API Endpoints
@app.route('/api/fast-selling', methods=['GET'])
def api_fast_selling():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    days = int(request.args.get('days', 7))
    products = get_fast_selling_products(days)
    return jsonify(products)

@app.route('/api/reorder-alerts', methods=['GET'])
def api_reorder_alerts():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    alerts = get_reorder_alerts()
    return jsonify(alerts)

@app.route('/api/profit-killers', methods=['GET'])
def api_profit_killers():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    threshold = float(request.args.get('threshold', 10))
    killers = get_profit_killers(threshold)
    return jsonify(killers)

@app.route('/api/price-optimization', methods=['GET'])
def api_price_optimization():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    recommendations = get_price_optimization()
    return jsonify(recommendations)

@app.route('/api/sales-prediction', methods=['GET'])
def api_sales_prediction():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    period = request.args.get('period', 'week')  # 'week' or 'month'
    predictions = predict_sales(period)
    return jsonify(predictions)

@app.route('/api/add-sale', methods=['POST'])
def api_add_sale():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    result = add_sale(
        product_id=data['product_id'],
        quantity=data['quantity'],
        sale_price=data.get('sale_price')
    )
    return jsonify(result)

@app.route('/api/add-product', methods=['POST'])
def api_add_product():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO products (name, category, cost_price, selling_price, 
                                current_stock, reorder_point, lead_time_days, storage_cost)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['name'],
            data.get('category', ''),
            float(data['cost_price']),
            float(data['selling_price']),
            int(data['current_stock']),
            int(data.get('reorder_point', 10)),
            int(data.get('lead_time_days', 7)),
            float(data.get('storage_cost', 0))
        ))
        
        conn.commit()
        product_id = cursor.lastrowid
        conn.close()
        
        return jsonify({'success': True, 'message': 'Product added successfully', 'product_id': product_id})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/update-product', methods=['POST'])
def api_update_product():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            UPDATE products 
            SET name = ?, category = ?, cost_price = ?, selling_price = ?,
                current_stock = ?, reorder_point = ?, lead_time_days = ?, storage_cost = ?
            WHERE id = ?
        ''', (
            data['name'],
            data.get('category', ''),
            float(data['cost_price']),
            float(data['selling_price']),
            int(data['current_stock']),
            int(data.get('reorder_point', 10)),
            int(data.get('lead_time_days', 7)),
            float(data.get('storage_cost', 0)),
            int(data['product_id'])
        ))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Product updated successfully'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/delete-product', methods=['POST'])
def api_delete_product():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    product_id = data.get('product_id')
    
    if not product_id:
        return jsonify({'success': False, 'error': 'Product ID is required'})
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Delete product (we'll allow deletion even with sales for testing)
        cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
        
        if cursor.rowcount == 0:
            conn.close()
            return jsonify({'success': False, 'error': 'Product not found'})
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Product deleted successfully'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/clear-all-products', methods=['POST'])
def api_clear_all_products():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = get_db()
    cursor = conn.cursor()
    
    try:
        # Delete all sales first
        cursor.execute('DELETE FROM sales')
        # Then delete all products
        cursor.execute('DELETE FROM products')
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': 'All products cleared successfully'})
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/dashboard-stats', methods=['GET'])
def api_dashboard_stats():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    stats = get_dashboard_stats()
    return jsonify(stats)

# Initialize sample data (only run once)
@app.route('/init-sample-data')
def init_sample_data():
    add_sample_data()
    return jsonify({'message': 'Sample data added successfully'})

if __name__ == '__main__':
    # Auto-initialize sample data on first run
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM products')
        if cursor.fetchone()['count'] == 0:
            print("Initializing database with sample data...")
            add_sample_data()
            print("Sample data added successfully!")
        conn.close()
    except Exception as e:
        print(f"Note: {e}")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
