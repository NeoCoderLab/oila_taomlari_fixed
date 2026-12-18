from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import Plan, Restaurant, Membership, Branch, MenuCategory, MenuProduct, RestaurantOrder, RestaurantOrderItem
from .forms import RestaurantForm, ProductForm, CategoryForm, BranchForm
from .decorators import restaurant_member

@login_required
def saas_home(request):
    memberships=Membership.objects.filter(user=request.user,active=True).select_related('restaurant','restaurant__plan')
    return render(request,'saas_core/home.html',{'memberships':memberships})

@login_required
def create_restaurant(request):
    if request.method=='POST':
        form=RestaurantForm(request.POST)
        if form.is_valid():
            plan, _=Plan.objects.get_or_create(code='starter',defaults={'name':'Starter','monthly_price':0,'max_branches':1,'max_staff':5,'max_monthly_orders':500})
            restaurant=form.save(commit=False); restaurant.owner=request.user; restaurant.plan=plan
            base=form._slug; slug=base; i=2
            while Restaurant.objects.filter(slug=slug).exists(): slug=f'{base}-{i}'; i+=1
            restaurant.slug=slug; restaurant.save()
            Membership.objects.create(restaurant=restaurant,user=request.user,role='owner')
            Branch.objects.create(restaurant=restaurant,name='Asosiy filial',address='Manzilni sozlamalardan kiriting')
            messages.success(request,'Restoran yaratildi! Endi menyu va filialni sozlashingiz mumkin.')
            return redirect('saas_dashboard',slug=restaurant.slug)
    else: form=RestaurantForm()
    return render(request,'saas_core/form.html',{'form':form,'title':'Restoran yaratish'})

@login_required
@restaurant_member
def dashboard(request,slug):
    r=request.restaurant
    orders=r.saas_orders.all()
    stats={'orders':orders.count(),'revenue':orders.filter(status='done').aggregate(v=Sum('total'))['v'] or 0,
           'products':r.menu_products.count(),'branches':r.branches.count()}
    recent=orders.order_by('-created_at')[:8]
    return render(request,'saas_core/dashboard.html',{'restaurant':r,'stats':stats,'recent':recent,'membership':request.membership})

@login_required
@restaurant_member
def manage_menu(request,slug):
    r=request.restaurant
    category_form=CategoryForm(request.POST or None,prefix='cat')
    product_form=ProductForm(request.POST or None,prefix='prod')
    product_form.fields['category'].queryset=MenuCategory.objects.filter(restaurant=r)
    if request.method=='POST':
        if 'add_category' in request.POST and category_form.is_valid():
            category=category_form.save(commit=False); category.restaurant=r; category.save(); messages.success(request,'Kategoriya qo‘shildi.')
        elif 'add_product' in request.POST and product_form.is_valid():
            product=product_form.save(commit=False); product.restaurant=r
            if product.category.restaurant_id != r.id: return JsonResponse({'error':'Noto‘g‘ri kategoriya'},status=403)
            product.save(); messages.success(request,'Mahsulot qo‘shildi.')
        return redirect('saas_menu',slug=slug)
    products=r.menu_products.select_related('category').order_by('category__name','name')
    return render(request,'saas_core/menu.html',{'restaurant':r,'products':products,'category_form':category_form,'product_form':product_form})

@login_required
@restaurant_member
def manage_branches(request,slug):
    r=request.restaurant; form=BranchForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        if r.branches.count()>=r.plan.max_branches:
            messages.error(request,f'{r.plan.name} tarifida filial limiti: {r.plan.max_branches}.')
        else:
            branch=form.save(commit=False); branch.restaurant=r; branch.save(); messages.success(request,'Filial qo‘shildi.')
        return redirect('saas_branches',slug=slug)
    return render(request,'saas_core/branches.html',{'restaurant':r,'form':form,'branches':r.branches.all()})

@login_required
@restaurant_member
@require_POST
def update_order_status(request,slug,pk):
    order=get_object_or_404(RestaurantOrder,pk=pk,restaurant=request.restaurant)
    allowed={'new':'accepted','accepted':'preparing','preparing':'ready','ready':'delivering','delivering':'done'}
    role=request.membership.role
    role_steps={'owner':{'accepted','preparing','ready','delivering','done','cancelled'},
                'admin':{'accepted','preparing','ready','delivering','done','cancelled'},
                'manager':{'accepted','preparing','ready','delivering','done'},
                'chef':{'preparing','ready'}, 'courier':{'delivering','done'}}
    target=request.POST.get('status')
    if target not in role_steps.get(role,set()):
        return JsonResponse({'error':'Bu rol uchun amal taqiqlangan.'},status=403)
    if allowed.get(order.status)!=target and not (target=='cancelled' and order.status=='new' and request.membership.role in ('owner','admin')):
        messages.error(request,'Status ketma-ketligini buzib bo‘lmaydi.')
    else:
        order.status=target; order.save(update_fields=['status','updated_at']); messages.success(request,'Buyurtma holati yangilandi.')
    return redirect('saas_dashboard',slug=slug)

def public_menu(request,slug):
    restaurant=get_object_or_404(Restaurant,slug=slug,status='active')
    products=restaurant.menu_products.filter(available=True,portions__gt=0,category__active=True).select_related('category')
    categories=restaurant.menu_categories.filter(active=True)
    return render(request,'saas_core/public_menu.html',{'restaurant':restaurant,'products':products,'categories':categories})

@require_POST
def public_order(request,slug):
    restaurant=get_object_or_404(Restaurant,slug=slug,status='active')
    name=request.POST.get('customer_name','').strip()[:100]; phone=request.POST.get('phone','').strip()[:24]; address=request.POST.get('address','').strip()[:300]
    try: product_id=int(request.POST.get('product_id','0')); qty=int(request.POST.get('quantity','1'))
    except ValueError: return JsonResponse({'error':'Mahsulot yoki miqdor noto‘g‘ri.'},status=400)
    product=get_object_or_404(MenuProduct,pk=product_id,restaurant=restaurant,available=True)
    if not name or not phone or not address or not 1<=qty<=20: return JsonResponse({'error':'Ism, telefon, manzil va 1–20 oralig‘idagi miqdorni kiriting.'},status=400)
    with transaction.atomic():
        product=MenuProduct.objects.select_for_update().get(pk=product.pk,restaurant=restaurant)
        if product.portions<qty: return JsonResponse({'error':'Porsiya yetarli emas.'},status=400)
        total=product.price*qty
        if total<50000: return JsonResponse({'error':'Minimal buyurtma 50 000 so‘m.'},status=400)
        order=RestaurantOrder.objects.create(restaurant=restaurant,customer_name=name,phone=phone,address=address,total=total)
        RestaurantOrderItem.objects.create(order=order,product=product,product_name=product.name,unit_price=product.price,quantity=qty)
        product.portions-=qty
        if product.portions==0: product.available=False
        product.save(update_fields=['portions','available'])
    return render(request,'saas_core/order_success.html',{'restaurant':restaurant,'order':order})

@login_required
@restaurant_member
def saas_orders(request,slug):
    orders=request.restaurant.saas_orders.prefetch_related('items').order_by('-created_at')
    return render(request,'saas_core/orders.html',{'restaurant':request.restaurant,'orders':orders})
