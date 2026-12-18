from django.urls import path
from . import api_views
urlpatterns = [
 path('categories/', api_views.CategoryList.as_view()),
 path('products/', api_views.ProductList.as_view()),
 path('cart/', api_views.CartDetail.as_view()),
 path('cart/items/', api_views.CartAdd.as_view()),
 path('cart/items/<int:pk>/', api_views.CartItemDetail.as_view()),
 path('orders/', api_views.OrderListCreate.as_view()),
 path('orders/<int:pk>/', api_views.OrderDetail.as_view()),
 path('orders/<int:pk>/status/', api_views.OrderStatusUpdate.as_view()),
]
