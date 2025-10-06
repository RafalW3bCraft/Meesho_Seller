import asyncio
from datetime import datetime
from flask import Flask, render_template, jsonify
from sqlalchemy import select, func
from database.database import get_session, init_db
from database.models import User, Company, ApiToken, Employee, Account

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'


def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


async def get_dashboard_stats():
    async with get_session() as session:
        total_users = await session.scalar(select(func.count(User.id)))
        active_users = await session.scalar(
            select(func.count(User.id)).where(User.is_active == True)
        )
        total_companies = await session.scalar(select(func.count(Company.id)))
        active_companies = await session.scalar(
            select(func.count(Company.id)).where(Company.is_active == True)
        )
        total_tokens = await session.scalar(select(func.count(ApiToken.id)))
        active_tokens = await session.scalar(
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


async def get_all_users():
    async with get_session() as session:
        result = await session.execute(
            select(User).order_by(User.created_at.desc())
        )
        return result.scalars().all()


async def get_all_companies():
    async with get_session() as session:
        result = await session.execute(
            select(Company).order_by(Company.created_at.desc())
        )
        return result.scalars().all()


async def get_all_tokens():
    async with get_session() as session:
        result = await session.execute(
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
    stats = run_async(get_dashboard_stats())
    return render_template('dashboard.html', stats=stats)


@app.route('/users')
def users():
    users_list = run_async(get_all_users())
    return render_template('users.html', users=users_list)


@app.route('/companies')
def companies():
    companies_list = run_async(get_all_companies())
    return render_template('companies.html', companies=companies_list)


@app.route('/tokens')
def tokens():
    tokens_list = run_async(get_all_tokens())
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
    stats = run_async(get_dashboard_stats())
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
    run_async(init_db())
    print("Starting Flask web dashboard on http://0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=True)
