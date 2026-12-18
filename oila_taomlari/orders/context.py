from .models import CartItem
from .permissions import role_of


def shop(request):
    """Barcha shablonlarga: foydalanuvchi roli va savatdagi mahsulotlar soni."""
    user = request.user
    if not user.is_authenticated:
        return {'user_role': None, 'cart_count': 0}
    count = sum(CartItem.objects.filter(cart__user=user).values_list('quantity', flat=True))
    return {'user_role': role_of(user), 'cart_count': count}
