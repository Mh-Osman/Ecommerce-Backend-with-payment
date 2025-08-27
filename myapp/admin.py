from django.contrib import admin

# Register your models here.
from django.contrib.auth.models import User

from .models import Product, Cart, CartItem, Order, OrderItem
admin.site.register(Product)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)  
