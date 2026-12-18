from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from orders.models import Category, Product, Profile

USERS = [
    ('customer', 'customer123', 'customer'),
    ('kitchen', 'kitchen123', 'kitchen'),
    ('courier', 'courier123', 'courier'),
    ('admin', 'admin123', 'admin'),
]

MENU = {
    'Milliy taomlar': [
        ('Osh', 30000, 'An’anaviy o‘zbek oshi'),
        ('Manti', 25000, 'Go‘shtli manti'),
        ('Norin', 28000, 'An’anaviy norin'),
        ('Somsa (3 dona)', 18000, 'Go‘shtli somsa'),
        ('Lag‘mon', 27000, 'Qo‘lda cho‘zilgan lag‘mon'),
    ],
    'Sho‘rvalar': [
        ('Sho‘rva', 22000, 'Uy uslubidagi sho‘rva'),
        ('Mastava', 21000, 'Guruchli, sabzavotli mastava'),
    ],
    'Ichimliklar': [
        ('Ko‘k choy', 8000, 'Choynakda, 4 kishilik'),
        ('Ayron', 9000, 'Sovuq, uy ayroni'),
        ('Kompot', 10000, 'Mevali kompot'),
    ],
    'Shirinliklar': [
        ('Chak-chak', 15000, 'Asalli chak-chak'),
        ('Qatlama', 12000, 'Qatlamali issiq non'),
    ],
}
UNAVAILABLE = ('Dimlama', 'Milliy taomlar', 35000, 'Bugun tugagan — admin panelda ko‘rsatish mumkin')


class Command(BaseCommand):
    help = 'Demo foydalanuvchilar va menyu yaratadi (qayta ishga tushirsa ham xavfsiz).'

    def handle(self, *args, **kwargs):
        for username, password, role in USERS:
            user, _ = User.objects.get_or_create(username=username, defaults={'email': f'{username}@example.local'})
            user.set_password(password)
            if role == 'admin':
                user.is_staff = user.is_superuser = True
            user.save()
            Profile.objects.update_or_create(user=user, defaults={'role': role, 'phone': '+998900000000'})

        for category_name, dishes in MENU.items():
            category, _ = Category.objects.get_or_create(name=category_name)
            for name, price, description in dishes:
                Product.objects.get_or_create(
                    name=name, defaults={'category': category, 'price': price,
                                         'description': description, 'is_available': True, 'stock_quantity': 30})
        name, category_name, price, description = UNAVAILABLE
        category = Category.objects.get(name=category_name)
        Product.objects.get_or_create(
            name=name, defaults={'category': category, 'price': price,
                                 'description': description, 'is_available': False, 'stock_quantity': 0})
        self.stdout.write(self.style.SUCCESS('Demo ma’lumotlar yaratildi.'))
