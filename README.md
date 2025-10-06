# Meesho Seller Bot

A Telegram bot for managing Meesho supplier business operations. This bot provides a unified interface for inventory management, order processing, payment reconciliation, and team management.

## Author

**RafalW3bCraft**

## Features

- **Supplier Registration** - Meesho Merchant ID and Secret Key verification
- **Inventory Management** - Bulk update inventory via VSKU
- **Order Processing** - Track orders with Indian logistics support
- **Payment Reconciliation** - 7-day payment cycle tracking
- **Team Management** - Role-based access control
- **Secure Storage** - AES-256 encrypted credentials

## Technology Stack

- **Bot Framework:** aiogram (Telegram Bot API)
- **Database:** PostgreSQL with SQLAlchemy ORM
- **API Client:** aiohttp for async requests
- **Security:** Fernet encryption (AES-256)
- **State Management:** FSM (Finite State Machine)

## Requirements

- Python 3.8+
- PostgreSQL database
- Meesho Merchant ID and Secret Key

## Environment Variables

```
BOT_TOKEN=your_telegram_bot_token
DATABASE_URL=postgresql://user:password@host:port/database
SESSION_SECRET=your_encryption_secret_key
MEESHO_USE_PRODUCTION=false
MEESHO_API_TIMEOUT=30
```

## API Integration

- **Meesho API V2** for all marketplace operations
- Test URL: `https://merchant.meeshotest.in`
- Production URL: `https://merchant.meesho.com`
- Authentication: Header-based (merchant, security, timestamp)

## Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Set up environment variables
4. Initialize database: `python -c "from database import init_db; import asyncio; asyncio.run(init_db())"`
5. Run the bot: `python main.py`

## Web Dashboard

Access the web dashboard at `http://localhost:5000` to view:
- User statistics
- Company information
- API token management
- Transaction history

---

## License

**Proprietary License - All Rights Reserved**

Copyright (c) 2025 RafalW3bCraft

This software and associated documentation files (the "Software") are the exclusive property of RafalW3bCraft. All rights are reserved.

**TERMS AND CONDITIONS:**

1. **NO USAGE WITHOUT PERMISSION:** This Software may not be used, copied, modified, merged, published, distributed, sublicensed, or sold without the express written permission of the author (RafalW3bCraft).

2. **NO REDISTRIBUTION:** Redistribution of this Software in source or binary forms, with or without modification, is strictly prohibited without prior written authorization from RafalW3bCraft.

3. **NO DERIVATIVE WORKS:** Creating derivative works based on this Software is prohibited without explicit written consent from the author.

4. **CONFIDENTIALITY:** The source code, algorithms, and implementation details contained within this Software are confidential and proprietary information.

5. **INTELLECTUAL PROPERTY:** All intellectual property rights, including but not limited to copyrights, patents, trademarks, and trade secrets, remain the exclusive property of RafalW3bCraft.

6. **ENFORCEMENT:** Unauthorized use, reproduction, or distribution of this Software, or any portion of it, may result in severe civil and criminal penalties, and will be prosecuted to the maximum extent possible under the law.

**TO OBTAIN PERMISSION:**

For licensing inquiries, permission requests, or authorized use of this Software, please contact:
- Author: RafalW3bCraft
- Contact via Telegram: @meesho_optimizer_support

**DISCLAIMER:**

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
