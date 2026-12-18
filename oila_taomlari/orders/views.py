from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import SignUpForm, DishProposalForm
from .models import Category, CartItem, Order, Product, DishProposal
from .permissions import role_of
from .services import (MIN_ORDER, BusinessError, add_to_cart as add_item, change_status,
                       create_order, get_cart, parse_quantity)


def _back(request, fallback='home'):
    """Faqat o'z saytimizga qaytaradi (ochiq redirect'dan himoya)."""
    url = request.META.get('HTTP_REFERER')
    if url and url_has_allowed_host_and_scheme(
            url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return redirect(url)
    return redirect(fallback)


def home(request):
    categories = Category.objects.filter(is_active=True)
    products = (Product.objects.filter(is_available=True, stock_quantity__gt=0, category__is_active=True)
                .select_related('category').order_by('category_id', 'id'))
    selected = request.GET.get('category', '')
    selected = int(selected) if selected.isdigit() else None
    if selected:
        products = products.filter(category_id=selected)
    return render(request, 'home.html', {
        'products': products, 'categories': categories, 'selected': selected})


@login_required
def cart_view(request):
    cart = get_cart(request.user)
    if request.method == 'POST':
        item = get_object_or_404(CartItem, pk=request.POST.get('item_id'), cart=cart)
        action = request.POST.get('action')
        try:
            if action == 'remove':
                item.delete()
            elif action in ('inc', 'dec'):
                new_qty = item.quantity + (1 if action == 'inc' else -1)
                if new_qty < 1:
                    item.delete()
                else:
                    new_qty = parse_quantity(new_qty)
                    other_qty = sum(cart.items.exclude(pk=item.pk).values_list('quantity', flat=True))
                    if other_qty + new_qty > 50:
                        raise BusinessError('Bitta buyurtmada jami ko‘pi bilan 50 porsiya mumkin.')
                    if new_qty > item.product.stock_quantity:
                        raise BusinessError(f'{item.product.name} dan faqat {item.product.stock_quantity} porsiya qolgan.')
                    item.quantity = new_qty
                    item.save(update_fields=['quantity'])
            else:
                qty = parse_quantity(request.POST.get('quantity'), allow_zero=True)
                if qty == 0:
                    item.delete()
                else:
                    other_qty = sum(cart.items.exclude(pk=item.pk).values_list('quantity', flat=True))
                    if other_qty + qty > 50:
                        raise BusinessError('Bitta buyurtmada jami ko‘pi bilan 50 porsiya mumkin.')
                    if qty > item.product.stock_quantity:
                        raise BusinessError(f'{item.product.name} dan faqat {item.product.stock_quantity} porsiya qolgan.')
                    item.quantity = qty
                    item.save(update_fields=['quantity'])
        except BusinessError as exc:
            messages.error(request, exc.message)
        return redirect('cart')

    items = cart.items.select_related('product__category')
    total = sum(i.subtotal for i in items)
    unavailable = [i for i in items if not (i.product.is_available and i.product.category.is_active and i.product.stock_quantity >= i.quantity)]
    return render(request, 'cart.html', {
        'items': items, 'total': total, 'minimum': MIN_ORDER,
        'remaining': max(0, MIN_ORDER - total),
        'percent': min(100, int(total * 100 / MIN_ORDER)),
        'unavailable': unavailable})


@login_required
@require_POST
def add_to_cart(request, product_id):
    try:
        item = add_item(request.user, product_id)
        messages.success(request, f'«{item.product.name}» savatga qo‘shildi.')
    except BusinessError as exc:
        messages.error(request, exc.message)
    return _back(request)


@login_required
def checkout(request):
    cart = get_cart(request.user)
    items = list(cart.items.select_related('product__category'))
    total = sum(i.subtotal for i in items)
    if not items:
        messages.info(request, 'Savat bo‘sh. Avval menyudan taom tanlang.')
        return redirect('cart')

    phone = getattr(getattr(request.user, 'profile', None), 'phone', '')
    form = {'address': '', 'phone': phone, 'payment_method': 'cash'}
    status = 200
    if request.method == 'POST':
        form = {
            'address': request.POST.get('address', ''),
            'phone': request.POST.get('phone', ''),
            'payment_method': request.POST.get('payment_method', 'cash'),
        }
        try:
            order = create_order(request.user, **form)
        except BusinessError as exc:
            messages.error(request, exc.message)
            status = 400
        else:
            messages.success(request, f'Buyurtma №{order.pk} qabul qilindi. Holatini shu sahifada kuzatishingiz mumkin.')
            return redirect('my_orders')
    return render(request, 'checkout.html', {'items': items, 'total': total, 'form': form}, status=status)


@login_required
def my_orders(request):
    orders = (Order.objects.filter(user=request.user)
              .prefetch_related('items').select_related('courier').order_by('-created_at'))
    return render(request, 'orders.html', {'orders': orders})


def _staff_panel(request, roles, template_title, panel, queryset, denied):
    if role_of(request.user) not in roles:
        messages.error(request, denied)
        return redirect('home')
    return render(request, 'staff.html', {
        'title': template_title, 'panel': panel,
        'orders': queryset.prefetch_related('items').select_related('user')})


@login_required
def kitchen(request):
    if role_of(request.user) not in ('kitchen', 'admin'):
        messages.error(request, 'Bu sahifa faqat oshxona xodimlari uchun.')
        return redirect('home')
    form = DishProposalForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        proposal = form.save(commit=False)
        proposal.proposed_by = request.user
        proposal.save()
        messages.success(request, 'Yangi taom admin tasdig‘iga yuborildi. Tasdiqlangach menyuda paydo bo‘ladi.')
        return redirect('kitchen')
    orders = Order.objects.filter(status__in=['pending', 'accepted', 'preparing', 'ready']).prefetch_related('items').select_related('user').order_by('created_at')
    proposals = DishProposal.objects.filter(proposed_by=request.user).select_related('category').order_by('-created_at')
    stock = Product.objects.select_related('category').order_by('category__name', 'name')
    return render(request, 'staff.html', {'title':'Oshxona boshqaruvi','panel':'kitchen','orders':orders,'form':form,'proposals':proposals,'stock':stock})


@login_required
def admin_dashboard(request):
    if role_of(request.user) != 'admin':
        messages.error(request, 'Bu sahifa faqat administrator uchun.')
        return redirect('home')
    proposals = DishProposal.objects.filter(status='pending').select_related('category', 'proposed_by').order_by('created_at')
    products = Product.objects.select_related('category').order_by('category__name', 'name')
    return render(request, 'admin_dashboard.html', {'proposals': proposals, 'products': products})


@login_required
@require_POST
def review_proposal(request, pk):
    if role_of(request.user) != 'admin':
        messages.error(request, 'Faqat administrator tasdiqlashi mumkin.')
        return redirect('home')
    try:
        with transaction.atomic():
            proposal = DishProposal.objects.select_for_update().get(pk=pk, status='pending')
            action = request.POST.get('action')
            if action == 'approve':
                price = int(request.POST.get('price', '0'))
                if price < 1:
                    raise ValueError
                product = Product.objects.create(
                    category=proposal.category, name=proposal.name, description=proposal.description,
                    image_url=proposal.image_url, price=price, stock_quantity=proposal.proposed_portions,
                    is_available=True)
                proposal.status = 'approved'
                proposal.admin_price = price
                proposal.product = product
                proposal.reviewed_at = timezone.now()
                proposal.save(update_fields=['status','admin_price','product','reviewed_at'])
                messages.success(request, f'«{product.name}» {product.stock_quantity} porsiya bilan menyuga qo‘shildi.')
            elif action == 'reject':
                proposal.status = 'rejected'
                proposal.admin_note = request.POST.get('note', '').strip()[:255]
                proposal.reviewed_at = timezone.now()
                proposal.save(update_fields=['status','admin_note','reviewed_at'])
                messages.info(request, 'Taom taklifi rad etildi.')
            else:
                messages.error(request, 'Noma’lum amal.')
    except (DishProposal.DoesNotExist, ValueError):
        messages.error(request, 'Taklif topilmadi yoki narx noto‘g‘ri kiritildi.')
    return redirect('admin_dashboard')


@login_required
@require_POST
def restock_product(request, pk):
    if role_of(request.user) not in ('kitchen', 'admin'):
        messages.error(request, 'Ombor miqdorini faqat oshxona yangilashi mumkin.')
        return redirect('home')
    try:
        amount = int(request.POST.get('quantity', '0'))
        if amount < 1 or amount > 500:
            raise ValueError
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=pk)
            product.stock_quantity += amount
            product.is_available = True
            product.save(update_fields=['stock_quantity', 'is_available'])
        messages.success(request, f'«{product.name}» zaxirasiga {amount} porsiya qo‘shildi. Jami: {product.stock_quantity}.')
    except (ValueError, Product.DoesNotExist):
        messages.error(request, 'Porsiya miqdori noto‘g‘ri yoki taom topilmadi.')
    return redirect('kitchen')


@login_required
def courier(request):
    qs = Order.objects.filter(status__in=['ready', 'picked_up']).order_by('created_at')
    if role_of(request.user) == 'courier':
        # tayyor buyurtmalar hammaga ko'rinadi, olib ketilganlar — faqat o'z kuryerigagina
        qs = qs.filter(Q(status='ready') | Q(status='picked_up', courier=request.user))
    return _staff_panel(request, ('courier', 'admin'), 'Kuryer paneli', 'courier', qs,
                        'Bu sahifa faqat kuryerlar uchun.')


@login_required
@require_POST
def advance_order(request, pk):
    try:
        order = change_status(pk, request.user, request.POST.get('status'))
        messages.success(request, f'Buyurtma №{order.pk}: {order.get_status_display().lower()}.')
    except BusinessError as exc:
        messages.error(request, exc.message)
    return redirect('courier' if request.POST.get('panel') == 'courier' else 'kitchen')


def signup(request):
    if request.user.is_authenticated:
        return redirect('home')
    form = SignUpForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.save())
        messages.success(request, 'Xush kelibsiz! Menyudan taom tanlashingiz mumkin.')
        return redirect('home')
    return render(request, 'registration/signup.html', {'form': form})
