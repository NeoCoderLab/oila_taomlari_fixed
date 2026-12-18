import re

from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator

class Profile(models.Model):
    class Role(models.TextChoices):
        CUSTOMER='customer','Mijoz'
        KITCHEN='kitchen','Oshxona'
        COURIER='courier','Kuryer'
        ADMIN='admin','Administrator'
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    def __str__(self): return f'{self.user.username} ({self.get_role_display()})'

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    def __str__(self): return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    stock_quantity = models.PositiveIntegerField(default=0, help_text='Oshxonada mavjud porsiyalar soni')
    is_available = models.BooleanField(default=True)
    image_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

    EMOJI_HINTS = (
        ('osh', '🍛'), ('plov', '🍛'), ('manti', '🥟'), ('somsa', '🥧'), ('norin', '🍜'),
        ('lagmon', '🍜'), ('shorva', '🍲'), ('mastava', '🍲'), ('dimlama', '🥘'),
        ('choy', '🫖'), ('kompot', '🧃'), ('ayron', '🥛'), ('sok', '🧃'),
        ('chak', '🍯'), ('qatlama', '🥞'), ('halva', '🍬'),
    )

    @property
    def emoji(self):
        name = self.name.lower()
        for mark in '‘’ʻʼ\'`':
            name = name.replace(mark, '')
        words = re.findall(r'[a-z]+', name)
        for hint, emoji in self.EMOJI_HINTS:
            if any(word.startswith(hint) for word in words):
                return emoji
        return '🍽️'

class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart')
    updated_at = models.DateTimeField(auto_now=True)

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])
    class Meta: unique_together = ('cart','product')
    @property
    def subtotal(self): return self.product.price * self.quantity

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING='pending','Yangi'
        ACCEPTED='accepted','Qabul qilindi'
        PREPARING='preparing','Tayyorlanmoqda'
        READY='ready','Tayyor'
        PICKED_UP='picked_up','Kuryer olib ketdi'
        DELIVERED='delivered','Yetkazildi'
        CANCELLED='cancelled','Bekor qilindi'
    class PaymentMethod(models.TextChoices):
        CASH='cash','Naqd'
        CLICK='click','Click'
        PAYME='payme','Payme'
    class PaymentStatus(models.TextChoices):
        UNPAID='unpaid','To‘lanmagan'
        PENDING='pending','Kutilmoqda'
        PAID='paid','To‘langan'
        FAILED='failed','Muvaffaqiyatsiz'
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders')
    address = models.CharField(max_length=500)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    phone = models.CharField(max_length=20)
    total_price = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    payment_status = models.CharField(max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    courier = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='delivery_orders')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return f'#{self.pk} — {self.user.username}'

    FLOW = ('pending', 'accepted', 'preparing', 'ready', 'picked_up', 'delivered')

    @property
    def progress(self):
        """Buyurtma bosqichlari ro'yxati (mijoz sahifasidagi holat chizig'i uchun)."""
        if self.status not in self.FLOW:
            return []
        labels = dict(self.Status.choices)
        current = self.FLOW.index(self.status)
        return [{'label': labels[s], 'done': i < current, 'current': i == current}
                for i, s in enumerate(self.FLOW)]

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=150)
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    @property
    def subtotal(self): return self.unit_price * self.quantity


class DishProposal(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Tasdiq kutilmoqda'
        APPROVED = 'approved', 'Tasdiqlandi'
        REJECTED = 'rejected', 'Rad etildi'

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='proposals')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True)
    proposed_portions = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    proposed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='dish_proposals')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    admin_price = models.PositiveIntegerField(null=True, blank=True, validators=[MinValueValidator(1)])
    product = models.ForeignKey(Product, null=True, blank=True, on_delete=models.SET_NULL, related_name='source_proposals')
    admin_note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'{self.name} — {self.get_status_display()}'
