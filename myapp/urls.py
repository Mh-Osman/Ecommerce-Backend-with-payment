from django.db import models

from django.contrib import admin
from django.urls import path,include
from .views import UserRegisterView,ProductListView , CartAddView,checkout,CartItemlistView, paymentwebhook

urlpatterns = [
    path('api/register/', UserRegisterView, name='user-register'),
    path('api/products/',ProductListView,name='product-list'),
    path('api/add/cart/<int:product_id>/', CartAddView, name='cart-add'),
    path('api/cartitems/', CartItemlistView, name='cart-item-list'),
    path('api/checkout/', checkout, name='checkout'),
    # In urls.py, add leading slash
    path('api/payment/webhook/', paymentwebhook, name='payment-webhook'),
]
