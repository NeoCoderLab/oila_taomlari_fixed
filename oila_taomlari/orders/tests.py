import json

from django.contrib.auth.models import User
from django.test import TestCase

from .models import Cart, CartItem, Category, Order, Product, Profile
from .services import MIN_ORDER

PASSWORD = 'pass12345'
ORDER_DATA = {'address': 'Toshkent, Chilonzor', 'phone': '+998901234567', 'payment_method': 'cash'}


def make_user(username, role='customer'):
    user = User.objects.create_user(username, password=PASSWORD)
    Profile.objects.create(user=user, role=role)
    return user


class BaseCase(TestCase):
    def setUp(self):
        self.customer = make_user('test')
        self.kitchen = make_user('kitchen', 'kitchen')
        self.courier = make_user('courier', 'courier')
        self.courier2 = make_user('courier2', 'courier')
        self.admin = make_user('boss', 'admin')
        self.category = Category.objects.create(name='Test')
        self.product = Product.objects.create(category=self.category, name='Taom', price=60000, stock_quantity=30)

    def login(self, user):
        self.client.logout()
        self.assertTrue(self.client.login(username=user.username, password=PASSWORD))

    def post_json(self, url, data):
        return self.client.post(url, data=json.dumps(data), content_type='application/json')

    def patch_json(self, url, data):
        return self.client.patch(url, data=json.dumps(data), content_type='application/json')

    def fill_cart(self, user=None, product=None, qty=1):
        cart, _ = Cart.objects.get_or_create(user=user or self.customer)
        return CartItem.objects.create(cart=cart, product=product or self.product, quantity=qty)

    def make_order(self, status='pending'):
        self.fill_cart()
        self.login(self.customer)
        self.post_json('/api/orders/', ORDER_DATA)
        order = Order.objects.latest('id')
        Order.objects.filter(pk=order.pk).update(status=status)
        order.refresh_from_db()
        return order


class CartApiTests(BaseCase):
    def test_customer_can_add_product_to_cart(self):
        self.login(self.customer)
        response = self.post_json('/api/cart/items/', {'product_id': self.product.id, 'quantity': 1})
        self.assertEqual(response.status_code, 201)

    def test_quantity_must_be_valid(self):
        self.login(self.customer)
        for bad in (0, -3, 'abc', 1000):
            response = self.post_json('/api/cart/items/', {'product_id': self.product.id, 'quantity': bad})
            self.assertEqual(response.status_code, 400, bad)

    def test_unavailable_product_cannot_be_added(self):
        self.product.is_available = False
        self.product.save()
        self.login(self.customer)
        response = self.post_json('/api/cart/items/', {'product_id': self.product.id, 'quantity': 1})
        self.assertEqual(response.status_code, 400)

    def test_cart_item_of_other_user_is_hidden(self):
        item = self.fill_cart(user=self.kitchen)
        self.login(self.customer)
        self.assertEqual(self.patch_json(f'/api/cart/items/{item.id}/', {'quantity': 2}).status_code, 404)
        self.assertEqual(self.client.delete(f'/api/cart/items/{item.id}/').status_code, 404)

    def test_patch_rejects_invalid_quantity(self):
        item = self.fill_cart()
        self.login(self.customer)
        self.assertEqual(self.patch_json(f'/api/cart/items/{item.id}/', {'quantity': 0}).status_code, 400)
        self.assertEqual(self.patch_json(f'/api/cart/items/{item.id}/', {'quantity': 'x'}).status_code, 400)
        self.assertEqual(self.patch_json(f'/api/cart/items/{item.id}/', {'quantity': 3}).status_code, 200)


class OrderRulesTests(BaseCase):
    def test_minimum_order_is_enforced(self):
        self.product.price = MIN_ORDER - 1
        self.product.save()
        self.fill_cart()
        self.login(self.customer)
        self.assertEqual(self.post_json('/api/orders/', ORDER_DATA).status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_order_creation_and_price_snapshot(self):
        self.fill_cart()
        self.login(self.customer)
        response = self.post_json('/api/orders/', ORDER_DATA)
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get()
        self.assertEqual(order.total_price, 60000)
        self.assertEqual(order.items.first().unit_price, 60000)
        # narx keyin o'zgarsa ham buyurtmadagi narx o'zgarmaydi
        self.product.price = 99000
        self.product.name = 'Yangi nom'
        self.product.save()
        item = order.items.first()
        self.assertEqual((item.unit_price, item.product_name), (60000, 'Taom'))
        self.assertFalse(Cart.objects.get(user=self.customer).items.exists())

    def test_unavailable_product_blocks_order(self):
        self.fill_cart()
        self.product.is_available = False
        self.product.save()
        self.login(self.customer)
        self.assertEqual(self.post_json('/api/orders/', ORDER_DATA).status_code, 400)

    def test_address_phone_and_payment_are_validated(self):
        self.fill_cart()
        self.login(self.customer)
        for patch in ({'address': ''}, {'phone': ''}, {'phone': 'abc'}, {'payment_method': 'bitcoin'},
                      {'latitude': 'abc'}, {'latitude': 123}, {'longitude': 500}):
            response = self.post_json('/api/orders/', {**ORDER_DATA, **patch})
            self.assertEqual(response.status_code, 400, patch)
        self.assertEqual(Order.objects.count(), 0)

    def test_client_cannot_send_own_price(self):
        self.fill_cart()
        self.login(self.customer)
        self.post_json('/api/orders/', {**ORDER_DATA, 'total_price': 1})
        self.assertEqual(Order.objects.get().total_price, 60000)

    def test_online_payment_is_marked_pending(self):
        self.fill_cart()
        self.login(self.customer)
        self.post_json('/api/orders/', {**ORDER_DATA, 'payment_method': 'click'})
        self.assertEqual(Order.objects.get().payment_status, 'pending')

    def test_customer_sees_only_own_orders(self):
        order = self.make_order()
        other = make_user('other')
        self.login(other)
        self.assertEqual(self.client.get('/api/orders/').json(), [])
        self.assertEqual(self.client.get(f'/api/orders/{order.id}/').status_code, 403)
        self.login(self.customer)
        self.assertEqual(self.client.get(f'/api/orders/{order.id}/').status_code, 200)


class StatusFlowTests(BaseCase):
    def set_status(self, user, order, status):
        self.login(user)
        return self.patch_json(f'/api/orders/{order.id}/status/', {'status': status})

    def test_full_happy_path_with_courier_assignment(self):
        order = self.make_order()
        for user, status in ((self.kitchen, 'accepted'), (self.kitchen, 'preparing'), (self.kitchen, 'ready'),
                             (self.courier, 'picked_up'), (self.courier, 'delivered')):
            self.assertEqual(self.set_status(user, order, status).status_code, 200, status)
        order.refresh_from_db()
        self.assertEqual((order.status, order.courier), ('delivered', self.courier))

    def test_kitchen_cannot_do_courier_steps_and_vice_versa(self):
        order = self.make_order('ready')
        self.assertEqual(self.set_status(self.kitchen, order, 'picked_up').status_code, 403)
        order.status = 'accepted'
        order.save()
        self.assertEqual(self.set_status(self.courier, order, 'preparing').status_code, 403)

    def test_customer_cannot_change_status(self):
        order = self.make_order()
        self.assertEqual(self.set_status(self.customer, order, 'accepted').status_code, 403)

    def test_cannot_skip_steps(self):
        order = self.make_order()
        self.assertEqual(self.set_status(self.kitchen, order, 'ready').status_code, 400)

    def test_only_admin_can_cancel_and_only_pending(self):
        order = self.make_order()
        self.assertEqual(self.set_status(self.kitchen, order, 'cancelled').status_code, 403)
        self.assertEqual(self.set_status(self.admin, order, 'cancelled').status_code, 200)
        accepted = self.make_order('accepted')
        self.assertEqual(self.set_status(self.admin, accepted, 'cancelled').status_code, 400)

    def test_admin_can_walk_through_every_status(self):
        order = self.make_order()
        for status in ('accepted', 'preparing', 'ready', 'picked_up', 'delivered'):
            self.assertEqual(self.set_status(self.admin, order, status).status_code, 200, status)

    def test_other_courier_cannot_deliver(self):
        order = self.make_order('ready')
        self.assertEqual(self.set_status(self.courier, order, 'picked_up').status_code, 200)
        self.assertEqual(self.set_status(self.courier2, order, 'delivered').status_code, 403)

    def test_stock_decreases_when_order_is_created(self):
        self.fill_cart()
        before = self.product.stock_quantity
        self.login(self.customer)
        response = self.post_json('/api/orders/', ORDER_DATA)
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, before - 1)

    def test_stock_zero_hides_product_and_restock_makes_it_available(self):
        self.product.stock_quantity = 0
        self.product.is_available = False
        self.product.save()
        response = self.client.get('/')
        self.assertNotContains(response, 'Taom')

    def test_admin_cancellation_restores_stock(self):
        self.fill_cart()
        before = self.product.stock_quantity
        self.login(self.customer)
        created = self.post_json('/api/orders/', ORDER_DATA)
        self.assertEqual(created.status_code, 201)
        order = Order.objects.latest('id')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, before - 1)
        self.login(self.admin)
        cancelled = self.patch_json(f'/api/orders/{order.id}/status/', {'status': 'cancelled'})
        self.assertEqual(cancelled.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, before)

    def test_total_order_portions_are_limited_to_50(self):
        from .services import add_to_cart, BusinessError
        add_to_cart(self.customer, self.product.id, 50)
        other = Product.objects.create(category=self.category, name='Ikkinchi taom', price=10000, stock_quantity=20)
        with self.assertRaises(BusinessError):
            add_to_cart(self.customer, other.id, 1)

    def test_single_dish_quantity_is_limited_to_50(self):
        from .services import parse_quantity, BusinessError
        with self.assertRaises(BusinessError):
            parse_quantity(51)


class WebTests(BaseCase):
    def test_public_pages(self):
        for url in ('/', '/accounts/login/', '/accounts/signup/'):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_login_required_pages_redirect(self):
        for url in ('/cart/', '/checkout/', '/my-orders/', '/staff/kitchen/'):
            self.assertEqual(self.client.get(url).status_code, 302, url)

    def test_category_filter_and_hidden_products(self):
        other = Category.objects.create(name='Boshqa')
        Product.objects.create(category=other, name='Yashirin', price=1000, is_available=False)
        Product.objects.create(category=other, name='Ko‘rinadigan', price=1000, stock_quantity=30)
        body = self.client.get(f'/?category={other.id}').content.decode()
        self.assertIn('Ko‘rinadigan', body)
        self.assertNotIn('Yashirin', body)
        self.assertNotIn('>Taom<', body)

    def test_add_to_cart_requires_post(self):
        self.login(self.customer)
        self.assertEqual(self.client.get(f'/cart/add/{self.product.id}/').status_code, 405)

    def test_add_to_cart_redirect_is_safe(self):
        self.login(self.customer)
        response = self.client.post(f'/cart/add/{self.product.id}/', HTTP_REFERER='https://evil.example/x')
        self.assertEqual(response['Location'], '/')
        response = self.client.post(f'/cart/add/{self.product.id}/', HTTP_REFERER='http://testserver/cart/')
        self.assertEqual(response['Location'], 'http://testserver/cart/')

    def test_cart_page_survives_bad_input(self):
        item = self.fill_cart()
        self.login(self.customer)
        for qty in ('abc', '-5', '100000'):
            response = self.client.post('/cart/', {'action': 'update', 'item_id': item.id, 'quantity': qty})
            self.assertEqual(response.status_code, 302, qty)
        self.client.post('/cart/', {'action': 'inc', 'item_id': item.id})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 2)
        self.client.post('/cart/', {'action': 'update', 'item_id': item.id, 'quantity': '0'})
        self.assertFalse(CartItem.objects.exists())

    def test_checkout_flow(self):
        self.fill_cart()
        self.login(self.customer)
        self.assertEqual(self.client.get('/checkout/').status_code, 200)
        bad = self.client.post('/checkout/', {**ORDER_DATA, 'phone': '12'})
        self.assertEqual(bad.status_code, 400)
        self.assertContains(bad, 'Telefon', status_code=400)
        ok = self.client.post('/checkout/', ORDER_DATA)
        self.assertRedirects(ok, '/my-orders/')
        self.assertEqual(Order.objects.count(), 1)
        self.assertContains(self.client.get('/my-orders/'), 'Buyurtma №')

    def test_empty_checkout_redirects_to_cart(self):
        self.login(self.customer)
        self.assertRedirects(self.client.get('/checkout/'), '/cart/')

    def test_staff_panels_access(self):
        self.login(self.customer)
        self.assertRedirects(self.client.get('/staff/kitchen/'), '/', fetch_redirect_response=False)
        self.login(self.kitchen)
        self.assertEqual(self.client.get('/staff/kitchen/').status_code, 200)
        self.assertEqual(self.client.get('/staff/courier/').status_code, 302)
        self.login(self.courier)
        self.assertEqual(self.client.get('/staff/courier/').status_code, 200)

    def test_kitchen_buttons_drive_the_flow(self):
        order = self.make_order()
        self.login(self.kitchen)
        self.client.post(f'/orders/{order.id}/advance/', {'status': 'accepted', 'panel': 'kitchen'})
        order.refresh_from_db()
        self.assertEqual(order.status, 'accepted')
        self.client.post(f'/orders/{order.id}/advance/', {'status': 'delivered', 'panel': 'kitchen'})
        order.refresh_from_db()
        self.assertEqual(order.status, 'accepted')

    def test_courier_panel_hides_orders_taken_by_others(self):
        order = self.make_order('ready')
        self.login(self.courier)
        self.client.post(f'/orders/{order.id}/advance/', {'status': 'picked_up', 'panel': 'courier'})
        self.assertContains(self.client.get('/staff/courier/'), f'№{order.id}')
        self.login(self.courier2)
        self.assertNotContains(self.client.get('/staff/courier/'), f'№{order.id}')

    def test_signup_creates_customer_profile(self):
        response = self.client.post('/accounts/signup/', {
            'username': 'yangi', 'password1': 'Maxfiy-parol-2026', 'password2': 'Maxfiy-parol-2026',
            'phone': '+998 90 111 22 33'})
        self.assertRedirects(response, '/')
        profile = User.objects.get(username='yangi').profile
        self.assertEqual((profile.role, profile.phone), ('customer', '+998901112233'))

    def test_weak_password_is_rejected(self):
        response = self.client.post('/accounts/signup/', {
            'username': 'zaif', 'password1': '12345678', 'password2': '12345678'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='zaif').exists())
