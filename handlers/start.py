from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router()


@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    
    await state.clear()

    user_name = message.from_user.first_name if message.from_user else "there"
    welcome_text = f"""
🚀 <b>Welcome to Meesho Optimizer!</b>

Hello, {user_name}! 👋

This is a unified bot for managing your business on Meesho:

✅ <b>Registration and synchronization</b> with Meesho API
✅ <b>Supplier and team management</b>
✅ <b>Inventory tracking</b> and management
✅ <b>Order processing</b> and fulfillment
✅ <b>Payment reconciliation</b>
✅ <b>Secure credentials storage</b>

To get started, we need to:
1️⃣ Get your Meesho Merchant ID and Secret Key
2️⃣ Verify your supplier credentials
3️⃣ Register the supplier in the system
"""

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="🔐 Start registration", callback_data="start_registration")
    keyboard.button(text="📚 API Instructions", callback_data="api_instructions")
    keyboard.button(text="ℹ️ About bot", callback_data="about_bot")
    keyboard.adjust(1)

    await message.answer(
        welcome_text,
        reply_markup=keyboard.as_markup()
    )


@router.callback_query(F.data == "api_instructions")
async def api_instructions(callback_query, state: FSMContext):

    instructions_text = """
📚 <b>How to get Meesho API credentials:</b>

1️⃣ Log in to <a href="https://supplier.meesho.com/">Meesho Supplier Panel</a>
2️⃣ Contact Meesho support team to request API access
3️⃣ Fill out the integration form provided by Meesho
4️⃣ Meesho will provide you with:
   • Merchant ID (Client ID)
   • Secret Key
   • Supplier Identifier (if applicable)

5️⃣ Copy both credentials

⚠️ <b>Important:</b>
• Keep your credentials secure
• Do not share credentials with unauthorized parties
• We store credentials in encrypted form
• GSTIN or PAN is required for Indian business verification
"""

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="🔐 Enter API key", callback_data="start_registration")
    keyboard.button(text="🏠 Main menu", callback_data="main_menu")
    keyboard.adjust(1)

    await callback_query.message.edit_text(
        instructions_text,
        reply_markup=keyboard.as_markup()
    )


@router.callback_query(F.data == "about_bot")
async def about_bot(callback_query, state: FSMContext):

    about_text = """
ℹ️ <b>About Meesho Optimizer bot</b>

🎯 <b>Goal:</b> Streamline your Meesho business operations through a unified bot

🔧 <b>Features:</b>
• Secure work with Meesho API V2
• Multiple supplier management
• Team member access control
• Inventory tracking and updates
• Order management and fulfillment
• Payment reconciliation (7-day cycle)
• Shipping label generation

🛡️ <b>Security:</b>
• Credentials encryption (AES-256)
• Role-based access model
• Complete action logging
• Notifications for all changes

🇮🇳 <b>India-focused:</b>
• GSTIN and PAN support
• IST timezone
• INR currency
• Meesho API V2 integration

📞 <b>Support:</b> @meesho_optimizer_support
"""

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="🔐 Start registration", callback_data="start_registration")
    keyboard.button(text="🏠 Main menu", callback_data="main_menu")
    keyboard.adjust(1)

    await callback_query.message.edit_text(
        about_text,
        reply_markup=keyboard.as_markup()
    )


@router.callback_query(F.data == "main_menu")
async def main_menu(callback_query, state: FSMContext):
    await callback_query.message.delete()
    await start_command(callback_query.message, state)
