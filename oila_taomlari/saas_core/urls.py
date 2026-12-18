from django.urls import path
from . import views
urlpatterns=[
 path('',views.saas_home,name='saas_home'),
 path('create/',views.create_restaurant,name='saas_create'),
 path('r/<slug:slug>/',views.public_menu,name='public_menu'),
 path('r/<slug:slug>/order/',views.public_order,name='public_order'),
 path('dashboard/<slug:slug>/',views.dashboard,name='saas_dashboard'),
 path('dashboard/<slug:slug>/menu/',views.manage_menu,name='saas_menu'),
 path('dashboard/<slug:slug>/branches/',views.manage_branches,name='saas_branches'),
 path('dashboard/<slug:slug>/orders/',views.saas_orders,name='saas_orders'),
 path('dashboard/<slug:slug>/orders/<int:pk>/status/',views.update_order_status,name='saas_order_status'),
]
