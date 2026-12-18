from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Plan,Restaurant,Membership,MenuCategory,MenuProduct,RestaurantOrder

class TenantIsolationTests(TestCase):
 def setUp(self):
  U=get_user_model(); self.a=U.objects.create_user('owner_a',password='StrongPass123!'); self.b=U.objects.create_user('owner_b',password='StrongPass123!')
  self.plan=Plan.objects.create(name='Starter',code='starter-test',max_branches=1,max_staff=5,max_monthly_orders=100)
  self.ra=Restaurant.objects.create(name='A Cafe',slug='a-cafe',owner=self.a,plan=self.plan)
  self.rb=Restaurant.objects.create(name='B Cafe',slug='b-cafe',owner=self.b,plan=self.plan)
  Membership.objects.create(restaurant=self.ra,user=self.a,role='owner'); Membership.objects.create(restaurant=self.rb,user=self.b,role='owner')
 def test_other_tenant_dashboard_denied(self):
  c=Client(); c.login(username='owner_a',password='StrongPass123!')
  response=c.get(reverse('saas_dashboard',kwargs={'slug':'b-cafe'}))
  self.assertEqual(response.status_code,302)
 def test_public_menu_is_tenant_scoped(self):
  ca=MenuCategory.objects.create(restaurant=self.ra,name='Food')
  cb=MenuCategory.objects.create(restaurant=self.rb,name='Food')
  MenuProduct.objects.create(restaurant=self.ra,category=ca,name='A product',price=60000,portions=5)
  MenuProduct.objects.create(restaurant=self.rb,category=cb,name='B product',price=60000,portions=5)
  response=Client().get(reverse('public_menu',kwargs={'slug':'a-cafe'}))
  self.assertContains(response,'A product'); self.assertNotContains(response,'B product')
 def test_minimum_order_is_enforced(self):
  category=MenuCategory.objects.create(restaurant=self.ra,name='Food')
  product=MenuProduct.objects.create(restaurant=self.ra,category=category,name='Cheap food',price=30000,portions=5)
  response=Client().post(reverse('public_order',kwargs={'slug':'a-cafe'}),{'product_id':product.pk,'quantity':1,'customer_name':'Test','phone':'998901234567','address':'Tashkent'})
  self.assertEqual(response.status_code,400)
  self.assertFalse(RestaurantOrder.objects.filter(restaurant=self.ra).exists())

 def test_order_reduces_stock(self):
  category=MenuCategory.objects.create(restaurant=self.ra,name='Food')
  product=MenuProduct.objects.create(restaurant=self.ra,category=category,name='Meal',price=60000,portions=3)
  response=Client().post(reverse('public_order',kwargs={'slug':'a-cafe'}),{'product_id':product.pk,'quantity':2,'customer_name':'Test','phone':'998901234567','address':'Tashkent'})
  self.assertEqual(response.status_code,200)
  product.refresh_from_db()
  self.assertEqual(product.portions,1)
  self.assertEqual(RestaurantOrder.objects.filter(restaurant=self.ra).count(),1)

 def test_order_cannot_reference_other_tenant_product(self):
  ca=MenuCategory.objects.create(restaurant=self.ra,name='Food')
  cb=MenuCategory.objects.create(restaurant=self.rb,name='Food')
  foreign=MenuProduct.objects.create(restaurant=self.rb,category=cb,name='Foreign food',price=60000,portions=5)
  c=Client(); response=c.post(reverse('public_order',kwargs={'slug':'a-cafe'}),{'product_id':foreign.pk,'quantity':1,'customer_name':'Test','phone':'998901234567','address':'Tashkent'})
  self.assertEqual(response.status_code,404)
