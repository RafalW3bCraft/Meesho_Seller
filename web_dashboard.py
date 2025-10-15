from datetime import datetime
from flask import Flask, render_template, jsonify
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker, Session
from contextlib import contextmanager
import os

from database.models import Base, User, Company, ApiToken, Employee, Account

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'

DATABASE_URL = os.getenv('DATABASE_URL', '')
sync_engine = None
SyncSessionLocal = None

def init_sync_db():
    global sync_engine, SyncSessionLocal
    
    db_url = DATABASE_URL.replace('postgresql://', 'postgresql+psycopg2://')
    
    if '?' in db_url:
        base_url, params = db_url.split('?', 1)
        param_dict = {}
        for param in params.split('&'):
            if '=' in param:
                key, value = param.split('=', 1)
                param_dict[key] = value
        
        param_dict.pop('channel_binding', None)
        
        remaining_params = '&'.join([f"{k}={v}" for k, v in param_dict.items()])
        db_url = base_url if not remaining_params else f"{base_url}?{remaining_params}"
    
    sync_engine = create_engine(db_url, pool_pre_ping=True, pool_recycle=3600)
    SyncSessionLocal = sessionmaker(bind=sync_engine)
    
    Base.metadata.create_all(sync_engine)

@contextmanager
def get_sync_session():
    session = SyncSessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

def get_dashboard_stats():
    with get_sync_session() as session:
        total_users = session.scalar(select(func.count(User.id)))
        active_users = session.scalar(
            select(func.count(User.id)).where(User.is_active == True)
        )
        total_companies = session.scalar(select(func.count(Company.id)))
        active_companies = session.scalar(
            select(func.count(Company.id)).where(Company.is_active == True)
        )
        total_tokens = session.scalar(select(func.count(ApiToken.id)))
        active_tokens = session.scalar(
            select(func.count(ApiToken.id)).where(ApiToken.is_active == True)
        )
        
        return {
            'total_users': total_users or 0,
            'active_users': active_users or 0,
            'total_companies': total_companies or 0,
            'active_companies': active_companies or 0,
            'total_tokens': total_tokens or 0,
            'active_tokens': active_tokens or 0,
        }

def get_all_users():
    with get_sync_session() as session:
        result = session.execute(
            select(User).order_by(User.created_at.desc())
        )
        return result.scalars().all()

def get_all_companies():
    with get_sync_session() as session:
        result = session.execute(
            select(Company).order_by(Company.created_at.desc())
        )
        return result.scalars().all()

def get_all_tokens():
    with get_sync_session() as session:
        result = session.execute(
            select(ApiToken, Company)
            .join(Company, ApiToken.company_id == Company.id)
            .order_by(ApiToken.created_at.desc())
        )
        return result.all()

def mask_token(token: str) -> str:
    if len(token) <= 12:
        return '*' * len(token)
    return f"{token[:8]}...{token[-4:]}"

@app.route('/')
def dashboard():
    stats = get_dashboard_stats()
    return render_template('dashboard.html', stats=stats)

@app.route('/users')
def users():
    users_list = get_all_users()
    return render_template('users.html', users=users_list)

@app.route('/companies')
def companies():
    companies_list = get_all_companies()
    return render_template('companies.html', companies=companies_list)

@app.route('/tokens')
def tokens():
    tokens_list = get_all_tokens()
    tokens_data = []
    
    for token, company in tokens_list:
        tokens_data.append({
            'id': token.id,
            'company_name': company.company_name,
            'token_name': token.token_name,
            'masked_token': mask_token(token.encrypted_token),
            'is_active': token.is_active,
            'created_at': token.created_at,
            'last_used_at': token.last_used_at,
        })
    
    return render_template('tokens.html', tokens=tokens_data)

@app.route('/api/stats')
def api_stats():
    stats = get_dashboard_stats()
    return jsonify(stats)

@app.template_filter('datetime')
def format_datetime(value):
    if value is None:
        return 'Never'
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    return str(value)

@app.template_filter('status_badge')
def status_badge(is_active):
    return 'success' if is_active else 'secondary'

@app.template_filter('status_text')
def status_text(is_active):
    return 'Active' if is_active else 'Inactive'

if __name__ == '__main__':
    print("Initializing database connection...")
    init_sync_db()
    print("Starting Flask web dashboard on http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
