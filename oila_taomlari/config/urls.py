from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from orders import views
urlpatterns = [
    path('admin/', admin.site.urls),
    path('saas/', include('saas_core.urls')),
    path('', RedirectView.as_view(url='/saas/', permanent=False), name='home'),
    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('checkout/', views.checkout, name='checkout'),
    path('my-orders/', views.my_orders, name='my_orders'),
    path('staff/kitchen/', views.kitchen, name='kitchen'),
    path('staff/admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('staff/proposals/<int:pk>/review/', views.review_proposal, name='review_proposal'),
    path('staff/products/<int:pk>/restock/', views.restock_product, name='restock_product'),
    path('staff/courier/', views.courier, name='courier'),
    path('orders/<int:pk>/advance/', views.advance_order, name='advance_order'),
    path('api/', include('orders.api_urls')),
    path('accounts/signup/', views.signup, name='signup'),
    path('accounts/', include('django.contrib.auth.urls')),
]
