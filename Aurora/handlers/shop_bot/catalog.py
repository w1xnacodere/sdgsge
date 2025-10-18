"""
AURORA Platform - Shop Catalog Handler
"""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InputMediaPhoto
from sqlalchemy import select

from database.connection import db
from database.models import Category, Product, PartnerBot, ProductItem
from keyboards.shop_keyboards import (
    get_categories_keyboard, get_products_keyboard,
    get_product_keyboard, get_quantity_keyboard,
    get_payment_methods_keyboard
)
from utils.formatters import format_money

router = Router()


@router.message(F.text == "🛍 Каталог")
async def show_catalog(message: Message):
    """Показать каталог"""
    # Получаем bot_id
    bot_info = await message.bot.get_me()
    
    async with db.session() as session:
        # Находим бота
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await message.answer("❌ Ошибка загрузки каталога")
            return
        
        # Получаем направление бота
        from database.models import Direction
        stmt = select(Direction).where(Direction.type == partner_bot.direction)
        result = await session.execute(stmt)
        direction = result.scalar_one_or_none()
        
        if not direction:
            await message.answer("❌ Каталог пока пуст")
            return
        
        # Получаем корневые категории (без родителя)
        stmt = select(Category).where(
            Category.direction_id == direction.id,
            Category.parent_id.is_(None)
        ).order_by(Category.position)
        
        result = await session.execute(stmt)
        categories = result.scalars().all()
        
        if not categories:
            await message.answer(
                "📦 Каталог временно пуст.\n\n"
                "Ожидайте добавления товаров!"
            )
            return
        
        categories_list = [(cat.id, cat.name) for cat in categories]
        
        text = "🛍 <b>Каталог товаров</b>\n\nВыберите категорию:"
        
        await message.answer(text, reply_markup=get_categories_keyboard(categories_list))


@router.callback_query(F.data == "back_to_categories")
async def back_to_categories(callback: CallbackQuery):
    """Вернуться к списку категорий"""
    bot_info = await callback.bot.get_me()
    
    async with db.session() as session:
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        if not partner_bot:
            await callback.answer("❌ Ошибка", show_alert=True)
            return
        
        from database.models import Direction
        stmt = select(Direction).where(Direction.type == partner_bot.direction)
        result = await session.execute(stmt)
        direction = result.scalar_one_or_none()
        
        stmt = select(Category).where(
            Category.direction_id == direction.id,
            Category.parent_id.is_(None)
        ).order_by(Category.position)
        
        result = await session.execute(stmt)
        categories = result.scalars().all()
        
        categories_list = [(cat.id, cat.name) for cat in categories]
        text = "🛍 <b>Каталог товаров</b>\n\nВыберите категорию:"
        
        await callback.message.edit_text(text, reply_markup=get_categories_keyboard(categories_list))
        await callback.answer()


@router.callback_query(F.data.startswith("category:"))
async def show_category(callback: CallbackQuery):
    """Показать товары категории"""
    category_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        # Получаем категорию
        stmt = select(Category).where(Category.id == category_id)
        result = await session.execute(stmt)
        category = result.scalar_one_or_none()
        
        if not category:
            await callback.answer("❌ Категория не найдена", show_alert=True)
            return
        
        # Проверяем, есть ли подкатегории
        stmt = select(Category).where(Category.parent_id == category_id).order_by(Category.position)
        result = await session.execute(stmt)
        subcategories = result.scalars().all()
        
        if subcategories:
            # Показываем подкатегории
            subcats_list = [(cat.id, cat.name) for cat in subcategories]
            text = f"📁 <b>{category.name}</b>\n\n"
            if category.description:
                text += f"{category.description}\n\n"
            text += "Выберите подкатегорию:"
            
            await callback.message.edit_text(text, reply_markup=get_categories_keyboard(subcats_list))
            await callback.answer()
            return
        
        # Получаем товары категории
        stmt = select(Product).where(
            Product.category_id == category_id,
            Product.is_active == True
        ).order_by(Product.position)
        
        result = await session.execute(stmt)
        products = result.scalars().all()
        
        if not products:
            text = f"📁 <b>{category.name}</b>\n\n"
            if category.description:
                text += f"{category.description}\n\n"
            text += "❌ В этой категории пока нет товаров"
            
            from keyboards.shop_keyboards import get_back_button
            await callback.message.edit_text(text, reply_markup=get_back_button("back_to_categories"))
            await callback.answer()
            return
        
        # Получаем информацию о наличии и цене с наценкой
        bot_info = await callback.bot.get_me()
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        products_list = []
        for product in products:
            # Проверяем наличие
            if product.is_infinite:
                in_stock = True
            else:
                stmt = select(ProductItem).where(
                    ProductItem.product_id == product.id,
                    ProductItem.is_sold == False
                )
                result = await session.execute(stmt)
                available_items = result.scalars().all()
                in_stock = len(available_items) > 0
            
            # Цена с наценкой
            price_with_markup = product.base_price * (1 + partner_bot.markup / 100)
            
            products_list.append((
                product.id,
                product.name,
                price_with_markup,
                in_stock
            ))
        
        text = f"📁 <b>{category.name}</b>\n\n"
        if category.description:
            text += f"{category.description}\n\n"
        text += "Выберите товар:"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_products_keyboard(products_list, category_id)
        )
        await callback.answer()


@router.callback_query(F.data.startswith("product:"))
async def show_product(callback: CallbackQuery):
    """Показать детали товара"""
    product_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        # Получаем товар
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()
        
        if not product:
            await callback.answer("❌ Товар не найден", show_alert=True)
            return
        
        # Получаем бота для наценки
        bot_info = await callback.bot.get_me()
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        # Цена с наценкой
        price_with_markup = product.base_price * (1 + partner_bot.markup / 100)
        
        # Проверяем наличие
        if product.is_infinite:
            in_stock = True
            stock_text = "✅ В наличии"
        else:
            stmt = select(ProductItem).where(
                ProductItem.product_id == product.id,
                ProductItem.is_sold == False
            )
            result = await session.execute(stmt)
            available_items = result.scalars().all()
            stock_count = len(available_items)
            in_stock = stock_count > 0
            stock_text = f"📦 В наличии: {stock_count} шт." if in_stock else "❌ Нет в наличии"
        
        # Формируем текст
        text = f"<b>{product.name}</b>\n\n"
        
        if product.description:
            text += f"{product.description}\n\n"
        
        text += f"💰 Цена: <b>{format_money(price_with_markup)}</b>\n"
        text += f"{stock_text}\n"
        
        if product.min_quantity > 1 or product.max_quantity > 1:
            text += f"\n📊 Минимум: {product.min_quantity} шт.\n"
            text += f"📊 Максимум: {product.max_quantity} шт."
        
        # Если есть фото
        if product.photo_file_id:
            try:
                await callback.message.delete()
                await callback.bot.send_photo(
                    chat_id=callback.message.chat.id,
                    photo=product.photo_file_id,
                    caption=text,
                    reply_markup=get_product_keyboard(product.id, product.category_id, in_stock)
                )
            except Exception:
                # Если фото не загружается, просто текст
                await callback.message.edit_text(
                    text,
                    reply_markup=get_product_keyboard(product.id, product.category_id, in_stock)
                )
        else:
            await callback.message.edit_text(
                text,
                reply_markup=get_product_keyboard(product.id, product.category_id, in_stock)
            )
        
        await callback.answer()


@router.callback_query(F.data.startswith("buy:"))
async def start_purchase(callback: CallbackQuery):
    """Начать покупку товара"""
    product_id = int(callback.data.split(":")[1])
    
    async with db.session() as session:
        # Получаем товар
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()
        
        if not product:
            await callback.answer("❌ Товар не найден", show_alert=True)
            return
        
        # Проверяем наличие
        if not product.is_infinite:
            stmt = select(ProductItem).where(
                ProductItem.product_id == product.id,
                ProductItem.is_sold == False
            )
            result = await session.execute(stmt)
            available_items = result.scalars().all()
            
            if len(available_items) == 0:
                await callback.answer("❌ Товар закончился", show_alert=True)
                return
        
        # Если можно купить только 1 шт - сразу к оплате
        if product.max_quantity == 1:
            # Сразу показываем способы оплаты
            from database.models import ShopUser
            user_id = callback.from_user.id
            bot_info = await callback.bot.get_me()
            
            stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
            result = await session.execute(stmt)
            partner_bot = result.scalar_one_or_none()
            
            stmt = select(ShopUser).where(
                ShopUser.telegram_id == user_id,
                ShopUser.bot_id == partner_bot.id
            )
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()
            
            price_with_markup = product.base_price * (1 + partner_bot.markup / 100)
            
            text = (
                f"💳 <b>Оплата товара</b>\n\n"
                f"<b>{product.name}</b>\n"
                f"Количество: 1 шт.\n"
                f"Сумма: <b>{format_money(price_with_markup)}</b>\n\n"
                f"Выберите способ оплаты:"
            )
            
            await callback.message.edit_text(
                text,
                reply_markup=get_payment_methods_keyboard(
                    product_id, 1,
                    user.balance if user else 0,
                    price_with_markup
                )
            )
            await callback.answer()
            return
        
        # Иначе спрашиваем количество
        text = (
            f"📊 <b>Выберите количество</b>\n\n"
            f"<b>{product.name}</b>\n"
            f"Цена за 1 шт: {format_money(product.base_price)}\n\n"
            f"Минимум: {product.min_quantity} шт.\n"
            f"Максимум: {product.max_quantity} шт."
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_quantity_keyboard(product.id, product.max_quantity)
        )
        await callback.answer()


@router.callback_query(F.data.startswith("qty:"))
async def select_quantity(callback: CallbackQuery):
    """Выбор количества товара"""
    parts = callback.data.split(":")
    product_id = int(parts[1])
    quantity = int(parts[2])
    
    async with db.session() as session:
        # Получаем товар и бота
        stmt = select(Product).where(Product.id == product_id)
        result = await session.execute(stmt)
        product = result.scalar_one_or_none()
        
        if not product:
            await callback.answer("❌ Товар не найден", show_alert=True)
            return
        
        bot_info = await callback.bot.get_me()
        stmt = select(PartnerBot).where(PartnerBot.username == bot_info.username)
        result = await session.execute(stmt)
        partner_bot = result.scalar_one_or_none()
        
        # Получаем пользователя
        from database.models import ShopUser
        user_id = callback.from_user.id
        
        stmt = select(ShopUser).where(
            ShopUser.telegram_id == user_id,
            ShopUser.bot_id == partner_bot.id
        )
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        
        # Проверяем количество
        if quantity < product.min_quantity or quantity > product.max_quantity:
            await callback.answer(
                f"❌ Количество должно быть от {product.min_quantity} до {product.max_quantity}",
                show_alert=True
            )
            return
        
        # Проверяем наличие
        if not product.is_infinite:
            stmt = select(ProductItem).where(
                ProductItem.product_id == product.id,
                ProductItem.is_sold == False
            )
            result = await session.execute(stmt)
            available_items = result.scalars().all()
            
            if len(available_items) < quantity:
                await callback.answer(
                    f"❌ В наличии только {len(available_items)} шт.",
                    show_alert=True
                )
                return
        
        # Цена с наценкой
        price_with_markup = product.base_price * (1 + partner_bot.markup / 100)
        total_price = price_with_markup * quantity
        
        text = (
            f"💳 <b>Оплата товара</b>\n\n"
            f"<b>{product.name}</b>\n"
            f"Количество: {quantity} шт.\n"
            f"Цена за 1 шт: {format_money(price_with_markup)}\n"
            f"Сумма: <b>{format_money(total_price)}</b>\n\n"
            f"Выберите способ оплаты:"
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_payment_methods_keyboard(
                product_id, quantity,
                user.balance if user else 0,
                total_price
            )
        )
        await callback.answer()


@router.callback_query(F.data.startswith("promo:"))
async def apply_promo(callback: CallbackQuery):
    """Применить промокод"""
    # TODO: Реализовать систему промокодов
    await callback.answer(
        "🎟 Система промокодов появится в следующем обновлении!",
        show_alert=True
    )