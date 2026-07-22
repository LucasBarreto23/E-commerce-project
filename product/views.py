from django.shortcuts import render, redirect, reverse, get_object_or_404
from django.views.generic.list import ListView
from django.views.generic.detail import DetailView
from django.views import View
from django.http import HttpResponse
from django.contrib import messages
from django.db.models import Q

from . import models
from profiles.models import Profile


class ProductList(ListView):
    model = models.Product
    template_name = 'product/list.html'
    context_object_name = 'products'
    paginate_by = 10
    ordering = ['-id']


class Search(ProductList):
    def get_queryset(self, *args, **kwargs):
        term = self.request.GET.get('term') or self.request.session['term']
        qs = super().get_queryset(*args, **kwargs)

        if not term:
            return qs

        self.request.session['term'] = term

        qs = qs.filter(
            Q(name__icontains=term) |
            Q(short_description__icontains=term) |
            Q(long_description__icontains=term)
        )

        self.request.session.save()
        return qs


class ProductDetail(DetailView):
    model = models.Product
    template_name = 'product/detail.html'
    context_object_name = 'product'
    slug_url_kwarg = 'slug'


class AddToCart(View):
    def get(self, *args, **kwargs):
        http_referer = self.request.META.get(
            'HTTP_REFERER',
            reverse('product:list')
        )
        variant_id = self.request.GET.get('vid')

        if not variant_id:
            messages.error(
                self.request,
                'Product does not exist'
            )
            return redirect(http_referer)

        variant = get_object_or_404(models.Variant, id=variant_id)
        variant_stock = variant.stock
        product = variant.product

        product_id = product.id
        product_name = product.name
        variant_name = variant.name or ''
        unit_price = variant.price
        sale_unit_price = variant.sale_price
        quantity = 1
        slug = product.slug
        image = product.image

        if image:
            image = image.name
        else:
            image = ''

        if variant.stock < 1:
            messages.error(
                self.request,
                'Insufficient stock'
            )
            return redirect(http_referer)

        if not self.request.session.get('cart'):
            self.request.session['cart'] = {}
            self.request.session.save()

        cart = self.request.session['cart']

        if variant_id in cart:
            cart_quantity = cart[variant_id]['quantity']
            cart_quantity += 1

            if variant_stock < cart_quantity:
                messages.warning(
                    self.request,
                    f'Insufficient stock for {cart_quantity}x of '
                    f'product "{product_name}". We added {variant_stock}x '
                    f'to your cart.'
                )
                cart_quantity = variant_stock

            cart[variant_id]['quantity'] = cart_quantity
            cart[variant_id]['line_total'] = unit_price * \
                cart_quantity
            cart[variant_id]['discounted_line_total'] = sale_unit_price * \
                cart_quantity
        else:
            cart[variant_id] = {
                'product_id': product_id,
                'product_name': product_name,
                'variant_name': variant_name,
                'variant_id': variant_id,
                'unit_price': unit_price,
                'sale_unit_price': sale_unit_price,
                'line_total': unit_price,
                'discounted_line_total': sale_unit_price,
                'quantity': 1,
                'slug': slug,
                'image': image,
            }

        self.request.session.save()

        messages.success(
            self.request,
            f'Product {product_name} {variant_name} added to your '
            f'cart {cart[variant_id]["quantity"]}x.'
        )

        return redirect(http_referer)


class RemoveFromCart(View):
    def get(self, *args, **kwargs):
        http_referer = self.request.META.get(
            'HTTP_REFERER',
            reverse('product:list')
        )
        variant_id = self.request.GET.get('vid')

        if not variant_id:
            return redirect(http_referer)

        if not self.request.session.get('cart'):
            return redirect(http_referer)

        if variant_id not in self.request.session['cart']:
            return redirect(http_referer)

        cart = self.request.session['cart'][variant_id]

        messages.success(
            self.request,
            f'Product {cart["product_name"]} {cart["variant_name"]} '
            f'removed from your cart.'
        )

        del self.request.session['cart'][variant_id]
        self.request.session.save()
        return redirect(http_referer)


class Cart(View):
    def get(self, *args, **kwargs):
        context = {
            'cart': self.request.session.get('cart', {})
        }

        return render(self.request, 'product/cart.html', context)


class IncreaseQuantity(View):
    def get(self, *args, **kwargs):
        http_referer = self.request.META.get(
            'HTTP_REFERER',
            reverse('product:list')
        )

        variant_id = self.request.GET.get('vid')

        if not variant_id or not self.request.session.get('cart'):
            return redirect(http_referer)
        
        cart = self.request.session['cart']

        if variant_id not in cart:
            return redirect(http_referer)
        
        variant = get_object_or_404(models.Variant, id=variant_id)

        new_quantity = cart[variant_id]['quantity'] + 1

        if variant.stock < new_quantity:
            messages.warning(
                self.request,
                'Insufficient stock to increase quantity.'
            )
            return redirect(http_referer)
        
        unit_price = cart[variant_id]['unit_price']
        sale_unit_price = cart[variant_id]['sale_unit_price']

        cart[variant_id]['quantity'] = new_quantity
        cart[variant_id]['line_total'] = unit_price * new_quantity
        cart[variant_id]['discounted_line_total'] = sale_unit_price * new_quantity

        self.request.session.save()
        return redirect(http_referer)

class DecreaseQuantity(View):
    def get(self, *args, **kwargs):
        http_referer = self.request.META.get(
            'HTTP_REFERER',
            reverse('product:list')
        )

        variant_id = self.request.GET.get('vid')

        if not variant_id or not self.request.session.get('cart'):
            return redirect(http_referer)
        
        cart = self.request.session['cart']

        if variant_id not in cart:
            return redirect(http_referer)
        
        variant = get_object_or_404(models.Variant, id=variant_id)

        new_quantity = cart[variant_id]['quantity'] - 1

        if variant.stock < new_quantity:
            messages.warning(
                self.request,
                'Insufficient stock to increase quantity.'
            )
            return redirect(http_referer)
        
        unit_price = cart[variant_id]['unit_price']
        sale_unit_price = cart[variant_id]['sale_unit_price']

        cart[variant_id]['quantity'] = new_quantity
        cart[variant_id]['line_total'] = unit_price * new_quantity
        cart[variant_id]['discounted_line_total'] = sale_unit_price * new_quantity

        self.request.session.save()
        return redirect(http_referer)


class CheckoutSummary(View):
    def get(self, *args, **kwargs):
        if not self.request.user.is_authenticated:
            return redirect('profile:create')

        profile = Profile.objects.filter(user=self.request.user).exists()

        if not profile:
            messages.error(
                self.request,
                'User has no profile.'
            )
            return redirect('profile:create')

        if not self.request.session.get('cart'):
            messages.error(
                self.request,
                'Cart is empty.'
            )
            return redirect('product:list')

        context = {
            'user': self.request.user,
            'cart': self.request.session['cart'],
        }

        return render(self.request, 'product/checkoutsummary.html', context)