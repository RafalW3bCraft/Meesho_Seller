from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InaccessibleMessage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import select
import logging

from utils.meesho_api import MeeshoApiClient, MeeshoApiError
from utils.security import encrypt_token
from database import get_session
from database.models import User, Company, Employee, ApiToken

logger = logging.getLogger(__name__)
router = Router()


class RegistrationStates(StatesGroup):
    waiting_for_merchant_id = State()
    waiting_for_secret_key = State()
    confirming_company_data = State()


@router.callback_query(F.data == "start_registration")
async def start_registration(callback_query: CallbackQuery, state: FSMContext):

    registration_text = """
🔐 <b>System registration</b>

To work with the bot, you need to provide your Meesho API credentials.

⚠️ <b>Required credentials:</b>
• Merchant ID (Client ID)
• Secret Key
• Valid GSTIN or PAN for business verification

📝 <b>Send your Merchant ID in the next message</b>

You can get these credentials from:
1. Meesho Supplier Panel
2. Contact Meesho support team
3. Your integration form response

Format: just send the Merchant ID without additional text
"""

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="❌ Cancel", callback_data="cancel_registration")

    if callback_query.message and not isinstance(callback_query.message, InaccessibleMessage):
        await callback_query.message.edit_text(
            registration_text,
            reply_markup=keyboard.as_markup()
        )

    await state.set_state(RegistrationStates.waiting_for_merchant_id)


@router.message(RegistrationStates.waiting_for_merchant_id)
async def process_merchant_id(message: Message, state: FSMContext):
    if not message.text:
        await message.answer(
            "❌ Invalid Merchant ID format. Please send a valid Meesho Merchant ID."
        )
        return

    merchant_id = message.text.strip()

    if not merchant_id or len(merchant_id) < 5:
        await message.answer(
            "❌ Invalid Merchant ID format. Please send a valid Meesho Merchant ID."
        )
        return

    await state.update_data(merchant_id=merchant_id)

    secret_key_text = """
✅ <b>Merchant ID saved!</b>

📝 <b>Now send your Secret Key</b>

Format: just send the secret key without additional text
"""

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="❌ Cancel", callback_data="cancel_registration")

    await message.answer(
        secret_key_text,
        reply_markup=keyboard.as_markup()
    )

    await state.set_state(RegistrationStates.waiting_for_secret_key)


@router.message(RegistrationStates.waiting_for_secret_key)
async def process_secret_key(message: Message, state: FSMContext):
    if not message.text:
        await message.answer(
            "❌ Invalid Secret Key format. Please send a valid Meesho Secret Key."
        )
        return

    secret_key = message.text.strip()

    if not secret_key or len(secret_key) < 20:
        await message.answer(
            "❌ Invalid Secret Key format. Please send a valid Meesho Secret Key."
        )
        return

    data = await state.get_data()
    merchant_id = data.get('merchant_id')

    if not merchant_id:
        await message.answer(
            "❌ Session data lost. Please start registration again."
        )
        await state.clear()
        return

    processing_msg = await message.answer("🔄 Verifying credentials and getting supplier data...")

    try:
        from config import config as app_config
        
        async with MeeshoApiClient(
            merchant_id, 
            secret_key,
            use_production=app_config.MEESHO_USE_PRODUCTION
        ) as meesho_client:
            supplier_info = await meesho_client.get_supplier_info()

            if not supplier_info:
                await processing_msg.edit_text(
                    "❌ Failed to get supplier information. Check credentials and permissions."
                )
                return

        await state.update_data(
            merchant_id=merchant_id,
            secret_key=secret_key,
            supplier_info=supplier_info
        )

        confirmation_text = f"""
✅ <b>Credentials successfully verified!</b>

📋 <b>Supplier data:</b>
• <b>Name:</b> {supplier_info.get('supplierName', 'Not specified')}
• <b>GSTIN:</b> {supplier_info.get('gstin', 'Not specified')}
• <b>PAN:</b> {supplier_info.get('pan', 'Not specified')}
• <b>Supplier ID:</b> {supplier_info.get('supplierId', 'Not specified')}
• <b>Facility ID:</b> {supplier_info.get('facilityId', 'Not specified')}

❓ <b>Confirm company registration?</b>
"""

        keyboard = InlineKeyboardBuilder()
        keyboard.button(text="✅ Confirm", callback_data="confirm_registration")
        keyboard.button(text="❌ Cancel", callback_data="cancel_registration")
        keyboard.adjust(1)

        await processing_msg.edit_text(
            confirmation_text,
            reply_markup=keyboard.as_markup()
        )

        await state.set_state(RegistrationStates.confirming_company_data)

    except MeeshoApiError as e:
        logger.error(f"Meesho API error during registration: {e}")
        await processing_msg.edit_text(
            f"❌ Error working with Meesho API: {str(e)}\n\n"
            "Please check your credentials and try again."
        )

    except Exception as e:
        logger.error(f"Unexpected error during registration: {e}")
        await processing_msg.edit_text(
            "❌ An unexpected error occurred. Please try again later."
        )


@router.callback_query(F.data == "confirm_registration", RegistrationStates.confirming_company_data)
async def confirm_registration(callback_query: CallbackQuery, state: FSMContext, user: User):
    data = await state.get_data()
    merchant_id = data.get('merchant_id')
    secret_key = data.get('secret_key')
    supplier_info = data.get('supplier_info')

    if not callback_query.message or isinstance(callback_query.message, InaccessibleMessage):
        await state.clear()
        return

    if not merchant_id or not secret_key or not supplier_info:
        await callback_query.message.edit_text("❌ Session data lost. Start registration again.")
        await state.clear()
        return

    processing_msg = await callback_query.message.edit_text("🔄 Registering supplier...")
    if not isinstance(processing_msg, Message):
        return

    try:
        telegram_id = callback_query.from_user.id
        supplier_id = str(supplier_info.get('supplierId', ''))

        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.telegram_id == telegram_id)
            )
            db_user = result.scalar_one_or_none()

            if not db_user:
                await processing_msg.edit_text("❌ User not found. Start with /start command")
                return

            result = await session.execute(
                select(Company).where(Company.meesho_supplier_id == supplier_id)
            )
            company = result.scalar_one_or_none()

            if company:
                result = await session.execute(
                    select(Employee).where(
                        Employee.user_id == db_user.id,
                        Employee.company_id == company.id
                    )
                )
                employee = result.scalar_one_or_none()

                if employee:
                    await processing_msg.edit_text(
                        "ℹ️ You are already registered with this supplier."
                    )
                    await state.clear()
                    return
            else:
                company = Company(
                    meesho_supplier_id=supplier_id,
                    company_name=supplier_info.get('supplierName', 'Unknown Supplier'),
                    gstin=supplier_info.get('gstin'),
                    pan=supplier_info.get('pan'),
                    facility_id=supplier_info.get('facilityId'),
                    legal_address=supplier_info.get('address'),
                    phone=supplier_info.get('phone'),
                    email=supplier_info.get('email'),
                    contact_person=f"{callback_query.from_user.first_name or ''} {callback_query.from_user.last_name or ''}".strip()
                )
                session.add(company)
                await session.flush()

            employee = Employee(
                user_id=db_user.id,
                company_id=company.id,
                role="admin",
                permissions={
                    "manage_employees": True,
                    "manage_accounts": True,
                    "manage_subscriptions": True,
                    "view_reports": True,
                    "manage_inventory": True,
                    "manage_orders": True
                }
            )
            session.add(employee)

            credentials_combined = f"{merchant_id}:{secret_key}"
            encrypted_credentials = encrypt_token(credentials_combined)
            api_token_record = ApiToken(
                company_id=company.id,
                token_name="Meesho Credentials",
                encrypted_token=encrypted_credentials,
                permissions=["products", "orders", "inventory", "shipping"]
            )
            session.add(api_token_record)

            await session.commit()

        success_text = f"""
🎉 <b>Registration successfully completed!</b>

✅ Supplier "{company.company_name}" registered
✅ You are assigned as administrator
✅ API credentials saved in encrypted form

🚀 <b>What's next?</b>
• Manage your product inventory
• Track and fulfill orders
• Configure shipping labels
• Monitor payment reconciliation
• Invite team members (if needed)
"""

        keyboard = InlineKeyboardBuilder()
        keyboard.button(text="🏠 Main menu", callback_data="main_menu")
        keyboard.adjust(1)

        await processing_msg.edit_text(
            success_text,
            reply_markup=keyboard.as_markup()
        )

        await state.clear()

        logger.info(f"Successfully registered supplier {company.company_name} for user {telegram_id}")

    except Exception as e:
        logger.error(f"Error during supplier registration: {e}")
        await processing_msg.edit_text(
            "❌ Error registering supplier. Please try again later."
        )
        await state.clear()


@router.callback_query(F.data == "cancel_registration")
async def cancel_registration(callback_query: CallbackQuery, state: FSMContext):

    await state.clear()

    cancel_text = """
❌ <b>Registration cancelled</b>

You can start registration again at any time.
"""

    keyboard = InlineKeyboardBuilder()
    keyboard.button(text="🔐 Start registration", callback_data="start_registration")
    keyboard.button(text="🏠 Main menu", callback_data="main_menu")
    keyboard.adjust(1)

    if callback_query.message and not isinstance(callback_query.message, InaccessibleMessage):
        await callback_query.message.edit_text(
            cancel_text,
            reply_markup=keyboard.as_markup()
        )
