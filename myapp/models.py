# from django.db import models
# from django.contrib.auth.models import User

# class Product(models.Model):
#     name= models.CharField(max_length=250)
#     description = models.TextField()
#     price= models.DecimalField(max_digits=10, decimal_places=2)
#     currency = models.CharField(default='usd')
#     total_unit=models.IntegerField()
    

# class Cart(models.Model):
#     user = models.ForeignKey(User , on_delete=models.CASCADE)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
    

# class CartItem(models.Model):
#     cart= models.ForeignKey(Cart, on_delete= models.CASCADE)
#     product = models.ForeignKey(Product, on_delete=models.CASCADE)
#     quantity = models.IntegerField(validators=[MinValueValidator(1)])

# class Order(models.Model):
#     user = models.ForeignKey(User, on_delete=models.CASCADE)
#     created_at = models.DateTimeField(auto_now_add=True)
#     updated_at = models.DateTimeField(auto_now=True)
#     status = models.CharField(max_length=20, choices=[('pending', 'Pending'),
#                                                       ('completed', 'Completed'),
#                                                       ('cancelled', 'Cancelled')], default='pending')
#     shipping_address = models.CharField(max_length=255)
#     total_amount= models.DecimalField(decimal_places=2)

# class OrderItem(models.Model):
#     order= models.ForeignKey(Order, on_delete=models.CASCADE)
#     product = models.ForeignKey(Product, on_delete=models.CASCADE)
#     quantity= models.IntegerField()
#     price=models.DecimalField(decimal_places=2)

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator

class Product(models.Model):
    name = models.CharField(max_length=250)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(0.01)]  # Price should be positive
    )
    currency = models.CharField(
        max_length=3,  # ISO currency codes are 3 chars
        default='USD',
        choices=[('USD', 'US Dollar'), ('EUR', 'Euro')]  # Add more as needed
    )
    total_unit = models.IntegerField(
        validators=[MinValueValidator(0)]  # Can't have negative inventory
    )
    is_active = models.BooleanField(default=True)  # For soft deletion
    
    def __str__(self):
        return f"{self.name} - {self.price}{self.currency}"

class Cart(models.Model):
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        related_name='carts'  # Better for reverse queries
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)  # To mark abandoned carts
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Cart #{self.id} - {self.user.username}"

class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart, 
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(
        Product, 
        on_delete=models.CASCADE,
        related_name='cart_items'
    )
    quantity = models.PositiveIntegerField(  # More semantic than IntegerField with validator
        default=1,
        validators=[MinValueValidator(1)]
    )
    
    class Meta:
        unique_together = ['cart', 'product']  # Prevent duplicate items
    
    def __str__(self):
        return f"{self.quantity}x {self.product.name} in Cart #{self.cart.id}"

class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    user = models.ForeignKey(
        User, 
        on_delete=models.PROTECT,  # Prevent user deletion if orders exist
        related_name='orders'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='pending'
    )
    shipping_address = models.TextField()  # TextField for multiline addresses
    total_amount = models.DecimalField(
        max_digits=12,  # Allow for larger totals
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    payment_method = models.CharField(max_length=50, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.id} - {self.user.username} - {self.status}"

class OrderItem(models.Model):
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE,
        related_name='items'
    )
    product = models.ForeignKey(
        Product, 
        on_delete=models.PROTECT,  # Protect products with existing orders
        related_name='order_items'
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )
    price = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(0.01)]
    )

    subtotal=models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.01)]
    )

    def __str__(self):
        return f"{self.quantity}x {self.product.name} @ {self.price}"


