from django.contrib import admin

from .models import Cart, CartItem, Category, Order, OrderItem, Product, Profile, DishProposal

admin.site.site_header = 'Oila taomlari — boshqaruv'
admin.site.site_title = 'Oila taomlari'
admin.site.index_title = 'Menyu va buyurtmalar'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'unit_price', 'quantity')
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total_price', 'status', 'payment_method', 'payment_status', 'courier', 'created_at')
    list_filter = ('status', 'payment_method', 'payment_status')
    search_fields = ('user__username', 'phone', 'address')
    list_select_related = ('user', 'courier')
    readonly_fields = ('total_price', 'created_at', 'updated_at')
    inlines = [OrderItemInline]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active')
    list_editable = ('is_active',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock_quantity', 'is_available')
    list_editable = ('price', 'is_available')   # taomni bir bosishda yashirish/ko'rsatish
    list_filter = ('category', 'is_available')
    search_fields = ('name',)
    actions = ['hide', 'show']

    @admin.action(description='Tanlangan taomlarni vaqtincha yashirish')
    def hide(self, request, queryset):
        queryset.update(is_available=False)

    @admin.action(description='Tanlangan taomlarni menyuda ko‘rsatish')
    def show(self, request, queryset):
        queryset.update(is_available=True)


@admin.register(DishProposal)
class DishProposalAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'proposed_portions', 'proposed_by', 'status', 'created_at')
    list_filter = ('status', 'category')
    search_fields = ('name', 'proposed_by__username')
    readonly_fields = ('created_at', 'reviewed_at', 'product')


admin.site.register([Profile, Cart, CartItem])
