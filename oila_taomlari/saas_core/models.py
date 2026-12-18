import uuid
from django.conf import settings
from django.db import models
from django.utils.text import slugify

class Plan(models.Model):
    name = models.CharField(max_length=40, unique=True)
    code = models.SlugField(unique=True)
    monthly_price = models.PositiveIntegerField(default=0)
    max_branches = models.PositiveIntegerField(default=1)
    max_staff = models.PositiveIntegerField(default=5)
    max_monthly_orders = models.PositiveIntegerField(default=500)
    active = models.BooleanField(default=True)
    def __str__(self): return self.name

class Restaurant(models.Model):
    class Status(models.TextChoices):
        ACTIVE='active','Faol'
        SUSPENDED='suspended','To‘xtatilgan'
    name = models.CharField(max_length=140)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True)
    phone = models.CharField(max_length=24, blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='owned_restaurants')
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT, related_name='restaurants')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self,*args,**kwargs):
        if not self.slug: self.slug = slugify(self.name) or uuid.uuid4().hex[:8]
        super().save(*args,**kwargs)
    def __str__(self): return self.name

class Membership(models.Model):
    class Role(models.TextChoices):
        OWNER='owner','Egasi'
        ADMIN='admin','Administrator'
        MANAGER='manager','Menejer'
        CHEF='chef','Oshpaz'
        CASHIER='cashier','Kassir'
        COURIER='courier','Kuryer'
        WAREHOUSE='warehouse','Omborchi'
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='restaurant_memberships')
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MANAGER)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=['restaurant','user'], name='uniq_restaurant_member')]

class Branch(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='branches')
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=255)
    phone = models.CharField(max_length=24, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: constraints=[models.UniqueConstraint(fields=['restaurant','name'], name='uniq_branch_name_per_restaurant')]
    def __str__(self): return f'{self.restaurant.name} — {self.name}'

class MenuCategory(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='menu_categories')
    name = models.CharField(max_length=100)
    active = models.BooleanField(default=True)
    class Meta: constraints=[models.UniqueConstraint(fields=['restaurant','name'], name='uniq_menu_category_per_restaurant')]
    def __str__(self): return self.name

class MenuProduct(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='menu_products')
    category = models.ForeignKey(MenuCategory, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    price = models.PositiveIntegerField()
    portions = models.PositiveIntegerField(default=0)
    available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: indexes=[models.Index(fields=['restaurant','available'])]
    def __str__(self): return self.name

class RestaurantOrder(models.Model):
    class Status(models.TextChoices):
        NEW='new','Yangi'
        ACCEPTED='accepted','Qabul qilindi'
        PREPARING='preparing','Tayyorlanmoqda'
        READY='ready','Tayyor'
        DELIVERING='delivering','Yetkazilmoqda'
        DONE='done','Yakunlandi'
        CANCELLED='cancelled','Bekor qilindi'
    restaurant = models.ForeignKey(Restaurant, on_delete=models.PROTECT, related_name='saas_orders')
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name='orders', null=True, blank=True)
    customer_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=24)
    address = models.CharField(max_length=300)
    total = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    def __str__(self): return f'{self.restaurant.name} #{self.pk}'

class RestaurantOrderItem(models.Model):
    order = models.ForeignKey(RestaurantOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(MenuProduct, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=140)
    unit_price = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()
