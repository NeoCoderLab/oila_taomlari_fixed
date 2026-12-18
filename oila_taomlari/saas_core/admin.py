from django.contrib import admin
from .models import Plan, Restaurant, Membership, Branch, MenuCategory, MenuProduct, RestaurantOrder, RestaurantOrderItem

class MembershipInline(admin.TabularInline): model=Membership; extra=0
class BranchInline(admin.TabularInline): model=Branch; extra=0
@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display=('name','slug','owner','plan','status','created_at')
    list_filter=('status','plan'); search_fields=('name','slug','owner__username')
    inlines=[MembershipInline,BranchInline]
@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin): list_display=('name','monthly_price','max_branches','max_staff','max_monthly_orders','active')
@admin.register(MenuProduct)
class MenuProductAdmin(admin.ModelAdmin): list_display=('name','restaurant','category','price','portions','available'); list_filter=('restaurant','available')
@admin.register(RestaurantOrder)
class RestaurantOrderAdmin(admin.ModelAdmin): list_display=('id','restaurant','customer_name','total','status','created_at'); list_filter=('restaurant','status')
admin.site.register([Membership,Branch,MenuCategory,RestaurantOrderItem])
