from django.shortcuts import render

# Create your views here.
from django.contrib.auth.models import User
from .serializers import UserSerializer
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from rest_framework.status import HTTP_201_CREATED
from rest_framework.permissions import AllowAny
from rest_framework.status import HTTP_400_BAD_REQUEST
from rest_framework.status import HTTP_200_OK
from rest_framework.decorators import api_view, permission_classes
from .serializers import ProductSerializer, CartItemSerializer
from .models import Product,Cart,CartItem, Order, OrderItem
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
import stripe
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponse
from django.conf import settings
import json

@api_view(['POST'])
@permission_classes([AllowAny])
def UserRegisterView(request):
    if request.method == 'POST' :
        serializer= UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=HTTP_201_CREATED)
        return Response(serializer.errors, status=HTTP_400_BAD_REQUEST)
   
@api_view(['GET','POST'])
def ProductListView(request):
    
    
    
    if request.method == 'POST' :
        if not request.user.is_authenticated:
            return Response({"detail": "Authentication credentials were not provided."}, 
                            status=HTTP_400_BAD_REQUEST)
            
        serializer= ProductSerializer(data= request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=HTTP_201_CREATED)
        return Response(serializer.errors, status=HTTP_400_BAD_REQUEST)
    
    
    
    if request.method == 'GET':
        products= Product.objects.all()
        serializer= ProductSerializer(products, many=True)
        return Response(serializer.data, status=HTTP_200_OK)
    return Response(status=HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def CartAddView(request, product_id):
    user = request.user

    # Get or create the user's cart
    cart, _ = Cart.objects.get_or_create(user=user)

    # Get the product
    product = get_object_or_404(Product, id=product_id)

    # Get or create the cart item
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)

    # If it already exists, increment quantity
    if not created:
        cart_item.quantity += 1
        cart_item.save()

    return Response({
        'message': 'Product added to cart',
        'product_id': product.id,
        'quantity': cart_item.quantity,
        'user': user.username,
    })

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def CartItemlistView(request):
    user=request.user
    cart=get_object_or_404(Cart, user=user)
    items= CartItem.objects.filter(cart=cart)
    serializer= CartItemSerializer(items , many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def checkout(request):
    stripe.api_key = settings.STRIPE_SECRET_KEY
    
    cart = get_object_or_404(Cart, user=request.user)
    items = CartItem.objects.filter(cart=cart)
    line_items = []
    total_amount = 0
    
    for item in items:
        amount = int(item.product.price * 100)
        total_amount += amount * item.quantity
        line_items.append({
            'price_data': {
                'currency': item.product.currency,
                'product_data': {'name': item.product.name},
                'unit_amount': amount,
            },
            'quantity': item.quantity,
        })
    
    session = stripe.checkout.Session.create(
        line_items=line_items,
        mode='payment',
        success_url=request.build_absolute_uri('/success/'),
        cancel_url=request.build_absolute_uri('/cancel/'),
    )
    
    # ✅ Create a pending Order in DB
    order = Order.objects.create(
        user=request.user,
        total_amount=total_amount / 100,  # store in dollars/taka
        status="pending",
        shipping_address=request.data.get("shipping_address", ""),
        transaction_id=session.id
    )
    for item in items:
        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity,
            price=item.product.price
            
        )
    # Clear the cart after checkout
    CartItem.objects.filter(cart=cart).delete()
    # cart.delete()
    return Response({'id': session.id, 'url': session.url}, status=HTTP_200_OK)

# @csrf_exempt
@api_view(['POST'])
def paymentwebhook(request, *args, **kwargs):
    print("gh")
    # payload = request.body.decode('utf-8')
    # sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    # endpoint_secret = settings.STRIPE_WEBHOOK_SECRET

    # try:
    #     event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    # except ValueError:
    #     print("⚠️ Invalid payload")
    #     return JsonResponse({'error': 'Invalid payload'}, status=400)
    # except stripe.error.SignatureVerificationError:
    #     print("⚠️ Invalid signature")
    #     return JsonResponse({'error': 'Invalid signature'}, status=400)
    
    payload = request.body
    sig_header = request.META['HTTP_STRIPE_SIGNATURE']
    event = None

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, settings.STRIPE_WEBHOOK_SECRET)
    except ValueError as e:
        return Response(status=status.HTTP_400_BAD_REQUEST)
    except stripe.error.SignatureVerificationError as e:
        return Response(status=status.HTTP_400_BAD_REQUEST)

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']

        try:
            order = Order.objects.get(transaction_id=session['id'])
        except Order.DoesNotExist:
            print(f"⚠️ No matching order for session ID {session['id']}")
            return JsonResponse({'status': 'order not found'}, status=404)

        # ✅ Update order status
        order.status = 'completed'
        order.payment_method = session.get("payment_method_types", ["card"])[0]
        order.save()

        # ✅ Reduce stock safely
        # for item in getattr(order, "items", []):
        #     product = item.product
        #     product.total_unit -= item.quantity
        #     product.save()
        
        for item in order.items.all():
            product = item.product
            product.total_unit -= item.quantity
            product.save()

        print(f"✅ Order {order.id} marked as completed")
        print('pement completed')

    else:
        print(f"Unhandled event type: {event['type']}")

    return JsonResponse({'status': 'success'}, status=200)


# import stripe
# from django.views.decorators.csrf import csrf_exempt
# from django.http import JsonResponse
# from django.conf import settings

# @csrf_exempt   # ✅ Webhooks must bypass CSRF
# def paymentwebhook(request):
#     payload = request.body
#     sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
#     event = None

#     try:
#         event = stripe.Webhook.construct_event(
#             payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
#         )
#     except ValueError:
#         # Invalid payload
#         return JsonResponse({"error": "Invalid payload"}, status=400)
#     except stripe.error.SignatureVerificationError:
#         # Invalid signature
#         return JsonResponse({"error": "Invalid signature"}, status=400)

#     # ✅ Handle the event
#     if event["type"] == "checkout.session.completed":
#         session = event["data"]["object"]
#         print(f"✅ Payment successful for session {session['id']}")

#         # Update your Order in DB here:
#         # order = Order.objects.get(transaction_id=session['id'])
#         # order.status = "completed"
#         # order.save()

#     else:
#         print(f"Unhandled event type {event['type']}")

#     return JsonResponse({"status": "success"}, status=200)
