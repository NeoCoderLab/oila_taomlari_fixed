"""Biznes qoidalari — web sahifalar va REST API shu yerdan foydalanadi.

Qoidalar bir joyda turgani uchun sayt va API bir xil ishlaydi.
"""
import re
from decimal import Decimal, InvalidOperation

from django.db import transaction

from .models import Cart, CartItem, Order, OrderItem, Product
from .permissions import role_of

MIN_ORDER = 50_000
MAX_QUANTITY = 50
MAX_ORDER_PORTIONS = 50
PAYMENT_METHODS = {'cash', 'click', 'payme'}

# pending → accepted → preparing → ready → picked_up → delivered
NEXT_STATUS = {
    'pending': 'accepted',
    'accepted': 'preparing',
    'preparing': 'ready',
    'ready': 'picked_up',
    'picked_up': 'delivered',
}
ROLE_STATUSES = {
    'admin': set(NEXT_STATUS.values()) | {'cancelled'},
    'kitchen': {'accepted', 'preparing', 'ready'},
    'courier': {'picked_up', 'delivered'},
}

PHONE_RE = re.compile(r'^\+?\d{9,15}$')


class BusinessError(Exception):
    """Foydalanuvchiga ko'rsatiladigan xato. status — API uchun HTTP kodi."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def format_som(value):
    return f'{int(value):,}'.replace(',', '\u00a0') + '\u00a0so‘m'


def normalize_phone(raw):
    phone = re.sub(r'[\s\-()]', '', (raw or ''))
    if not PHONE_RE.match(phone):
        raise BusinessError('Telefon raqamini to‘g‘ri kiriting, masalan: +998 90 123 45 67.')
    return phone


def parse_quantity(value, default=1, allow_zero=False):
    if value is None or str(value).strip() == '':
        return default
    try:
        qty = int(str(value).strip())
    except (TypeError, ValueError):
        raise BusinessError('Miqdor butun son bo‘lishi kerak.')
    if qty < (0 if allow_zero else 1):
        raise BusinessError('Miqdor kamida 1 bo‘lishi kerak.')
    if qty > MAX_QUANTITY:
        raise BusinessError(f'Bir taomdan ko‘pi bilan {MAX_QUANTITY} ta buyurtma qilish mumkin.')
    return qty


def _parse_coordinate(value, limit, name):
    if value in (None, ''):
        return None
    try:
        number = Decimal(str(value)).quantize(Decimal('0.000001'))
    except (InvalidOperation, ValueError):
        raise BusinessError(f'{name} noto‘g‘ri formatda.')
    if abs(number) > limit:
        raise BusinessError(f'{name} ruxsat etilgan oraliqdan tashqarida.')
    return number


def get_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def add_to_cart(user, product_id, quantity=1):
    try:
        product = Product.objects.select_related('category').get(pk=product_id)
    except (Product.DoesNotExist, ValueError, TypeError):
        raise BusinessError('Taom topilmadi.', 404)
    if not (product.is_available and product.category.is_active and product.stock_quantity > 0):
        raise BusinessError('Bu taom hozir tugagan.')
    quantity = parse_quantity(quantity)
    cart = get_cart(user)
    current_total = sum(cart.items.values_list('quantity', flat=True))
    requested_total = current_total + quantity
    if requested_total > MAX_ORDER_PORTIONS:
        raise BusinessError(f'Bitta buyurtmada jami ko‘pi bilan {MAX_ORDER_PORTIONS} porsiya buyurtma qilish mumkin.')
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, defaults={'quantity': quantity})
    if not created:
        new_quantity = item.quantity + quantity
        if new_quantity > MAX_QUANTITY:
            raise BusinessError(f'Bir buyurtmada bir taomdan ko‘pi bilan {MAX_QUANTITY} porsiya mumkin.')
        if new_quantity > product.stock_quantity:
            raise BusinessError(f'{product.name} dan faqat {product.stock_quantity} porsiya qolgan.')
        item.quantity = new_quantity
        item.save(update_fields=['quantity'])
    elif quantity > product.stock_quantity:
        item.delete()
        raise BusinessError(f'{product.name} dan faqat {product.stock_quantity} porsiya qolgan.')
    return item


@transaction.atomic
def create_order(user, address, phone, payment_method, latitude=None, longitude=None):
    address = (address or '').strip()
    if not address:
        raise BusinessError('Yetkazib berish manzilini kiriting.')
    phone = normalize_phone(phone)
    if payment_method not in PAYMENT_METHODS:
        raise BusinessError('To‘lov usuli noto‘g‘ri.')
    latitude = _parse_coordinate(latitude, 90, 'Kenglik')
    longitude = _parse_coordinate(longitude, 180, 'Uzunlik')

    cart = Cart.objects.filter(user=user).first()
    items = list(cart.items.select_related('product__category')) if cart else []
    if not items:
        raise BusinessError('Savat bo‘sh.')
    unavailable = [i.product.name for i in items
                   if not (i.product.is_available and i.product.category.is_active and i.product.stock_quantity >= i.quantity)]
    if unavailable:
        raise BusinessError('Hozir mavjud emas: ' + ', '.join(unavailable) + '. Ularni savatdan olib tashlang.')

    # Narx faqat bazadagi Product.price dan olinadi.
    overstock = [f'{i.product.name} (qolgan: {i.product.stock_quantity})' for i in items
                 if i.quantity > i.product.stock_quantity or i.quantity > MAX_QUANTITY]
    if overstock:
        raise BusinessError('Porsiya yetarli emas: ' + ', '.join(overstock) + '.')
    total_portions = sum(i.quantity for i in items)
    if total_portions > MAX_ORDER_PORTIONS:
        raise BusinessError(f'Bitta buyurtmada jami ko‘pi bilan {MAX_ORDER_PORTIONS} porsiya bo‘lishi mumkin.')
    total = sum(i.product.price * i.quantity for i in items)
    if total < MIN_ORDER:
        raise BusinessError(f'Minimal buyurtma {format_som(MIN_ORDER)}. Savatda {format_som(total)}.')

    order = Order.objects.create(
        user=user, address=address, phone=phone, total_price=total,
        payment_method=payment_method, latitude=latitude, longitude=longitude,
        payment_status='pending' if payment_method in ('click', 'payme') else 'unpaid')
    # Ombordagi porsiyalar buyurtma yaratilishi bilan band qilinadi.
    for item in items:
        product = Product.objects.select_for_update().get(pk=item.product_id)
        if product.stock_quantity < item.quantity or not product.is_available:
            raise BusinessError(f'{product.name} uchun porsiya qolmagan. Savatni yangilang.')
        product.stock_quantity -= item.quantity
        if product.stock_quantity == 0:
            product.is_available = False
        product.save(update_fields=['stock_quantity', 'is_available'])
    OrderItem.objects.bulk_create([
        OrderItem(order=order, product=i.product, product_name=i.product.name,
                  unit_price=i.product.price, quantity=i.quantity)
        for i in items])
    cart.items.all().delete()
    return order


@transaction.atomic
def change_status(order_id, user, new_status):
    role = role_of(user)
    if new_status not in ROLE_STATUSES.get(role, set()):
        raise BusinessError('Bu amal sizning rolingiz uchun ruxsat etilmagan.', 403)
    try:
        order = Order.objects.select_for_update().get(pk=order_id)
    except Order.DoesNotExist:
        raise BusinessError('Buyurtma topilmadi.', 404)

    if new_status == 'cancelled':
        if order.status != 'pending':
            raise BusinessError('Faqat yangi buyurtmani bekor qilish mumkin.')
        # Bekor qilingan yangi buyurtmaning porsiyalarini zaxiraga qaytaramiz.
        for line in order.items.select_related('product').all():
            product = Product.objects.select_for_update().get(pk=line.product_id)
            product.stock_quantity += line.quantity
            product.is_available = True
            product.save(update_fields=['stock_quantity', 'is_available'])
    elif NEXT_STATUS.get(order.status) != new_status:
        raise BusinessError('Status ketma-ketligi noto‘g‘ri.')

    update_fields = ['status', 'updated_at']
    if role == 'courier':
        if new_status == 'picked_up':
            order.courier = user
            update_fields.append('courier')
        elif order.courier_id != user.id:
            raise BusinessError('Bu buyurtmani boshqa kuryer olib ketgan.', 403)
    order.status = new_status
    order.save(update_fields=update_fields)
    return order
