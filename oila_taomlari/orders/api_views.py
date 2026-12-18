from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cart, CartItem, Category, Order, Product
from .permissions import role_of
from .serializers import CartItemSerializer, CategorySerializer, OrderSerializer, ProductSerializer
from .services import (MIN_ORDER, BusinessError, add_to_cart, change_status, create_order,
                       get_cart, parse_quantity)


def error_response(exc):
    return Response({'error': exc.message}, status=exc.status)


class CategoryList(generics.ListAPIView):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]


class ProductList(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Product.objects.filter(is_available=True, stock_quantity__gt=0, category__is_active=True).select_related('category')


class CartDetail(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = get_cart(request.user).items.select_related('product')
        return Response({'items': CartItemSerializer(items, many=True).data,
                         'total': sum(i.subtotal for i in items), 'minimum_order': MIN_ORDER})


class CartAdd(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            item = add_to_cart(request.user, request.data.get('product_id'),
                               request.data.get('quantity', 1))
        except BusinessError as exc:
            return error_response(exc)
        return Response(CartItemSerializer(item).data, status=201)


class CartItemDetail(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        item = get_object_or_404(CartItem, pk=pk, cart__user=request.user)
        try:
            item.quantity = parse_quantity(request.data.get('quantity'), default=item.quantity)
            other_qty = sum(item.cart.items.exclude(pk=item.pk).values_list('quantity', flat=True))
            if other_qty + item.quantity > 50:
                raise BusinessError('Bitta buyurtmada jami ko‘pi bilan 50 porsiya mumkin.')
            if item.quantity > item.product.stock_quantity:
                raise BusinessError(f'{item.product.name} dan faqat {item.product.stock_quantity} porsiya qolgan.')
        except BusinessError as exc:
            return error_response(exc)
        item.save(update_fields=['quantity'])
        return Response(CartItemSerializer(item).data)

    def delete(self, request, pk):
        get_object_or_404(CartItem, pk=pk, cart__user=request.user).delete()
        return Response(status=204)


class OrderListCreate(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = (Order.objects.filter(user=request.user)
              .prefetch_related('items').select_related('user', 'courier').order_by('-created_at'))
        return Response(OrderSerializer(qs, many=True).data)

    def post(self, request):
        try:
            order = create_order(
                request.user, request.data.get('address'), request.data.get('phone'),
                request.data.get('payment_method', 'cash'),
                request.data.get('latitude'), request.data.get('longitude'))
        except BusinessError as exc:
            return error_response(exc)
        return Response(OrderSerializer(order).data, status=201)


class OrderDetail(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(Order.objects.prefetch_related('items'), pk=pk)
        if order.user_id != request.user.id and role_of(request.user) not in ('admin', 'kitchen', 'courier'):
            return Response({'error': 'Ruxsat yo‘q.'}, status=403)
        return Response(OrderSerializer(order).data)


class OrderStatusUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        try:
            order = change_status(pk, request.user, request.data.get('status'))
        except BusinessError as exc:
            return error_response(exc)
        return Response(OrderSerializer(order).data)
