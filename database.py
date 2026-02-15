import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.naive_bayes import MultinomialNB
from sklearn.cluster import KMeans
from mlxtend.frequent_patterns import apriori, association_rules
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
import os
import warnings
import mysql.connector
from mysql.connector import pooling, Error
from dotenv import load_dotenv
from pymongo import MongoClient
from datetime import datetime, timedelta
import bcrypt
from bson.objectid import ObjectId
from collections import defaultdict

# --------------------------------------------------
# Load environment variables
# --------------------------------------------------
load_dotenv()

# --------------------------------------------------
# MySQL Configuration
# --------------------------------------------------
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '1234',
    'database': 'expense_tracker'
}

# --------------------------------------------------
# MySQL Connection Pool
# --------------------------------------------------
try:
    connection_pool = pooling.MySQLConnectionPool(
        pool_name="expense_pool",
        pool_size=5,
        pool_reset_session=True,
        **db_config
    )
    print("MySQL connection pool created successfully")
except Error as e:
    print(f"MySQL pool error: {e}")
    connection_pool = None

# --------------------------------------------------
# MongoDB Connection
# --------------------------------------------------
try:
    mongo_client = MongoClient("mongodb://localhost:27017/")
    mongo_db = mongo_client["expense_tracker"]
    transactions_collection = mongo_db["transactions"]
    print("MongoDB connected successfully")
except Exception as e:
    print(f"MongoDB connection error: {e}")
    mongo_client = None
    transactions_collection = None

# --------------------------------------------------
# MySQL Helpers
# --------------------------------------------------
def get_connection():
    """Get MySQL connection from pool"""
    try:
        if connection_pool:
            return connection_pool.get_connection()
        return mysql.connector.connect(**db_config)
    except Error as e:
        print(f"Error getting MySQL connection: {e}")
        return None

def create_database():
    """Create database if not exists"""
    try:
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='1234'
        )
        cursor = conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS expense_tracker")
        conn.commit()
        cursor.close()
        conn.close()
        print("Database ensured")
    except Error as e:
        print(f"Database creation error: {e}")

def create_tables():
    """Create required MySQL tables"""
    conn = get_connection()
    if conn is None:
        return

    cursor = conn.cursor()

    users_table = """
    CREATE TABLE IF NOT EXISTS users (
        user_id INT AUTO_INCREMENT PRIMARY KEY,
        full_name VARCHAR(100) NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        phone VARCHAR(10) NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        profile_pic VARCHAR(255),
        monthly_income DECIMAL(10,2) NOT NULL,
        total_budget DECIMAL(10,2) NOT NULL,
        occupation VARCHAR(100),
        birthday DATE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """

    budgets_table = """
    CREATE TABLE IF NOT EXISTS budgets (
        budget_id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        category_name VARCHAR(50) NOT NULL,
        allocated_amount DECIMAL(10,2) NOT NULL,
        spent_amount DECIMAL(10,2) DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
    """

    try:
        cursor.execute(users_table)
        cursor.execute(budgets_table)
        conn.commit()
        print("MySQL tables created successfully")
    except Error as e:
        print(f"Table creation error: {e}")
    finally:
        cursor.close()
        conn.close()

# --------------------------------------------------
# User Functions
# --------------------------------------------------
def insert_user(user_data):
    conn = get_connection()
    if conn is None:
        return False, "Database connection failed"

    cursor = conn.cursor()
    query = """
    INSERT INTO users
    (full_name, email, phone, password_hash, profile_pic,
     monthly_income, total_budget, occupation, birthday)
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    try:
        cursor.execute(query, user_data)
        conn.commit()
        return True, cursor.lastrowid
    except mysql.connector.IntegrityError:
        return False, "Email already exists"
    except Error as e:
        return False, str(e)
    finally:
        cursor.close()
        conn.close()

def get_user_by_email(email):
    conn = get_connection()
    if conn is None:
        return None

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email=%s", (email,))
    user = cursor.fetchone()
    user = _normalize_user_record(user)
    cursor.close()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_connection()
    if conn is None:
        return None

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
    user = cursor.fetchone()
    user = _normalize_user_record(user)
    cursor.close()
    conn.close()
    return user

def _normalize_user_record(user):
    """Normalize user fields for consistent template rendering."""
    if not user:
        return user

    profile_pic = user.get("profile_pic")
    if profile_pic:
        normalized = str(profile_pic).replace("\\", "/")
        if normalized.startswith("static/"):
            normalized = normalized[len("static/"):]
        user["profile_pic"] = normalized

    return user

def verify_user_login(email, password):
    user = get_user_by_email(email)
    if not user:
        return False, "Email not found"

    if bcrypt.checkpw(password.encode(), user["password_hash"].encode()):
        return True, user

    return False, "Incorrect password"

def update_user_profile(user_id, profile_data):
    """
    Update editable user fields.
    profile_data keys:
    full_name, email, phone, occupation, monthly_income, total_budget,
    birthday, profile_pic, password_hash (optional)
    """
    conn = get_connection()
    if conn is None:
        return False, "Database connection failed"

    cursor = conn.cursor()
    query = """
    UPDATE users
    SET full_name=%s,
        email=%s,
        phone=%s,
        occupation=%s,
        monthly_income=%s,
        total_budget=%s,
        birthday=%s,
        profile_pic=%s
    """

    values = [
        profile_data.get('full_name'),
        profile_data.get('email'),
        profile_data.get('phone'),
        profile_data.get('occupation'),
        profile_data.get('monthly_income'),
        profile_data.get('total_budget'),
        profile_data.get('birthday'),
        profile_data.get('profile_pic')
    ]

    password_hash = profile_data.get('password_hash')
    if password_hash:
        query += ", password_hash=%s"
        values.append(password_hash)

    query += " WHERE user_id=%s"
    values.append(user_id)

    try:
        cursor.execute(query, tuple(values))
        conn.commit()
        return True, "Profile updated successfully"
    except mysql.connector.IntegrityError:
        return False, "Email already exists"
    except Error as e:
        conn.rollback()
        return False, str(e)
    finally:
        cursor.close()
        conn.close()

# --------------------------------------------------
# Budget Functions (MySQL)
# --------------------------------------------------
def save_budgets(user_id, budget_data):
    conn = get_connection()
    if conn is None:
        return False, "DB error"

    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM budgets WHERE user_id=%s", (user_id,))

        query = """
        INSERT INTO budgets (user_id, category_name, allocated_amount, spent_amount)
        VALUES (%s,%s,%s,0)
        """

        for category, amount in budget_data.items():
            if amount > 0:
                cursor.execute(query, (user_id, category.capitalize(), amount))

        conn.commit()
        return True, "Budget saved"
    except Error as e:
        conn.rollback()
        return False, str(e)
    finally:
        cursor.close()
        conn.close()

def get_user_budgets(user_id):
    conn = get_connection()
    if conn is None:
        return []

    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM budgets WHERE user_id=%s ORDER BY category_name",
        (user_id,)
    )
    data = cursor.fetchall()
    cursor.close()
    conn.close()
    return data

def get_budget_summary(user_id):
    conn = get_connection()
    if conn is None:
        return None

    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT
            SUM(allocated_amount) AS total_allocated,
            SUM(spent_amount) AS total_spent,
            SUM(allocated_amount - spent_amount) AS total_remaining
        FROM budgets WHERE user_id=%s
    """, (user_id,))
    summary = cursor.fetchone()
    cursor.close()
    conn.close()
    return summary

# --------------------------------------------------
# MongoDB Transactions
# --------------------------------------------------
def add_transaction(user_id, transaction_data):
    if transactions_collection is None:
        return False, "MongoDB not connected"

    transaction = {
        "user_id": str(user_id),
        "category": transaction_data["category"],
        "amount": float(transaction_data["amount"]),
        "description": transaction_data["description"],
        "date": transaction_data["date"],
        "time": transaction_data["time"],
        "created_at": datetime.now(),
        "is_anomaly": False,
        "anomaly_score": 0.0
    }

    result = transactions_collection.insert_one(transaction)
    update_budget_spent(user_id, transaction_data["category"], transaction_data["amount"])
    return True, str(result.inserted_id)

def update_budget_spent(user_id, category, amount):
    conn = get_connection()
    if conn is None:
        return False

    cursor = conn.cursor()
    cursor.execute("""
        UPDATE budgets
        SET spent_amount = spent_amount + %s
        WHERE user_id=%s AND category_name=%s
    """, (amount, user_id, category))
    conn.commit()
    cursor.close()
    conn.close()
    return True

def get_user_transactions(user_id, limit=None):
    """Get all transactions for a user"""
    if transactions_collection is None:
        return []
    
    try:
        cursor = transactions_collection.find(
            {"user_id": str(user_id)}
        ).sort("created_at", -1)

        if limit:
            cursor = cursor.limit(limit)

        transactions = list(cursor)
        for t in transactions:
            t["_id"] = str(t["_id"])

        print(f"[OK] Found {len(transactions)} transactions for user {user_id}")
        return transactions
    except Exception as e:
        print(f"[ERROR] Error getting transactions: {e}")
        return []

def get_transactions_by_category(user_id, category):
    if transactions_collection is None:
        return []
    
    transactions = list(transactions_collection.find({
        "user_id": str(user_id),
        "category": category
    }))

    for t in transactions:
        t["_id"] = str(t["_id"])

    return transactions

def delete_transaction(user_id, transaction_id):
    """Delete a transaction and update budget"""
    if transactions_collection is None:
        return False, "MongoDB not connected"

    try:
        transaction = transactions_collection.find_one({
            "_id": ObjectId(transaction_id),
            "user_id": str(user_id)
        })

        if transaction is None:
            return False, "Transaction not found"

        result = transactions_collection.delete_one({
            "_id": ObjectId(transaction_id),
            "user_id": str(user_id)
        })

        if result.deleted_count == 0:
            return False, "Failed to delete transaction"

        connection = get_connection()
        if connection:
            cursor = connection.cursor()
            cursor.execute("""
                UPDATE budgets
                SET spent_amount = spent_amount - %s
                WHERE user_id = %s AND category_name = %s
            """, (transaction["amount"], user_id, transaction["category"]))
            connection.commit()
            cursor.close()
            connection.close()

        return True, "Transaction deleted successfully"

    except Exception as e:
        return False, str(e)

# --------------------------------------------------
# ANALYTICS FUNCTION
# --------------------------------------------------
def calculate_dashboard_analytics(user_id, transactions):
    """Calculate comprehensive dashboard analytics"""
    try:
        # Initialize analytics
        analytics = {
            'total_spent': 0.0,
            'total_transactions': len(transactions),
            'today_spent': 0.0,
            'week_spent': 0.0,
            'month_spent': 0.0,
            'category_spending': {},
            'top_categories': []
        }
        
        if not transactions:
            print(f"[WARN] No transactions found for user {user_id}")
            return analytics
        
        today = datetime.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        
        category_totals = defaultdict(float)
        
        # Process transactions
        for trans in transactions:
            amount = float(trans.get('amount', 0))
            analytics['total_spent'] += amount
            
            # Parse transaction date
            trans_date_str = trans.get('date', '')
            try:
                trans_date = datetime.strptime(trans_date_str, '%Y-%m-%d').date()
            except:
                continue
            
            # Today's spending
            if trans_date == today:
                analytics['today_spent'] += amount
            
            # Week's spending
            if trans_date >= week_ago:
                analytics['week_spent'] += amount
            
            # Month's spending
            if trans_date >= month_ago:
                analytics['month_spent'] += amount
            
            # Category spending
            category = trans.get('category', 'Other')
            category_totals[category] += amount
        
        # Category spending
        analytics['category_spending'] = dict(category_totals)
        
        # Top categories
        sorted_categories = sorted(category_totals.items(), key=lambda x: x[1], reverse=True)
        analytics['top_categories'] = sorted_categories[:5]
        
        print(
            f"[OK] Analytics: Total=INR {analytics['total_spent']:.2f}, "
            f"Transactions={analytics['total_transactions']}, Today=INR {analytics['today_spent']:.2f}"
        )
        return analytics
        
    except Exception as e:
        print(f"[ERROR] Error calculating analytics: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'total_spent': 0.0,
            'total_transactions': 0,
            'today_spent': 0.0,
            'week_spent': 0.0,
            'month_spent': 0.0,
            'category_spending': {},
            'top_categories': []
        }



# --------------------------------------------------
# ALERTS SYSTEM (ADD THIS NEW FUNCTION)
# --------------------------------------------------
def generate_budget_alerts(user_id):
    """Generate alerts for budget overruns and warnings"""
    if transactions_collection is None:
        return []
    
    try:
        alerts = []
        budgets = get_user_budgets(user_id)
        
        for budget in budgets:
            category = budget['category_name']
            allocated = float(budget['allocated_amount'])
            spent = float(budget['spent_amount'])
            
            if allocated == 0:
                continue
            
            percentage = (spent / allocated) * 100
            
            # Critical: Over 100%
            if percentage > 100:
                alerts.append({
                    'id': f"alert_{budget['budget_id']}",
                    'type': 'danger',
                    'icon': 'CRITICAL',
                    'title': f'{category} Budget Exceeded!',
                    'message': f'You have spent ₹{spent:.2f} out of ₹{allocated:.2f} ({percentage:.1f}%)',
                    'category': category,
                    'percentage': percentage,
                    'created_at': datetime.now()
                })
            
            # Warning: 80-100%
            elif percentage >= 80:
                alerts.append({
                    'id': f"alert_{budget['budget_id']}",
                    'type': 'warning',
                    'icon': 'WARNING',
                    'title': f'{category} Budget Warning',
                    'message': f'You have used {percentage:.1f}% of your {category} budget (₹{spent:.2f}/₹{allocated:.2f})',
                    'category': category,
                    'percentage': percentage,
                    'created_at': datetime.now()
                })
            
            # Info: 50-80%
            elif percentage >= 50:
                alerts.append({
                    'id': f"alert_{budget['budget_id']}",
                    'type': 'info',
                    'icon': 'INFO',
                    'title': f'{category} Budget Update',
                    'message': f'You have used {percentage:.1f}% of your {category} budget',
                    'category': category,
                    'percentage': percentage,
                    'created_at': datetime.now()
                })
        
        # Check for high daily spending
        today = datetime.now().date()
        today_transactions = list(transactions_collection.find({
            'user_id': str(user_id),
            'date': today.strftime('%Y-%m-%d')
        }))
        
        if today_transactions:
            today_total = sum(float(t['amount']) for t in today_transactions)
            user = get_user_by_id(user_id)
            daily_average = float(user['monthly_income']) / 30
            
            if today_total > daily_average * 1.5:
                alerts.append({
                    'id': 'alert_daily_spending',
                    'type': 'warning',
                    'icon': 'NOTICE',
                    'title': 'High Daily Spending',
                    'message': f'Today\'s spending (₹{today_total:.2f}) is higher than your daily average',
                    'category': 'Daily',
                    'percentage': (today_total / daily_average) * 100,
                    'created_at': datetime.now()
                })
        
        # Sort by severity: danger > warning > info
        severity_order = {'danger': 0, 'warning': 1, 'info': 2}
        alerts.sort(key=lambda x: severity_order[x['type']])
        
        print(f"[OK] Generated {len(alerts)} alerts for user {user_id}")
        return alerts
        
    except Exception as e:
        print(f"[ERROR] Error generating alerts: {str(e)}")
        import traceback
        traceback.print_exc()
        return []


# --------------------------------------------------
# ANALYSIS DATA FUNCTIONS (ADD THIS NEW FUNCTION)
# --------------------------------------------------
def get_analysis_data(user_id):
    """Build descriptive analysis payload for charts, EDA cards, and recommendations."""
    empty_payload = {
        'daily_spending': [],
        'weekly_spending': [],
        'monthly_spending': [],
        'category_breakdown': [],
        'budget_vs_actual': [],
        'top_categories': [],
        'daily_heatmap': [],
        'insights': {
            'pattern': 'Add expenses to unlock spending pattern insights.',
            'prediction': 'Not enough historical data to estimate future spending.',
            'recommendation': 'Start with daily expense tracking to get recommendations.'
        },
        'stats': {
            'avg_daily': 0.0,
            'avg_weekly': 0.0,
            'highest_category': '-',
            'budget_efficiency': 0.0,
            'budget_utilization': 0.0,
            'total_spent': 0.0,
            'projected_monthly': 0.0
        }
    }

    if transactions_collection is None:
        return empty_payload

    try:
        transactions = get_user_transactions(user_id)
        if not transactions:
            return empty_payload

        records = []
        for trans in transactions:
            date_str = trans.get('date')
            category = str(trans.get('category', 'Miscellaneous') or 'Miscellaneous').strip()
            try:
                tx_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                amount = float(trans.get('amount', 0) or 0)
            except Exception:
                continue

            if amount < 0:
                continue

            records.append({
                'date': tx_date,
                'amount': amount,
                'category': category
            })

        if not records:
            return empty_payload

        df = pd.DataFrame(records).sort_values('date')
        anchor_date = df['date'].max()
        first_date = df['date'].min()
        latest_window_start = anchor_date - timedelta(days=29)

        daily_totals = df.groupby('date')['amount'].sum().to_dict()
        category_totals = (
            df.groupby('category')['amount']
            .sum()
            .sort_values(ascending=False)
            .to_dict()
        )

        daily_spending = []
        current_day = latest_window_start
        while current_day <= anchor_date:
            daily_spending.append({
                'date': current_day.strftime('%Y-%m-%d'),
                'amount': float(daily_totals.get(current_day, 0.0))
            })
            current_day += timedelta(days=1)

        weekly_spending = []
        anchor_week_start = anchor_date - timedelta(days=anchor_date.weekday())
        for i in range(11, -1, -1):
            week_start = anchor_week_start - timedelta(weeks=i)
            week_end = week_start + timedelta(days=6)
            mask = (df['date'] >= week_start) & (df['date'] <= week_end)
            week_total = float(df.loc[mask, 'amount'].sum())
            weekly_spending.append({
                'week': week_start.strftime('%d %b'),
                'amount': week_total
            })

        month_end = pd.Period(anchor_date, freq='M')
        month_range = pd.period_range(end=month_end, periods=12, freq='M')
        month_totals = (
            df.assign(month=df['date'].apply(lambda d: pd.Period(d, freq='M')))
            .groupby('month')['amount']
            .sum()
            .to_dict()
        )
        monthly_spending = [
            {
                'month': month.strftime('%b %Y'),
                'amount': float(month_totals.get(month, 0.0))
            }
            for month in month_range
        ]

        category_breakdown = [
            {'category': category, 'amount': float(amount)}
            for category, amount in category_totals.items()
        ]
        top_categories = category_breakdown[:8]

        budgets = get_user_budgets(user_id) or []
        budget_map = {
            str(row.get('category_name', 'Miscellaneous')).strip(): float(row.get('allocated_amount', 0) or 0)
            for row in budgets
        }

        all_categories = sorted(set(list(budget_map.keys()) + list(category_totals.keys())))
        budget_vs_actual = []
        for category in all_categories:
            budget_amount = float(budget_map.get(category, 0.0))
            spent_amount = float(category_totals.get(category, 0.0))
            utilization = (spent_amount / budget_amount * 100.0) if budget_amount > 0 else 0.0
            budget_vs_actual.append({
                'category': category,
                'budget': budget_amount,
                'actual': spent_amount,
                'variance': budget_amount - spent_amount,
                'utilization': utilization
            })
        budget_vs_actual.sort(key=lambda row: row['actual'], reverse=True)

        heatmap_start = anchor_date - timedelta(days=34)
        daily_heatmap = []
        current_day = heatmap_start
        while current_day <= anchor_date:
            daily_heatmap.append({
                'date': current_day.strftime('%Y-%m-%d'),
                'amount': float(daily_totals.get(current_day, 0.0)),
                'weekday': current_day.strftime('%a')
            })
            current_day += timedelta(days=1)

        total_spent = float(df['amount'].sum())
        avg_daily = float(np.mean([item['amount'] for item in daily_spending])) if daily_spending else 0.0
        avg_weekly = float(np.mean([item['amount'] for item in weekly_spending])) if weekly_spending else 0.0
        highest_category = top_categories[0]['category'] if top_categories else '-'

        user = get_user_by_id(user_id) or {}
        total_budget = float(user.get('total_budget', 0) or 0)
        budget_utilization = (total_spent / total_budget * 100.0) if total_budget > 0 else 0.0
        budget_efficiency = max(0.0, 100.0 - max(0.0, budget_utilization - 100.0))
        budget_efficiency = min(budget_efficiency, 100.0)

        projected_monthly = 0.0
        prediction_text = 'Not enough historical data to estimate future spending.'
        if len(daily_spending) >= 7:
            y_values = np.array([row['amount'] for row in daily_spending], dtype=float)
            x_values = np.arange(len(y_values), dtype=float).reshape(-1, 1)
            model = LinearRegression()
            model.fit(x_values, y_values)
            future_x = np.arange(len(y_values), len(y_values) + 30, dtype=float).reshape(-1, 1)
            future_pred = np.clip(model.predict(future_x), 0.0, None)
            projected_monthly = float(future_pred.sum())
            prediction_text = (
                f"Projected next 30-day spending is INR {projected_monthly:.2f} "
                f"based on your recent trend."
            )

        if top_categories:
            top_category = top_categories[0]
            top_share = (top_category['amount'] / total_spent * 100.0) if total_spent > 0 else 0.0
            pattern_text = (
                f"{top_category['category']} is your top category at {top_share:.1f}% "
                "of total spend."
            )
        else:
            pattern_text = "No category trend yet."

        if total_budget <= 0:
            recommendation = "Set a monthly budget to receive budget risk recommendations."
        elif budget_utilization > 100:
            recommendation = "You are above budget. Reduce discretionary categories this month."
        elif budget_utilization > 85:
            recommendation = "Budget usage is high. Keep tighter control on non-essential spending."
        elif top_categories and (top_categories[0]['amount'] / total_spent) > 0.4:
            recommendation = (
                f"Consider trimming {top_categories[0]['category']} by 10-15% to improve savings."
            )
        else:
            recommendation = "Spending is balanced. Maintain this pattern and review weekly."

        return {
            'daily_spending': daily_spending,
            'weekly_spending': weekly_spending,
            'monthly_spending': monthly_spending,
            'category_breakdown': category_breakdown,
            'budget_vs_actual': budget_vs_actual,
            'top_categories': top_categories,
            'daily_heatmap': daily_heatmap,
            'insights': {
                'pattern': pattern_text,
                'prediction': prediction_text,
                'recommendation': recommendation
            },
            'stats': {
                'avg_daily': avg_daily,
                'avg_weekly': avg_weekly,
                'highest_category': highest_category,
                'budget_efficiency': budget_efficiency,
                'budget_utilization': budget_utilization,
                'total_spent': total_spent,
                'projected_monthly': projected_monthly,
                'tracking_days': (anchor_date - first_date).days + 1
            }
        }

    except Exception as e:
        print(f"[ERROR] Error getting analysis data: {str(e)}")
        import traceback
        traceback.print_exc()
        return empty_payload

# --------------------------------------------------
# ML INSIGHTS HELPERS
# --------------------------------------------------
def _get_user_transaction_frame(user_id, transactions=None):
    """Return normalized transaction DataFrame for modeling."""
    if transactions is None:
        transactions = get_user_transactions(user_id)
    if not transactions:
        return pd.DataFrame(columns=['date', 'amount', 'category', 'description'])

    records = []
    for trans in transactions:
        try:
            tx_date = pd.to_datetime(trans.get('date'), format='%Y-%m-%d', errors='coerce')
            amount = float(trans.get('amount', 0) or 0)
            if pd.isna(tx_date) or amount < 0:
                continue
            records.append({
                'date': tx_date.normalize(),
                'amount': amount,
                'category': str(trans.get('category', 'Miscellaneous') or 'Miscellaneous').strip(),
                'description': str(trans.get('description', '') or '').strip()
            })
        except Exception:
            continue

    if not records:
        return pd.DataFrame(columns=['date', 'amount', 'category', 'description'])

    return pd.DataFrame(records).sort_values('date').reset_index(drop=True)


def get_user_daily_spending_df(user_id, transactions=None):
    """Return DataFrame with columns: date, amount (daily totals)."""
    tx_df = _get_user_transaction_frame(user_id, transactions=transactions)
    if tx_df.empty:
        return pd.DataFrame(columns=['date', 'amount'])

    daily_df = (
        tx_df.groupby('date', as_index=False)['amount']
        .sum()
        .sort_values('date')
        .reset_index(drop=True)
    )
    return daily_df


def get_user_monthly_spending_df(user_id, transactions=None):
    """Return DataFrame with monthly totals for one user."""
    daily_df = get_user_daily_spending_df(user_id, transactions=transactions)
    if daily_df.empty:
        return pd.DataFrame(columns=['year_month', 'total_spent'])

    daily_df['year_month'] = daily_df['date'].dt.to_period('M')
    monthly_df = (
        daily_df.groupby('year_month', as_index=False)['amount']
        .sum()
        .rename(columns={'amount': 'total_spent'})
        .sort_values('year_month')
    )
    monthly_df['year_month'] = monthly_df['year_month'].astype(str)
    return monthly_df


def get_user_category_suggestion(user_id, description_text, transactions=None):
    """
    Suggest a likely category from description text using a per-user
    Multinomial Naive Bayes model trained on past transactions.
    """
    try:
        if not description_text:
            return {'label': 'No description', 'confidence': 0.0}

        if transactions is None:
            transactions = get_user_transactions(user_id)

        texts = []
        labels = []
        for t in transactions:
            desc = str(t.get('description', '') or '').strip()
            cat = str(t.get('category', '') or '').strip()
            if desc and cat:
                texts.append(desc)
                labels.append(cat)

        if len(texts) < 5 or len(set(labels)) < 2:
            return {'label': 'Not enough data', 'confidence': 0.0}

        vectorizer = TfidfVectorizer(stop_words='english')
        X = vectorizer.fit_transform(texts)

        model = MultinomialNB()
        model.fit(X, labels)

        x_query = vectorizer.transform([description_text])
        probs = model.predict_proba(x_query)[0]
        best_idx = int(np.argmax(probs))
        return {
            'label': str(model.classes_[best_idx]),
            'confidence': float(probs[best_idx])
        }
    except Exception:
        return {'label': 'Not enough data', 'confidence': 0.0}


def get_ml_insights_for_user(user_id):
    """
    Main function called by /ml-insights route.
    Returns a dict with:
    - forecast: list of {date, actual, predicted}
    - risk: {label, probability}
    - cluster: {label}
    - rules: [ {antecedent, consequent, support, confidence} ]
    - category_suggestion: {label, confidence}
    """
    try:
        user = get_user_by_id(user_id)
        if not user:
            return {
                'models_used': [],
                'forecast': [],
                'descriptive': {},
                'predictive': {},
                'risk': {'label': 'Unknown', 'probability': 0.0},
                'cluster': {'label': 'Unknown'},
                'rules': [],
                'category_suggestion': {'label': 'Unknown', 'confidence': 0.0}
            }

        total_budget = float(user.get('total_budget', 0) or 0)
        transactions = get_user_transactions(user_id)
        tx_df = _get_user_transaction_frame(user_id, transactions=transactions)
        if tx_df.empty:
            return {
                'models_used': [
                    'Linear Regression',
                    'Polynomial Regression',
                    'Random Forest',
                    'K-Means',
                    'Apriori',
                    'Naive Bayes'
                ],
                'forecast': [],
                'descriptive': {
                    'total_spent': 0.0,
                    'transaction_count': 0,
                    'avg_transaction': 0.0,
                    'avg_daily': 0.0,
                    'top_categories': [],
                    'monthly_history': [],
                    'trend': 'No data'
                },
                'predictive': {
                    'next_30_days_total': 0.0,
                    'expected_budget_gap': total_budget,
                    'category_forecast': []
                },
                'risk': {'label': 'Not enough data', 'probability': 0.0},
                'cluster': {'label': 'Not enough data'},
                'rules': [],
                'category_suggestion': {'label': 'Not enough data', 'confidence': 0.0}
            }

        total_spent = float(tx_df['amount'].sum())
        tx_count = int(len(tx_df))
        avg_tx = float(tx_df['amount'].mean()) if tx_count else 0.0

        daily_df = (
            tx_df.groupby('date', as_index=False)['amount']
            .sum()
            .sort_values('date')
            .reset_index(drop=True)
        )
        avg_daily = float(daily_df['amount'].mean()) if not daily_df.empty else 0.0

        category_totals = (
            tx_df.groupby('category')['amount']
            .sum()
            .sort_values(ascending=False)
        )
        top_categories = [
            {'category': category, 'amount': float(amount)}
            for category, amount in category_totals.head(8).items()
        ]

        monthly_df = get_user_monthly_spending_df(user_id, transactions=transactions)
        monthly_history = [
            {'month': row['year_month'], 'amount': float(row['total_spent'])}
            for _, row in monthly_df.iterrows()
        ]

        trend_label = 'Stable'
        if len(monthly_df) >= 2:
            y_hist = monthly_df['total_spent'].astype(float).values
            x_hist = np.arange(len(y_hist), dtype=float)
            trend_slope = float(np.polyfit(x_hist, y_hist, 1)[0]) if len(y_hist) >= 2 else 0.0
            if trend_slope > 0:
                trend_label = 'Increasing'
            elif trend_slope < 0:
                trend_label = 'Decreasing'

        full_range = pd.date_range(
            start=daily_df['date'].min(),
            end=daily_df['date'].max(),
            freq='D'
        )
        full_daily = (
            daily_df.set_index('date')
            .reindex(full_range, fill_value=0.0)
            .rename_axis('date')
            .reset_index()
        )
        full_daily['amount'] = full_daily['amount'].astype(float)
        full_daily = full_daily.sort_values('date').reset_index(drop=True)
        full_daily['t'] = np.arange(len(full_daily), dtype=float)

        forecast_data = []
        next_30_total = 0.0
        if len(full_daily) >= 7:
            X = full_daily[['t']].values
            y = full_daily['amount'].values

            lin_model = LinearRegression()
            lin_model.fit(X, y)
            lin_pred_hist = np.clip(lin_model.predict(X), 0.0, None)

            use_poly = len(full_daily) >= 10
            if use_poly:
                coeffs = np.polyfit(full_daily['t'].values, y, deg=2)
                poly_fn = np.poly1d(coeffs)
                poly_pred_hist = np.clip(poly_fn(full_daily['t'].values), 0.0, None)
            else:
                poly_pred_hist = lin_pred_hist.copy()

            hist_len = min(60, len(full_daily))
            hist_slice = full_daily.tail(hist_len).reset_index(drop=True)
            hist_lin_slice = lin_pred_hist[-hist_len:]
            hist_poly_slice = poly_pred_hist[-hist_len:]

            for idx in range(hist_len):
                date_val = hist_slice.loc[idx, 'date']
                forecast_data.append({
                    'date': date_val.strftime('%Y-%m-%d'),
                    'actual': float(hist_slice.loc[idx, 'amount']),
                    'linear_pred': float(hist_lin_slice[idx]),
                    'poly_pred': float(hist_poly_slice[idx])
                })

            last_t = int(full_daily['t'].iloc[-1])
            future_t = np.arange(last_t + 1, last_t + 31, dtype=float)
            future_lin = np.clip(lin_model.predict(future_t.reshape(-1, 1)), 0.0, None)
            future_poly = np.clip(poly_fn(future_t), 0.0, None) if use_poly else future_lin.copy()
            future_blend = (future_lin + future_poly) / 2.0

            next_30_total = float(future_blend.sum())
            future_dates = pd.date_range(
                start=full_daily['date'].iloc[-1] + pd.Timedelta(days=1),
                periods=30
            )

            for idx, future_date in enumerate(future_dates):
                forecast_data.append({
                    'date': future_date.strftime('%Y-%m-%d'),
                    'actual': None,
                    'linear_pred': float(future_lin[idx]),
                    'poly_pred': float(future_poly[idx])
                })

        category_forecast = []
        if next_30_total > 0 and not category_totals.empty:
            recent_cutoff = tx_df['date'].max() - pd.Timedelta(days=27)
            recent_df = tx_df[tx_df['date'] >= recent_cutoff]
            base_df = recent_df if not recent_df.empty else tx_df
            base_totals = base_df.groupby('category')['amount'].sum()
            base_sum = float(base_totals.sum())
            if base_sum > 0:
                for category, amount in base_totals.sort_values(ascending=False).items():
                    share = float(amount / base_sum)
                    category_forecast.append({
                        'category': category,
                        'predicted_amount': float(next_30_total * share),
                        'share': share
                    })

        risk_info = {'label': 'Not enough data', 'probability': 0.0}
        if total_budget > 0:
            if len(monthly_df) >= 4:
                model_df = monthly_df.copy()
                model_df['ratio_to_budget'] = model_df['total_spent'] / total_budget
                model_df['prev_spend'] = model_df['total_spent'].shift(1).fillna(model_df['total_spent'])
                model_df['delta'] = model_df['total_spent'] - model_df['prev_spend']
                model_df['label'] = (model_df['total_spent'] > total_budget).astype(int)

                X = model_df[['total_spent', 'ratio_to_budget', 'delta']].values
                y = model_df['label'].values
                current_spend = next_30_total if next_30_total > 0 else float(model_df['total_spent'].iloc[-1])
                prev_spend = float(model_df['total_spent'].iloc[-1])
                current_ratio = current_spend / total_budget
                current_delta = current_spend - prev_spend

                if len(np.unique(y)) > 1:
                    rf = RandomForestClassifier(n_estimators=200, random_state=42)
                    rf.fit(X, y)
                    risk_prob = float(rf.predict_proba([[current_spend, current_ratio, current_delta]])[0][1])
                else:
                    risk_prob = float(max(0.0, min(1.0, current_ratio - 0.65)))
            else:
                ratio = (next_30_total / total_budget) if next_30_total > 0 else (total_spent / total_budget)
                risk_prob = float(1.0 / (1.0 + np.exp(-5.0 * (ratio - 1.0))))

            risk_label = 'Low Risk'
            if risk_prob >= 0.7:
                risk_label = 'High Risk'
            elif risk_prob >= 0.4:
                risk_label = 'Medium Risk'
            risk_info = {'label': risk_label, 'probability': risk_prob}

        cluster_info = {'label': 'Not enough data'}
        if total_budget > 0 and len(monthly_df) >= 2:
            try:
                cluster_df = monthly_df.copy()
                cluster_df['ratio_to_budget'] = cluster_df['total_spent'] / total_budget
                cluster_df['volatility'] = cluster_df['total_spent'].pct_change().fillna(0.0).abs()
                features = cluster_df[['ratio_to_budget', 'volatility']].values
                n_clusters = min(3, len(cluster_df))
                if n_clusters >= 2:
                    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
                    cluster_df['cluster_id'] = kmeans.fit_predict(features)
                    mean_ratio = cluster_df.groupby('cluster_id')['ratio_to_budget'].mean().sort_values()
                    ordered_ids = list(mean_ratio.index)
                    label_map = {}
                    if len(ordered_ids) == 2:
                        label_map[ordered_ids[0]] = 'Saver'
                        label_map[ordered_ids[1]] = 'High Spender'
                    else:
                        label_map[ordered_ids[0]] = 'Saver'
                        label_map[ordered_ids[1]] = 'Balanced'
                        label_map[ordered_ids[2]] = 'High Spender'

                    latest_cluster = int(cluster_df['cluster_id'].iloc[-1])
                    cluster_info = {
                        'label': label_map.get(latest_cluster, 'Balanced'),
                        'cluster_id': latest_cluster
                    }
            except Exception:
                ratio = total_spent / total_budget if total_budget > 0 else 0.0
                if ratio <= 0.75:
                    cluster_label = 'Saver'
                elif ratio <= 1.0:
                    cluster_label = 'Balanced'
                else:
                    cluster_label = 'High Spender'
                cluster_info = {'label': cluster_label}
        elif total_budget > 0 and not monthly_df.empty:
            latest_ratio = float(monthly_df['total_spent'].iloc[-1]) / total_budget
            if latest_ratio <= 0.75:
                cluster_info = {'label': 'Saver'}
            elif latest_ratio <= 1.0:
                cluster_info = {'label': 'Balanced'}
            else:
                cluster_info = {'label': 'High Spender'}

        category_suggestion = {'label': 'Not enough data', 'confidence': 0.0}
        if transactions:
            last_description = str(transactions[0].get('description', '') or '').strip()
            if last_description:
                category_suggestion = get_user_category_suggestion(
                    user_id=user_id,
                    description_text=last_description,
                    transactions=transactions
                )

        rules_list = []
        if not tx_df.empty:
            basket_df = tx_df.copy()
            basket_df['week_key'] = basket_df['date'].dt.to_period('W').astype(str)
            basket = pd.crosstab(basket_df['week_key'], basket_df['category']) > 0
            if basket.shape[0] >= 3 and basket.shape[1] >= 2:
                frequent = apriori(basket.astype(bool), min_support=0.2, use_colnames=True)
                if not frequent.empty:
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore', RuntimeWarning)
                        assoc = association_rules(frequent, metric='confidence', min_threshold=0.4)
                    assoc = assoc.sort_values(['confidence', 'support'], ascending=False).head(6)
                    for _, row in assoc.iterrows():
                        antecedent = ', '.join(sorted(str(item) for item in row['antecedents']))
                        consequent = ', '.join(sorted(str(item) for item in row['consequents']))
                        if not antecedent or not consequent:
                            continue
                        rules_list.append({
                            'antecedent': antecedent,
                            'consequent': consequent,
                            'support': float(row['support']),
                            'confidence': float(row['confidence'])
                        })

        predictive_block = {
            'next_30_days_total': next_30_total,
            'expected_budget_gap': float(total_budget - next_30_total) if total_budget > 0 else 0.0,
            'category_forecast': category_forecast
        }
        descriptive_block = {
            'total_spent': total_spent,
            'transaction_count': tx_count,
            'avg_transaction': avg_tx,
            'avg_daily': avg_daily,
            'top_categories': top_categories,
            'monthly_history': monthly_history,
            'trend': trend_label,
            'date_range': {
                'from': tx_df['date'].min().strftime('%Y-%m-%d'),
                'to': tx_df['date'].max().strftime('%Y-%m-%d')
            }
        }

        return {
            'models_used': [
                'Linear Regression',
                'Polynomial Regression',
                'Random Forest',
                'K-Means',
                'Apriori',
                'Naive Bayes'
            ],
            'forecast': forecast_data,
            'descriptive': descriptive_block,
            'predictive': predictive_block,
            'risk': risk_info,
            'cluster': cluster_info,
            'rules': rules_list,
            'category_suggestion': category_suggestion
        }

    except Exception as e:
        print(f"ERROR get_ml_insights_for_user: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            'models_used': [],
            'forecast': [],
            'descriptive': {},
            'predictive': {},
            'risk': {'label': 'Error', 'probability': 0.0},
            'cluster': {'label': 'Error'},
            'rules': [],
            'category_suggestion': {'label': 'Error', 'confidence': 0.0}
        }

# --------------------------------------------------
# Initial Setup
# --------------------------------------------------
if __name__ == "__main__":
    create_database()
    create_tables()
    print("Database setup complete")
