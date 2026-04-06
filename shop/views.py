from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse  # ADDED THIS
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.conf import settings
import paypalrestsdk

from .models import (
    Product,
    Category,
    Cart,
    CartItem,
    Order,
    OrderItem
)

paypalrestsdk.configure({
    "mode": "sandbox",
    "client_id": "AVGQkcV3ZRjwryw-VpvyLOJff6KpNfYmFTHf_V9fLXmhy3k6oUuKAwO2QicnFVaCuoX33tjf0erXJIXi",
    "client_secret": "EHEc7VAQHNVGCvyM7cWxcAJq9XyQL9EpUazeJiLQUrer9ufnL0urEjdWECeq0WN7_CTnQC1J1773EmKe"
})

@login_required
def product_list(request):
    search = request.GET.get('search')
    category_id = request.GET.get('category')
    products = Product.objects.all()
    categories = Category.objects.all()
    if search:
        products = products.filter(name__icontains=search)
    if category_id:
        products = products.filter(category_id=category_id)
    return render(request, 'shop/product_list.html', {
        'products': products,
        'categories': categories
    })

@login_required
def product_detail(request, id):
    product = get_object_or_404(Product, id=id)
    related_products = Product.objects.filter(category=product.category).exclude(id=product.id)[:4]
    return render(request, 'shop/product_detail.html', {
        'product': product,
        'related_products': related_products
    })

@login_required
def home(request):
    return render(request, 'shop/home.html', {'user': request.user})

@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart, created = Cart.objects.get_or_create(user=request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    return redirect('shop:product_list')

@login_required
def cart_view(request):
    cart = Cart.objects.filter(user=request.user).first()
    items = []
    total = 0
    if cart:
        items = CartItem.objects.filter(cart=cart)
        for item in items:
            total += item.product.price * item.quantity
    return render(request, 'shop/cart.html', {'items': items, 'total': total})

@login_required
def remove_from_cart(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    item.delete()
    return redirect('shop:cart')

@login_required
def increase_quantity(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    item.quantity += 1
    item.save()
    return redirect('shop:cart')

@login_required
def decrease_quantity(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    if item.quantity > 1:
        item.quantity -= 1
        item.save()
    else:
        item.delete()
    return redirect('shop:cart')

@login_required
def checkout(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart:
        return redirect('shop:product_list')
    items = CartItem.objects.filter(cart=cart)
    total = sum(item.product.price * item.quantity for item in items)
    order = Order.objects.create(user=request.user, total_price=total)
    for item in items:
        OrderItem.objects.create(
            order=order, product=item.product,
            quantity=item.quantity, price=item.product.price
        )
    items.delete()
    return render(request, 'shop/order_success.html', {'order': order})

@login_required
def paypal_payment(request):
    cart = Cart.objects.filter(user=request.user).first()
    if not cart:
        return redirect('shop:product_list')
    items = CartItem.objects.filter(cart=cart)
    total = sum(item.product.price * item.quantity for item in items)
    total_str = "{:.2f}".format(total)

    payment = paypalrestsdk.Payment({
        "intent": "sale",
        "payer": {"payment_method": "paypal"},
        "redirect_urls": {
            # FIXED: Removed quotes around build_absolute_uri calls
            "return_url": request.build_absolute_uri(reverse('shop:payment_success')),
            "cancel_url": request.build_absolute_uri(reverse('shop:cart'))
        },
        "transactions": [{
            "item_list": {
                "items": [{
                    "name": "Sodarie Shop Order",
                    "sku": "001",
                    "price": total_str,
                    "currency": "USD",
                    "quantity": 1
                }]
            },
            "amount": {"total": total_str, "currency": "USD"},
            "description": "Order payment from Sodarie Shop"
        }]
    })

    if payment.create():
        for link in payment.links:
            if link.rel == "approval_url":
                return redirect(link.href)
    else:
        print("PAYPAL ERROR:", payment.error)
    return redirect('shop:cart')

@login_required
def payment_success(request):
    payment_id = request.GET.get('paymentId')
    payer_id = request.GET.get('PayerID')
    payment = paypalrestsdk.Payment.find(payment_id)

    if payment.execute({"payer_id": payer_id}):
        cart = Cart.objects.filter(user=request.user).first()
        items = CartItem.objects.filter(cart=cart)
        total = sum(item.product.price * item.quantity for item in items)
        order = Order.objects.create(user=request.user, total_price=total)
        for item in items:
            OrderItem.objects.create(
                order=order, product=item.product,
                quantity=item.quantity, price=item.product.price
            )
            # Reduce stock
            item.product.stock -= item.quantity
            item.product.save()
        items.delete()
        return render(request, 'shop/order_success.html', {'order': order})
    else:
        print("EXECUTE ERROR:", payment.error)
        return redirect('shop:cart')

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shop/order_history.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    items = OrderItem.objects.filter(order=order)
    return render(request, 'shop/order_detail.html', {'order': order, 'items': items})