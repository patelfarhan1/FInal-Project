from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.utils import secure_filename
import bcrypt
import os
from datetime import datetime
from PIL import Image
import json
from decimal import Decimal  # ✅ ADDED

# =======================
# Database Imports
# =======================
from database import (
    insert_user,
    get_user_by_email,
    verify_user_login,
    get_user_by_id,
    update_user_profile,
    save_budgets,
    get_user_budgets,
    get_budget_summary,
    add_transaction,
    get_user_transactions,
    get_transactions_by_category,
    delete_transaction,
    calculate_dashboard_analytics,
    generate_budget_alerts,
    get_analysis_data,
    get_ml_insights_for_user   # ✅ NEW IMPORT
)

# =======================
# App Setup
# =======================
app = Flask(__name__)
app.secret_key = 'your_secret_key_change_this_in_production'

# =======================
# Configuration
# =======================
UPLOAD_FOLDER = 'static/uploads/profiles'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# =======================
# Helper Functions
# =======================
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_image(file_stream):
    try:
        img = Image.open(file_stream)
        img.verify()
        file_stream.seek(0)
        img = Image.open(file_stream)
        file_stream.seek(0)
        return img.format and img.format.upper() in ['JPEG', 'PNG']
    except Exception as e:
        print(f"Image validation error: {e}")
        return False

def remove_profile_file(profile_pic_path):
    """Delete old profile file if it exists under static/uploads/profiles."""
    if not profile_pic_path:
        return

    normalized = str(profile_pic_path).replace("\\", "/")
    if normalized.startswith("static/"):
        normalized = normalized[len("static/"):]

    if not normalized.startswith("uploads/profiles/"):
        return

    abs_path = os.path.join("static", normalized.replace("/", os.sep))
    if os.path.exists(abs_path):
        try:
            os.remove(abs_path)
        except OSError:
            pass

# =======================
# Routes
# =======================
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

# =======================
# Register
# =======================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')

    try:
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        occupation = request.form.get('occupation', '').strip()
        monthly_income = float(request.form.get('monthly_income', 0))
        total_budget = float(request.form.get('total_budget', 0))
        birthday = request.form.get('birthday')

        if not all([full_name, email, phone, password, occupation]):
            return jsonify({'success': False, 'message': 'All required fields must be filled'})

        if not phone.isdigit() or len(phone) != 10:
            return jsonify({'success': False, 'message': 'Phone must be exactly 10 digits'})

        if len(password) < 8:
            return jsonify({'success': False, 'message': 'Password must be at least 8 characters'})

        if not (any(c.isupper() for c in password) and any(c.islower() for c in password) and any(c.isdigit() for c in password)):
            return jsonify({'success': False, 'message': 'Password must contain uppercase, lowercase and digit'})

        if total_budget > monthly_income:
            return jsonify({'success': False, 'message': 'Budget cannot exceed monthly income'})

        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        profile_pic_path = None
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename:
                if not allowed_file(file.filename):
                    return jsonify({'success': False, 'message': 'Invalid image type'})
                if not validate_image(file.stream):
                    return jsonify({'success': False, 'message': 'Invalid image file'})

                filename = secure_filename(file.filename)
                filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                file.save(filepath)
                profile_pic_path = f"uploads/profiles/{filename}"

        if birthday:
            try:
                birthday = datetime.strptime(birthday, '%Y-%m-%d').date()
            except ValueError:
                birthday = None

        user_data = (
            full_name,
            email,
            phone,
            password_hash,
            profile_pic_path,
            monthly_income,
            total_budget,
            occupation,
            birthday
        )

        success, result = insert_user(user_data)

        if success:
            return jsonify({'success': True, 'message': 'Account created successfully! Redirecting to login...'})

        return jsonify({'success': False, 'message': result})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Registration failed: {str(e)}'})

# =======================
# Login
# =======================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        if 'user_id' in session:
            return redirect(url_for('dashboard'))
        return render_template('login.html')

    try:
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            return jsonify({'success': False, 'message': 'Email and password required'})

        success, result = verify_user_login(email, password)

        if success:
            session['user_id'] = result['user_id']
            session['user_name'] = result['full_name']
            session['user_email'] = result['email']
            return jsonify({'success': True, 'message': 'Login successful'})

        return jsonify({'success': False, 'message': result})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Login failed: {str(e)}'})

# =======================
# Dashboard
# =======================
@app.route('/dashboard')
def dashboard():
    """Enhanced dashboard with analytics"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    try:
        user = get_user_by_id(session['user_id'])
        if user is None:
            session.clear()
            return redirect(url_for('login'))

        # Convert Decimal to float for calculations
        user['monthly_income'] = float(user['monthly_income'])
        user['total_budget'] = float(user['total_budget'])

        # Get all transactions
        transactions = get_user_transactions(session['user_id'])

        # Calculate analytics
        analytics = calculate_dashboard_analytics(session['user_id'], transactions)

        # Get recent 5 transactions
        recent_transactions = transactions[:5] if len(transactions) > 0 else []

        print(f"[OK] Dashboard rendered successfully for user {session['user_id']}")

        return render_template(
            'dashboard.html',
            user=user,
            analytics=analytics,
            transactions=recent_transactions
        )

    except Exception as e:
        print(f"[ERROR] Dashboard error: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Dashboard error: {str(e)}", 500

# =======================
# Budgets
# =======================
@app.route('/budgets', methods=['GET', 'POST'])
def budgets():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = get_user_by_id(session['user_id'])
    if user is None:
        session.clear()
        return redirect(url_for('login'))

    if request.method == 'GET':
        user_budgets = get_user_budgets(session['user_id'])
        return render_template('budgets.html', user=user, budgets=user_budgets)

    try:
        budget_data = request.get_json()
        total_allocated = sum(budget_data.values())

        if total_allocated > float(user['total_budget']):
            return jsonify({
                'success': False,
                'message': f'Total allocation ₹{total_allocated:.2f} exceeds your budget ₹{float(user["total_budget"]):.2f}'
            })

        success, message = save_budgets(session['user_id'], budget_data)
        return jsonify({'success': success, 'message': message})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to save budget: {str(e)}'})

# =======================
# Add Expense
# =======================
@app.route('/add-expense', methods=['GET', 'POST'])
def add_expense():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = get_user_by_id(session['user_id'])
    if user is None:
        session.clear()
        return redirect(url_for('login'))

    if request.method == 'GET':
        budgets = get_user_budgets(session['user_id'])
        budgets_json = json.dumps(budgets, default=str)
        return render_template('add_expense.html', user=user, budgets=budgets, budgets_json=budgets_json)

    try:
        data = request.get_json()

        category = data.get('category', '')
        amount = float(data.get('amount', 0))
        description = data.get('description', '')
        expense_date = data.get('date', '')
        expense_time = data.get('time', '')

        if not all([category, amount, description, expense_date, expense_time]):
            return jsonify({'success': False, 'message': 'All fields are required'})

        if amount <= 0:
            return jsonify({'success': False, 'message': 'Amount must be greater than zero'})

        transaction_data = {
            'category': category,
            'amount': amount,
            'description': description,
            'date': expense_date,
            'time': expense_time
        }

        success, result = add_transaction(session['user_id'], transaction_data)

        if success:
            return jsonify({'success': True, 'message': 'Expense added successfully'})

        return jsonify({'success': False, 'message': result})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to add expense: {str(e)}'})

# =======================
# My Expenses
# =======================
@app.route('/my-expenses')
def my_expenses():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = get_user_by_id(session['user_id'])
    if user is None:
        session.clear()
        return redirect(url_for('login'))

    transactions = get_user_transactions(session['user_id'])
    transactions_json = json.dumps(transactions, default=str)

    return render_template(
        'my_expenses.html',
        user=user,
        transactions_json=transactions_json
    )

# =======================
# Delete Expense
# =======================
@app.route('/delete-expense', methods=['POST'])
def delete_expense():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Unauthorized'})

    try:
        data = request.get_json()
        transaction_id = data.get('transaction_id')

        if not transaction_id:
            return jsonify({'success': False, 'message': 'Transaction ID required'})

        success, message = delete_transaction(session['user_id'], transaction_id)

        return jsonify({'success': success, 'message': message})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to delete expense: {str(e)}'})

# =======================
# Alerts Page
# =======================
@app.route('/alerts')
def alerts():
    """Alerts and notifications page"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    try:
        user = get_user_by_id(session['user_id'])
        if user is None:
            session.clear()
            return redirect(url_for('login'))

        # Convert Decimal to float
        user['monthly_income'] = float(user['monthly_income'])
        user['total_budget'] = float(user['total_budget'])

        # Generate alerts
        alerts_list = generate_budget_alerts(session['user_id'])

        return render_template(
            'alerts.html',
            user=user,
            alerts=alerts_list
        )

    except Exception as e:
        print(f"[ERROR] Alerts error: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Alerts error: {str(e)}", 500

# =======================
# Analysis Page
# =======================
@app.route('/analysis')
def analysis():
    """Analysis dashboard with charts and graphs"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    try:
        user = get_user_by_id(session['user_id'])
        if user is None:
            session.clear()
            return redirect(url_for('login'))

        # Convert Decimal to float
        user['monthly_income'] = float(user['monthly_income'])
        user['total_budget'] = float(user['total_budget'])

        # Get analysis data
        analysis_data = get_analysis_data(session['user_id'])

        # Convert to JSON for JavaScript
        analysis_json = json.dumps(analysis_data, default=str)

        return render_template(
            'analysis.html',
            user=user,
            analysis_json=analysis_json
        )

    except Exception as e:
        print(f"[ERROR] Analysis error: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Analysis error: {str(e)}", 500

# =======================
# Insights Page
# =======================
@app.route('/ml-insights')
def ml_insights():
    """Insights page: forecasts, risk, clusters, rules"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    try:
        user = get_user_by_id(session['user_id'])
        if user is None:
            session.clear()
            return redirect(url_for('login'))

        # Convert Decimal to float
        user['monthly_income'] = float(user['monthly_income'])
        user['total_budget'] = float(user['total_budget'])

        # Get ML insights (implement in database.py)
        ml_insights = get_ml_insights_for_user(session['user_id'])

        # JSON for JS on the page
        ml_insights_json = json.dumps(ml_insights, default=str)

        return render_template(
            'ml_insights.html',
            user=user,
            ml_insights_json=ml_insights_json
        )

    except Exception as e:
        print(f"[ERROR] Insights error: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Insights error: {str(e)}", 500

# =======================
# Profile Page
# =======================
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = get_user_by_id(session['user_id'])
    if user is None:
        session.clear()
        return redirect(url_for('login'))

    if request.method == 'GET':
        user['monthly_income'] = float(user['monthly_income'])
        user['total_budget'] = float(user['total_budget'])

        summary = get_budget_summary(session['user_id']) or {}
        total_allocated = float(summary.get('total_allocated') or 0)
        total_spent = float(summary.get('total_spent') or 0)

        return render_template(
            'profile.html',
            user=user,
            total_allocated=total_allocated,
            total_spent=total_spent
        )

    try:
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        occupation = request.form.get('occupation', '').strip()

        monthly_income = float(request.form.get('monthly_income', 0) or 0)
        total_budget = float(request.form.get('total_budget', 0) or 0)

        birthday_str = request.form.get('birthday', '').strip()
        birthday = None
        if birthday_str:
            try:
                birthday = datetime.strptime(birthday_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'success': False, 'message': 'Invalid birthday format'})

        if not all([full_name, email, phone, occupation]):
            return jsonify({'success': False, 'message': 'All required fields must be filled'})

        if not phone.isdigit() or len(phone) != 10:
            return jsonify({'success': False, 'message': 'Phone must be exactly 10 digits'})

        if monthly_income < 0 or total_budget < 0:
            return jsonify({'success': False, 'message': 'Income and budget must be non-negative'})

        if total_budget > monthly_income:
            return jsonify({'success': False, 'message': 'Budget cannot exceed monthly income'})

        summary = get_budget_summary(session['user_id']) or {}
        allocated_total = float(summary.get('total_allocated') or 0)
        if allocated_total > total_budget:
            return jsonify({
                'success': False,
                'message': (
                    f'Current category allocations ({allocated_total:.2f}) exceed new total budget. '
                    'Please adjust budgets first.'
                )
            })

        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        password_hash = None

        if current_password or new_password:
            if not current_password or not new_password:
                return jsonify({
                    'success': False,
                    'message': 'Both current and new password are required to change password'
                })

            if not bcrypt.checkpw(current_password.encode('utf-8'), user['password_hash'].encode('utf-8')):
                return jsonify({'success': False, 'message': 'Current password is incorrect'})

            if len(new_password) < 8:
                return jsonify({'success': False, 'message': 'New password must be at least 8 characters'})

            has_upper = any(c.isupper() for c in new_password)
            has_lower = any(c.islower() for c in new_password)
            has_digit = any(c.isdigit() for c in new_password)
            if not (has_upper and has_lower and has_digit):
                return jsonify({
                    'success': False,
                    'message': 'New password must contain uppercase, lowercase and digit'
                })

            password_hash = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

        profile_pic_path = user.get('profile_pic')
        remove_profile_pic = request.form.get('remove_profile_pic', '').strip().lower() in ('1', 'true', 'on')
        if remove_profile_pic and profile_pic_path:
            remove_profile_file(profile_pic_path)
            profile_pic_path = None

        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename:
                if not allowed_file(file.filename):
                    return jsonify({'success': False, 'message': 'Invalid image type'})
                if not validate_image(file.stream):
                    return jsonify({'success': False, 'message': 'Invalid image file'})

                old_profile_pic = profile_pic_path
                filename = secure_filename(file.filename)
                filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{filename}"
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                file.save(filepath)
                profile_pic_path = f"uploads/profiles/{filename}"

                if old_profile_pic and old_profile_pic != profile_pic_path:
                    remove_profile_file(old_profile_pic)

        update_data = {
            'full_name': full_name,
            'email': email,
            'phone': phone,
            'occupation': occupation,
            'monthly_income': monthly_income,
            'total_budget': total_budget,
            'birthday': birthday,
            'profile_pic': profile_pic_path,
            'password_hash': password_hash
        }

        success, message = update_user_profile(session['user_id'], update_data)
        if success:
            session['user_name'] = full_name
            session['user_email'] = email

        return jsonify({'success': success, 'message': message})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Profile update failed: {str(e)}'})

# =======================
# Logout
# =======================
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# =======================
# Run App
# =======================
if __name__ == '__main__':
    app.run(debug=True, port=5000)
