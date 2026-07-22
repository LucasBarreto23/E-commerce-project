from django.shortcuts import render, redirect, reverse
from django.views.generic import ListView, DetailView
from django.views import View
from django.http import HttpResponse
from django.contrib import messages

from utils import utils

from .models import OrderItem, Order
from product.models import Variant

class DispatchLoginRequired(View):
    def dispatch(self, request, *args, **kwargs):
        if not self.request.user.is_authenticated:
            return redirect('profile:create')

        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self, *args, **kwargs):
        qs = super().get_queryset(*args, **kwargs)
        qs = qs.filter(user=self.request.user)
        return qs

class Pay(DispatchLoginRequired,DetailView):
    template_name = 'order/pay.html'
    model = Order
    pk_url_kwarg = 'pk'
    context_object_name = 'order'


class SaveOrder(View):
    def get(self, *args, **kwargs):
        if not self.request.user.is_authenticated:
            messages.error(
                self.request,
                'You need to log in'
            )
            return redirect('profile:create')
        

        if not self.request.session.get('cart'):
            messages.error(
                self.request,
                'Empty cart'
            )
            return redirect('product:list')


        cart = self.request.session.get('cart')
        cart_variant_ids = [v for v in cart] 

        db_variants = list(
            Variant.objects.select_related('product')
            .filter(id__in=cart_variant_ids)
            )
        
        cart_total_qty = utils.cart_total_qty(cart)
        cart_total_values = utils.cart_totals(cart)

        order = Order(
            user=self.request.user,
            total=cart_total_values,
            qty_total=cart_total_qty,
            status='C',
        )

        order.save()

        for variant in db_variants:
            vid = str(variant.id)
            stock = variant.stock
            qty_cart = cart[vid]['quantity']
            unit_price = cart[vid]['unit_price']
            sale_unit_price = cart[vid]['sale_unit_price']


            error_msg = ''

            if stock < qty_cart:
                qty_cart = stock
                cart[vid]['line_total'] = unit_price * stock
                cart[vid]['discounted_line_total'] = sale_unit_price * stock

                error_msg = 'Some items in your cart are out of stock' \
                    'We descreased the quantity of these products. Please' \
                    'check which products were affected.'

            
            if error_msg:
                messages.error(self.request,error_msg)
                self.request.session.save()
                return redirect('product:cart')
            

        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    product=v['product_name'],
                    product_id=v['product_id'],
                    variant=v['variant_name'],
                    variant_id=v['variant_id'],
                    price=v['line_total'],
                    sale_price=v['discounted_line_total'],
                    quantity=v['quantity'],
                    image=v['image'],
                ) for v in cart.values()
            ]
        )


        del self.request.session['cart']
        return redirect(
            reverse(
                'order:pay',
                kwargs={
                    'pk':order.pk
                }
            )
        )
    

class Detail(DispatchLoginRequired, DetailView):
    model = Order
    context_object_name = 'order'
    template_name = 'order/detail.html'
    pk_url_kwarg = 'pk'    

class List(DispatchLoginRequired, ListView):
    model = Order
    context_object_name = 'orders'
    template_name = 'order/list.html'
    paginate_by = 10
    ordering = ['-id']