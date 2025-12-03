from flask import Flask, render_template, request, redirect, flash, url_for, session, jsonify
import csv
from datetime import datetime
import json
import os
from werkzeug.utils import secure_filename
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "your_secret_key"  # Required for flash messages and session

# File upload configuration
UPLOAD_FOLDER = 'static/images'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Email Configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'co21leenasonawane@gmail.com'
app.config['MAIL_PASSWORD'] = 'itdy ukgy axap pjdi'
app.config['MAIL_DEFAULT_SENDER'] = 'co21leenasonawane@gmail.com'
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_MAX_EMAILS'] = None
app.config['MAIL_ASCII_ATTACHMENTS'] = False

mail = Mail(app)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Load products from CSV
def load_products():
    products = {}
    try:
        with open('products.csv', mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                products[row['id']] = row
    except FileNotFoundError:
        pass
    return products

# Load orders from CSV
def load_orders():
    orders = []
    try:
        with open('orders.csv', mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    # Safely parse JSON string
                    row['items'] = json.loads(row['items'].replace("'", '"'))
                except:
                    row['items'] = []
                orders.append(row)
    except FileNotFoundError:
        # Create orders.csv with headers if it doesn't exist
        with open('orders.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['id', 'customer_name', 'customer_email', 'date', 'total', 'status', 'items'])
    return orders

# Load users from CSV
def load_users():
    users = []
    try:
        with open('users.csv', mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                # Convert row to dict with default values for missing fields
                user = {
                    'name': row.get('name', ''),
                    'address': row.get('address', ''),
                    'phone-no': row.get('phone-no', ''),
                    'gmail': row.get('gmail', ''),
                    'password': row.get('password', '')
                }
                users.append(user)
    except FileNotFoundError:
        # Create users.csv with headers if it doesn't exist
        with open('users.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['name', 'address', 'phone-no', 'gmail', 'password'])
    return users

# Admin authentication
def check_admin_auth():
    return session.get('admin_logged_in', False)

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Check if credentials match admin/admin
        if username == 'admin' and password == 'admin':
            session['admin_logged_in'] = True
            flash('Login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        
        flash('Invalid username or password!', 'danger')
        return redirect(url_for('admin_login'))
    
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin_logged_in', None)
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/admin/dashboard')
def admin_dashboard():
    if not check_admin_auth():
        return redirect(url_for('admin_login'))
    
    try:
        # Load products
        products = load_products()
        if not products:
            products = {
                '1': {
                    'id': '1',
                    'name': 'Chocolate Cake',
                    'price': 599,
                    'description': 'Rich chocolate cake with smooth chocolate ganache',
                    'image': '/static/images/chocolate-cake.jpg',
                    'weight': '1 kg',
                    'serves': 8,
                    'category': 'Chocolate Cakes'
                }
            }
        
        # Load orders
        orders = load_orders()
        
        # Add status colors if not present
        status_colors = {
            'Pending': 'warning',
            'Processing': 'info',
            'Shipped': 'primary',
            'Delivered': 'success',
            'Cancelled': 'danger'
        }
        
        for order in orders:
            order['status_color'] = status_colors.get(order['status'], 'secondary')
        
        # Load users and format data
        users = load_users()
        formatted_users = []
        for user in users:
            formatted_users.append({
                'name': user.get('name', ''),
                'email': user.get('gmail', ''),
                'phone': user.get('phone-no', ''),
                'address': user.get('address', '')
            })
        
        # Load feedback messages
        feedbacks = load_feedback()
        
        return render_template('admin_dashboard.html', 
                            products=products,
                            orders=orders,
                            users=formatted_users,
                            feedbacks=feedbacks)
                            
    except Exception as e:
        flash(f'Error loading dashboard: {str(e)}', 'danger')
        return redirect(url_for('admin_login'))

def load_customizations():
    customizations = []
    try:
        with open('customizations.csv', mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                customizations.append(row)
    except FileNotFoundError:
        # Create customizations.csv with headers if it doesn't exist
        with open('customizations.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['id', 'order_id', 'customer_name', 'details', 'status', 'date'])
    return customizations

def load_feedback():
    feedbacks = []
    try:
        with open('feedback.csv', mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                feedbacks.append(row)
    except FileNotFoundError:
        # Create feedback.csv with headers if it doesn't exist
        with open('feedback.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['id', 'name', 'email', 'phone', 'subject', 'message', 'date'])
    return feedbacks

@app.route('/admin/add_product', methods=['POST'])
def add_product():
    if not check_admin_auth():
        return redirect(url_for('admin_login'))
    
    if 'image' not in request.files:
        flash('No image file!', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    file = request.files['image']
    if file.filename == '':
        flash('No selected file!', 'danger')
        return redirect(url_for('admin_dashboard'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        
        products = load_products()
        new_id = str(len(products) + 1)
        
        new_product = {
            'id': new_id,
            'name': request.form['name'],
            'price': request.form['price'],
            'description': request.form['description'],
            'image': f'/static/images/{filename}',
            'category': request.form['category'],
            'weight': '1 kg',
            'serves': '8'
        }
        
        with open('products.csv', mode='a', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=new_product.keys())
            if file.tell() == 0:  # If file is empty, write header
                writer.writeheader()
            writer.writerow(new_product)
        
        flash('Product added successfully!', 'success')
    else:
        flash('Invalid file type!', 'danger')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_product/<product_id>', methods=['POST'])
def delete_product(product_id):
    if not check_admin_auth():
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    products = load_products()
    if product_id in products:
        # Remove product image
        image_path = os.path.join(app.root_path, products[product_id]['image'].lstrip('/'))
        if os.path.exists(image_path):
            os.remove(image_path)
        
        # Remove product from CSV
        products.pop(product_id)
        with open('products.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=['id', 'name', 'price', 'description', 'image', 'weight', 'serves', 'category'])
            writer.writeheader()
            for product in products.values():
                writer.writerow(product)
        
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': 'Product not found'}), 404

@app.route('/admin/delete_user/<email>', methods=['POST'])
def delete_user(email):
    if not check_admin_auth():
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    users = load_users()
    updated_users = [user for user in users if user['gmail'] != email]
    
    if len(updated_users) < len(users):
        with open('users.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=['name', 'address', 'phone-no', 'gmail', 'password'])
            writer.writeheader()
            writer.writerows(updated_users)
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': 'User not found'}), 404

@app.route('/admin/delete_feedback/<feedback_id>', methods=['POST'])
def delete_feedback(feedback_id):
    if not check_admin_auth():
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    feedbacks = load_feedback()
    updated_feedbacks = [f for f in feedbacks if f['id'] != feedback_id]
    
    if len(updated_feedbacks) < len(feedbacks):
        with open('feedback.csv', mode='w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=['id', 'name', 'email', 'phone', 'subject', 'message', 'date'])
            writer.writeheader()
            writer.writerows(updated_feedbacks)
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': 'Feedback not found'}), 404

@app.route('/')
def index():
    products = load_products()
    return render_template("index.html", products=products)

@app.route('/product/<product_id>')
def product_details(product_id):
    products = load_products()
    product = products.get(product_id)
    if product is None:
        flash('Product not found!', 'error')
        return redirect(url_for('index'))
    
    cart_count = len(session.get('cart', {}))
    return render_template('product_details.html', product=product, cart_count=cart_count)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'user' not in session:
        return jsonify({'success': False, 'message': 'Please login first'})
    
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Invalid request'})
        
    product_id = data.get('product_id')
    quantity = int(data.get('quantity', 1))
    
    products = load_products()
    if product_id not in products:
        return jsonify({'success': False, 'message': 'Product not found'})
    
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    price = float(products[product_id]['price'])
    
    # Convert old format to new format if necessary
    if product_id in cart and not isinstance(cart[product_id], dict):
        cart[product_id] = {
            'quantity': cart[product_id],
            'price': price
        }
    
    if product_id in cart:
        cart[product_id]['quantity'] += quantity
    else:
        cart[product_id] = {
            'quantity': quantity,
            'price': price
        }
    
    session['cart'] = cart
    session.modified = True
    
    return jsonify({
        'success': True,
        'message': 'Product added to cart successfully',
        'cart_count': len(cart)
    })

@app.route('/cart')
def view_cart():
    cart = session.get('cart', {})
    cart_items = []
    total = 0
    products = load_products()

    for product_id, item_data in cart.items():
        if product_id in products:
            product = products[product_id]
            # Handle both old and new cart data structures
            if isinstance(item_data, dict):
                quantity = item_data.get('quantity', 1)
            else:
                quantity = item_data  # Old format where item_data was just the quantity
            
            price = float(product['price'])
            item_total = price * quantity
            total += item_total

            cart_items.append({
                'id': product_id,
                'name': product['name'],
                'price': price,
                'quantity': quantity,
                'total': item_total,
                'image': product['image'],
                'category': product.get('category', '')
            })

    # Fixed charges
    delivery_fee = 50.0  # Fixed delivery fee
    tax = 100.0  # Fixed tax amount
    final_total = round(total + delivery_fee + tax, 2)  # Add fixed delivery fee and tax

    return render_template('cart.html', 
                         cart_items=cart_items,
                         delivery_fee=delivery_fee,
                         tax=tax,
                         total=final_total)

@app.route('/update_cart', methods=['POST'])
def update_cart():
    if not request.is_json:
        return jsonify({'success': False, 'error': 'Invalid request'}), 400

    data = request.get_json()
    product_id = data.get('product_id')
    quantity = int(data.get('quantity', 1))

    if 'cart' not in session or product_id not in session['cart']:
        return jsonify({'success': False, 'error': 'Item not found in cart'}), 404

    # Get the product price
    products = load_products()
    if product_id not in products:
        return jsonify({'success': False, 'error': 'Product not found'}), 404

    price = float(products[product_id]['price'])
    
    # Update cart
    cart = session['cart']
    # Convert old format to new format if necessary
    if not isinstance(cart[product_id], dict):
        cart[product_id] = {
            'quantity': cart[product_id],
            'price': price
        }
    cart[product_id]['quantity'] = quantity
    cart[product_id]['price'] = price
    session['cart'] = cart
    session.modified = True

    # Calculate new totals
    total = 0
    for item_id, item_data in cart.items():
        if item_id in products:
            item_price = float(products[item_id]['price'])
            item_quantity = item_data['quantity'] if isinstance(item_data, dict) else item_data
            total += item_price * item_quantity

    # Fixed charges
    delivery_fee = 50.0  # Fixed delivery fee
    tax = 100.0  # Fixed tax amount
    final_total = round(total + delivery_fee + tax, 2)  # Add fixed delivery fee and tax
    item_total = round(price * quantity, 2)  # Calculate individual item total

    return jsonify({
        'success': True,
        'cart_count': len(cart),
        'item_total': item_total,
        'delivery_fee': delivery_fee,
        'tax': tax,
        'total': final_total
    })

@app.route('/remove_from_cart', methods=['POST'])
def remove_from_cart():
    try:
        data = request.get_json()
        product_id = data.get('product_id')
        
        if not product_id:
            return jsonify({'success': False, 'message': 'Product ID is required'})
        
        cart = session.get('cart', {})
        
        if product_id in cart:
            del cart[product_id]
            session['cart'] = cart
            session.modified = True
            
            # Calculate updated totals
            total = 0
            products = load_products()
            for item_id, item_data in cart.items():
                if item_id in products:
                    item_price = float(products[item_id]['price'])
                    item_quantity = item_data['quantity'] if isinstance(item_data, dict) else item_data
                    total += item_price * item_quantity
            
            delivery_fee = 50.0
            tax = 100.0  # Fixed tax amount
            final_total = total + delivery_fee + tax
            
            return jsonify({
                'success': True,
                'cart_count': len(cart),
                'total': round(final_total, 2)
            })
        else:
            return jsonify({'success': False, 'message': 'Product not found in cart'})
            
    except Exception as e:
        print(f"Error removing item from cart: {str(e)}")
        return jsonify({'success': False, 'message': 'Error removing item from cart'})

@app.route('/checkout')
def checkout():
    if 'cart' not in session or not session['cart']:
        flash('Your cart is empty!', 'error')
        return redirect(url_for('view_cart'))
    
    cart = session['cart']
    cart_items = []
    total = 0
    products = load_products()

    for product_id, item_data in cart.items():
        if product_id in products:
            product = products[product_id]
            # Handle both old and new cart data structures
            if isinstance(item_data, dict):
                quantity = item_data.get('quantity', 1)
                price = float(item_data.get('price', product['price']))
            else:
                quantity = item_data  # Old format where item_data was just the quantity
                price = float(product['price'])
            
            total_price = price * quantity
            total += total_price

            cart_items.append({
                'name': product['name'],
                'quantity': quantity,
                'total': total_price
            })

    # Add delivery charge and tax
    delivery_fee = 50.0
    tax = 100.0
    final_total = total + delivery_fee + tax
    
    return render_template('checkout.html', 
                         cart_items=cart_items, 
                         subtotal=total,
                         delivery_fee=delivery_fee,
                         tax=tax,
                         total=final_total)

# Route to render the registration page
@app.route('/register')
def register():
    return render_template("register.html")

# Route to handle form submission and save to CSV
@app.route('/save_profile', methods=['POST'])
def save_profile():
    if request.method == 'POST':
        try:
            name = request.form['name']
            phone = request.form['phone']
            email = request.form['email']
            password = request.form['password']

            # Check if email already exists
            users = load_users()
            if any(user['gmail'] == email for user in users):
                flash("Email already registered. Please use a different email.", "danger")
                return redirect(url_for('register'))

            # Save data to users.csv
            with open('users.csv', mode='a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                if file.tell() == 0:  # If file is empty, write header
                    writer.writerow(['name', 'address', 'phone-no', 'gmail', 'password'])
                writer.writerow([name, '', phone, email, password])  # Empty string for address

            flash("Profile saved successfully! Please login.", "success")
            return redirect(url_for('login'))
            
        except Exception as e:
            flash(f"An error occurred: {str(e)}", "danger")
            return redirect(url_for('register'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        identifier = request.form['identifier']  # Phone or Email
        password = request.form['password']

        # Check credentials against users.csv
        with open('users.csv', mode='r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                if (row['phone-no'] == identifier or row['gmail'] == identifier) and row['password'] == password:
                    session['user'] = {
                        'name': row['name'],
                        'email': row['gmail']
                    }
                    flash("Login successful!", "success")
                    
                    # Check if there's a next parameter in the URL
                    next_url = request.args.get('next')
                    if next_url:
                        return redirect(next_url)
                    return redirect(url_for('index'))

        flash("Invalid credentials, please try again.", "danger")
        return redirect(url_for('login'))

    return render_template("login.html")

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash("You have been logged out successfully!", "success")
    return redirect(url_for('index'))

@app.route('/place_order', methods=['POST'])
def place_order():
    if not request.is_json:
        return jsonify({'success': False, 'error': 'Invalid request'}), 400

    data = request.get_json()
    cart = session.get('cart', {})
    if not cart:
        return jsonify({'success': False, 'error': 'Cart is empty'}), 400

    # Calculate order total
    total = 0
    order_items = []
    products = load_products()

    for product_id, item_data in cart.items():
        if product_id in products:
            product = products[product_id]
            # Handle both old and new cart data structures
            if isinstance(item_data, dict):
                quantity = item_data.get('quantity', 1)
                price = float(item_data.get('price', product['price']))
            else:
                quantity = item_data  # Old format where item_data was just the quantity
                price = float(product['price'])
            
            item_total = price * quantity
            total += item_total

            order_items.append({
                'name': product['name'],
                'quantity': quantity,
                'price': price,
                'total': item_total
            })

    # Add delivery charge and tax
    delivery_fee = 50.0
    tax = 100.0
    final_total = total + delivery_fee + tax

    # Generate order ID
    order_id = f"ORD{datetime.now().strftime('%Y%m%d%H%M%S')}"

    # Save order to orders.csv
    try:
        with open('orders.csv', 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                order_id,
                data['name'],
                data['email'],
                data['phone'],
                data['address'],
                json.dumps(order_items),
                final_total,
                'Pending',
                datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            ])
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

    # Send confirmation email
    try:
        msg = Message('Order Confirmation - Sweet Delights Bakery',
                    sender=app.config['MAIL_DEFAULT_SENDER'],
                    recipients=[data['email']])
        
        # Create a more detailed email body
        email_body = f"""
Dear {data['name']},
        
Thank you for choosing Sweet Delights Bakery! Your order has been successfully placed.
        
Order Details:
-------------
Order ID: {order_id}
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        
Your Order Items:
---------------
"""
        for item in order_items:
            email_body += f"- {item['name']} ({item['quantity']} x ₹{item['price']})\n"
            email_body += f"  Total: ₹{item['total']}\n\n"

        email_body += f"""
Order Summary:
-------------
Subtotal: ₹{total:.2f}
Delivery Charge: ₹{delivery_fee:.2f}
Tax: ₹{tax:.2f}
Total Amount: ₹{final_total:.2f}
        
Delivery Address:
---------------
{data['address']}
{data['city']}, {data['state']} - {data['pincode']}
        
Payment Details:
--------------
Payment Method: {data['payment_method']}
"""
        if data['payment_method'] == 'upi':
            email_body += f"UPI ID: {data['upi_id']}\n"

        email_body += """
Next Steps:
----------
1. You will receive a payment confirmation shortly
2. Our team will start preparing your order
3. You will receive updates about your order status
        
For any queries, please contact us at:
Phone: +91 95946 70239
Email: shivani08@gmail.com
        
Thank you for your business!
        
Best regards,
Kreamy World Team
"""

        msg.body = email_body
        mail.send(msg)
        print(f"Email sent successfully to {data['email']}")

    except Exception as e:
        print(f"Error sending email: {str(e)}")
        # Log the error but don't return it to the user
        return jsonify({'success': True, 'order_id': order_id, 'email_sent': False})

    # Clear cart
    session['cart'] = {}
    session.modified = True
    
    return jsonify({'success': True, 'order_id': order_id, 'email_sent': True})

@app.route('/search_products')
def search_products():
    query = request.args.get('query', '').lower()
    products = load_products()
    
    # Filter products based on search query
    filtered_products = []
    for product_id, product in products.items():
        if (query in product['name'].lower() or 
            query in product['category'].lower() or 
            query in product.get('description', '').lower()):
            filtered_product = product.copy()
            filtered_product['id'] = product_id
            filtered_products.append(filtered_product)
    
    return jsonify({'products': filtered_products})

@app.route('/contact', methods=['POST'])
def contact():
    if request.method == 'POST':
        try:
            # Get form data
            name = request.form['name']
            email = request.form['email']
            phone = request.form['phone']
            subject = request.form['subject']
            message = request.form['message']
            date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Generate a unique ID for the feedback
            feedbacks = load_feedback()
            new_id = str(len(feedbacks) + 1)
            
            # Save to feedback.csv
            with open('feedback.csv', mode='a', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                if file.tell() == 0:  # If file is empty, write header
                    writer.writerow(['id', 'name', 'email', 'phone', 'subject', 'message', 'date'])
                writer.writerow([new_id, name, email, phone, subject, message, date])
            
            flash('Thank you for your message! We will get back to you soon.', 'success')
        except Exception as e:
            flash('An error occurred while sending your message. Please try again.', 'error')
            print(f"Error saving feedback: {str(e)}")
        
        return redirect(url_for('index'))

@app.route('/admin/order/<order_id>')
def get_order_details(order_id):
    if not check_admin_auth():
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        orders = load_orders()
        order = next((order for order in orders if order['id'] == order_id), None)
        
        if order:
            return jsonify({
                'id': order['id'],
                'customer_name': order['customer_name'],
                'customer_email': order['customer_email'],
                'phone': order['phone'],
                'address': order['address'],
                'total': order['total'],
                'status': order['status'],
                'date': order['date'],
                'items': order['items']
            })
        else:
            return jsonify({'error': 'Order not found'}), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/admin/edit_product/<product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if not check_admin_auth():
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401
    
    products = load_products()
    if product_id not in products:
        return jsonify({'success': False, 'error': 'Product not found'}), 404

    if request.method == 'POST':
        try:
            # Get the existing product
            product = products[product_id]
            
            # Update product details
            product['name'] = request.form['name']
            product['price'] = request.form['price']
            product['description'] = request.form['description']
            product['category'] = request.form['category']
            
            # Handle image update if new image is provided
            if 'image' in request.files and request.files['image'].filename != '':
                file = request.files['image']
                if allowed_file(file.filename):
                    # Delete old image if it exists
                    old_image_path = os.path.join(app.root_path, product['image'].lstrip('/'))
                    if os.path.exists(old_image_path):
                        os.remove(old_image_path)
                    
                    # Save new image
                    filename = secure_filename(file.filename)
                    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                    product['image'] = f'/static/images/{filename}'
            
            # Save updated products to CSV
            with open('products.csv', mode='w', newline='', encoding='utf-8') as file:
                writer = csv.DictWriter(file, fieldnames=['id', 'name', 'price', 'description', 'image', 'weight', 'serves', 'category'])
                writer.writeheader()
                for p in products.values():
                    writer.writerow(p)
            
            return jsonify({'success': True})
            
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 500
    
    # For GET request, return product details
    return jsonify(products[product_id])

@app.route('/get_product/<product_id>')
def get_product(product_id):
    products = load_products()
    if product_id in products:
        product = products[product_id]
        return jsonify({
            'id': product_id,
            'name': product['name'],
            'price': product['price'],
            'image': product['image'],
            'category': product['category'],
            'description': product.get('description', 'No description available'),
            'weight': product.get('weight', '1 kg'),
            'serves': product.get('serves', '8')
        })
    return jsonify({'error': 'Product not found'}), 404

@app.route('/check_login')
def check_login():
    return jsonify({'logged_in': 'user' in session})

if __name__ == "__main__":
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.run(debug=True)
