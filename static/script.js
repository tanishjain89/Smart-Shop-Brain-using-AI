// Dashboard Analytics Functions

async function loadDashboardStats() {
    try {
        const response = await fetch('/api/dashboard-stats');
        const stats = await response.json();
        
        // Update stat cards
        document.getElementById('today-revenue').textContent = `₹${stats.today_revenue}`;
        document.getElementById('month-revenue').textContent = `₹${stats.month_revenue}`;
        document.getElementById('month-profit').textContent = `₹${stats.month_profit}`;
        document.getElementById('total-products').textContent = stats.total_products;
        document.getElementById('low-stock').textContent = stats.low_stock_count;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}

async function loadFastSelling(days = 7) {
    const container = document.getElementById('fast-selling-table');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading data...</p></div>';
    
    try {
        const response = await fetch(`/api/fast-selling?days=${days}`);
        const products = await response.json();
        
        if (products.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📦</div>
                    <p>No sales data available for the selected period</p>
                </div>
            `;
            return;
        }
        
        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Category</th>
                        <th>Total Sold</th>
                        <th>Velocity (per day)</th>
                        <th>Revenue</th>
                        <th>Stock</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        products.forEach(product => {
            html += `
                <tr>
                    <td><strong>${product.name}</strong></td>
                    <td>${product.category || 'N/A'}</td>
                    <td>${product.total_sold} units</td>
                    <td><span class="badge badge-success">${product.velocity} units/day</span></td>
                    <td>₹${product.revenue}</td>
                    <td>${product.current_stock}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="error">Failed to load data</div>';
        console.error('Error:', error);
    }
}

async function loadReorderAlerts() {
    const container = document.getElementById('reorder-alerts-table');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Calculating reorder points...</p></div>';
    
    try {
        const response = await fetch('/api/reorder-alerts');
        const alerts = await response.json();
        
        if (alerts.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">✅</div>
                    <p>All products are well-stocked!</p>
                </div>
            `;
            return;
        }
        
        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Current Stock</th>
                        <th>Reorder Point</th>
                        <th>Daily Sales</th>
                        <th>Recommended Qty</th>
                        <th>Urgency</th>
                        <th>Est. Cost</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        alerts.forEach(alert => {
            const urgencyClass = alert.urgency === 'HIGH' ? 'badge-danger' : 'badge-warning';
            html += `
                <tr>
                    <td><strong>${alert.name}</strong></td>
                    <td>${alert.current_stock}</td>
                    <td>${alert.reorder_point}</td>
                    <td>${alert.daily_sales}</td>
                    <td><strong>${alert.recommended_qty}</strong></td>
                    <td><span class="badge ${urgencyClass}">${alert.urgency}</span></td>
                    <td>₹${alert.estimated_cost}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="error">Failed to load data</div>';
        console.error('Error:', error);
    }
}

async function loadProfitKillers() {
    const container = document.getElementById('profit-killers-table');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Analyzing profitability...</p></div>';
    
    try {
        const response = await fetch('/api/profit-killers?threshold=15');
        const killers = await response.json();
        
        if (killers.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">💰</div>
                    <p>All products have healthy profit margins!</p>
                </div>
            `;
            return;
        }
        
        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Category</th>
                        <th>Margin %</th>
                        <th>Units Sold</th>
                        <th>Revenue</th>
                        <th>Profit/Loss</th>
                        <th>Recommendation</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        killers.forEach(killer => {
            const profitClass = killer.total_profit >= 0 ? 'badge-success' : 'badge-danger';
            html += `
                <tr>
                    <td><strong>${killer.name}</strong></td>
                    <td>${killer.category || 'N/A'}</td>
                    <td><span class="badge ${killer.margin_percent < 10 ? 'badge-danger' : 'badge-warning'}">${killer.margin_percent}%</span></td>
                    <td>${killer.units_sold}</td>
                    <td>₹${killer.revenue}</td>
                    <td><span class="badge ${profitClass}">₹${killer.total_profit}</span></td>
                    <td><strong>${killer.recommendation}</strong><br><small>Suggested: ₹${killer.potential_price}</small></td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="error">Failed to load data</div>';
        console.error('Error:', error);
    }
}

async function loadPriceOptimization() {
    const container = document.getElementById('price-optimization-table');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Optimizing prices...</p></div>';
    
    try {
        const response = await fetch('/api/price-optimization');
        const recommendations = await response.json();
        
        if (recommendations.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">💵</div>
                    <p>Current prices are optimal!</p>
                </div>
            `;
            return;
        }
        
        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Current Price</th>
                        <th>Recommended Price</th>
                        <th>Change</th>
                        <th>Current Margin</th>
                        <th>Potential Margin</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        recommendations.forEach(rec => {
            const actionClass = rec.action === 'INCREASE' ? 'badge-success' : 'badge-warning';
            const changeClass = rec.price_change > 0 ? 'badge-success' : 'badge-danger';
            html += `
                <tr>
                    <td><strong>${rec.name}</strong></td>
                    <td>₹${rec.current_price}</td>
                    <td><strong>₹${rec.recommended_price}</strong></td>
                    <td><span class="badge ${changeClass}">${rec.price_change > 0 ? '+' : ''}₹${rec.price_change}</span></td>
                    <td>${rec.current_margin}%</td>
                    <td><strong>${rec.potential_margin}%</strong></td>
                    <td><span class="badge ${actionClass}">${rec.action}</span></td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="error">Failed to load data</div>';
        console.error('Error:', error);
    }
}

async function loadSalesPrediction(period = 'week') {
    const container = document.getElementById('prediction-table');
    container.innerHTML = '<div class="loading"><div class="spinner"></div><p>Predicting sales...</p></div>';
    
    try {
        const response = await fetch(`/api/sales-prediction?period=${period}`);
        const predictions = await response.json();
        
        if (predictions.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-state-icon">📊</div>
                    <p>Not enough historical data for predictions</p>
                </div>
            `;
            return;
        }
        
        const periodLabel = period === 'week' ? 'Next Week' : 'Next Month';
        
        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Predicted Quantity</th>
                        <th>Predicted Revenue</th>
                        <th>Daily Average</th>
                        <th>Trend</th>
                        <th>Confidence</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        predictions.forEach(pred => {
            const trendClass = pred.trend === 'INCREASING' ? 'badge-success' : 
                              pred.trend === 'DECREASING' ? 'badge-danger' : 'badge-info';
            const confClass = pred.confidence === 'HIGH' ? 'badge-success' : 'badge-warning';
            
            html += `
                <tr>
                    <td><strong>${pred.name}</strong></td>
                    <td>${pred.predicted_quantity} units</td>
                    <td><strong>₹${pred.predicted_revenue}</strong></td>
                    <td>${pred.daily_average} units/day</td>
                    <td><span class="badge ${trendClass}">${pred.trend}</span></td>
                    <td><span class="badge ${confClass}">${pred.confidence}</span></td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (error) {
        container.innerHTML = '<div class="error">Failed to load data</div>';
        console.error('Error:', error);
    }
}

// Add Sale Form
async function submitSale(event) {
    event.preventDefault();
    
    const productId = document.getElementById('product-select').value;
    const quantity = parseInt(document.getElementById('quantity').value);
    
    try {
        const response = await fetch('/api/add-sale', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                product_id: productId,
                quantity: quantity
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('Sale recorded successfully!');
            document.getElementById('sale-form').reset();
            location.reload(); // Reload to update inventory table
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to record sale');
    }
}

// Add Product Form
async function submitProduct(event) {
    event.preventDefault();
    
    const productData = {
        name: document.getElementById('product-name').value,
        category: document.getElementById('category').value,
        cost_price: parseFloat(document.getElementById('cost-price').value),
        selling_price: parseFloat(document.getElementById('selling-price').value),
        current_stock: parseInt(document.getElementById('current-stock').value),
        reorder_point: parseInt(document.getElementById('reorder-point').value) || 10
    };
    
    try {
        const response = await fetch('/api/add-product', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(productData)
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('Product added successfully!');
            document.getElementById('product-form').reset();
            location.reload(); // Reload to show new product
        } else {
            alert('Error: ' + result.error);
        }
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to add product');
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Check which page we're on and load appropriate data
    if (document.getElementById('today-revenue')) {
        loadDashboardStats();
    }
    
    if (document.getElementById('fast-selling-table')) {
        loadFastSelling();
    }
    
    if (document.getElementById('reorder-alerts-table')) {
        loadReorderAlerts();
    }
    
    if (document.getElementById('profit-killers-table')) {
        loadProfitKillers();
    }
    
    if (document.getElementById('price-optimization-table')) {
        loadPriceOptimization();
    }
    
    if (document.getElementById('prediction-table')) {
        loadSalesPrediction();
    }
    
    // Sale form
    const saleForm = document.getElementById('sale-form');
    if (saleForm) {
        saleForm.addEventListener('submit', submitSale);
    }
    
    // Product form
    const productForm = document.getElementById('product-form');
    if (productForm) {
        productForm.addEventListener('submit', submitProduct);
    }
});

// Refresh data every 30 seconds
setInterval(() => {
    if (document.getElementById('today-revenue')) {
        loadDashboardStats();
    }
}, 30000);
