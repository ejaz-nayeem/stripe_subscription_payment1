from django.shortcuts import render

import stripe
from django.conf import settings
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.models import User
from dateutil.relativedelta import relativedelta

from .models import Subscription, Order
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication

stripe.api_key = settings.STRIPE_SECRET_KEY
authentication_classes = [JWTAuthentication] # This should be set in settings as default
permission_classes = [IsAuthenticated]
from rest_framework_simplejwt.authentication import JWTAuthentication


class SubscriptionStatusView(APIView):
    """
    Checks subscription status. If user is not subscribed, gives them
    a free 30-day Basic Plan subscription. Does NOT handle payments.
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
         # Check if the user has an existing and active subscription

        if hasattr(request.user, 'subscription') and request.user.subscription.is_active():
            return Response({"message": "You are already subscribed."}) 
        
        # If they are not actively subscribed (either new or expired),
        # create/update their record for a new 30-day "Basic" trial.
        start_date = timezone.now()
        end_date = start_date + relativedelta(days=30)
        
        Subscription.objects.update_or_create(
            user=request.user,
            defaults={
                'stripe_price_id': settings.STRIPE_BASIC_PLAN_PRICE_ID,
                'status': Subscription.Status.ACTIVE,
                'start_date': start_date,
                'end_date': end_date,
            }
        )
        return Response({"message": "You are subscribed for the Basic plan."})

class ProductPurchaseView(APIView):
    """
    Handles one-time product purchases. Requires an active subscription.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # 1. Gatekeeper: Check for an active subscription first
        if not (hasattr(request.user, 'subscription') and request.user.subscription.is_active()):
            # This covers users who have never subscribed OR whose subscription expired
            return Response({"error": "You are not subscribed or your subscription has expired."}, status=status.HTTP_403_FORBIDDEN)
        
        # 2. Get the product ID from the request body
        product_price_id = request.data.get('product_price_id')
        if not product_price_id:
            return Response({"error": "A product_price_id is required."}, status=status.HTTP_400_BAD_REQUEST)
            
        # For simplicity, we hardcode product details here
        # In a real app, you might look these up from the database
        if product_price_id == settings.STRIPE_NETFLIX_PRICE_ID:
            product_name = "Netflix"
            price_in_cents = 500 # 5.00 USD
        else:
            return Response({"error": "Invalid product ID."}, status=status.HTTP_400_BAD_REQUEST)

        # 3. Proceed with the one-time payment logic
        try:
            # Create a pending Order record in our database
            order = Order.objects.create(
                user=request.user,
                product_name=product_name,
                price=price_in_cents / 100
            )

            # Create the Stripe Checkout Session for a ONE-TIME PAYMENT
            checkout_session = stripe.checkout.Session.create(
                line_items=[{'price': product_price_id, 'quantity': 1}],
                mode='subscription', # CRITICAL: 
                metadata={'order_id': order.id}, # Use the order ID for the webhook
                success_url=settings.SUCCESS_URL,
                cancel_url=settings.CANCEL_URL,
            )
            return Response({'checkout_url': checkout_session.url})
        except Exception as e:
            return Response(
                {'error': f'Something went wrong: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )       
        
       


@csrf_exempt
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET
    event = None

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # Case 1: Finalizing a one-time purchase
        if session.mode == 'payment' and session.metadata.get('order_id'):
            order_id = session.metadata.get('order_id')
            try:
                order = Order.objects.get(id=order_id)
                if order.status == Order.Status.PENDING:
                    order.status = Order.Status.COMPLETED
                    order.save()
                    print(f"Webhook (Payment): Order {order_id} marked as COMPLETED.")
    
            except Order.DoesNotExist:
                print(f"Webhook (Payment) Error: Order with id={order_id} not found.")
                
        # Case 2: Finalizing a paid subscription (for future use)
        elif session.mode == 'subscription' and session.metadata.get('user_id'):
            # This logic remains the same for handling paid sign-ups
            # ... (the update_or_create logic for Subscription model) ...
            print(f"Webhook (Subscription): Subscription created/updated.")
            
        else:
            print(f"Unhandled event type {event['type']}")
        
        return HttpResponse(status=200)

# KEEP: This example view is very useful
class ProtectedFeatureView(APIView):
    def get(self, request):
        if not request.user.is_authenticated:
            return Response({"error": "Authentication required."}, status=403)
        if hasattr(request.user, 'subscription') and request.user.subscription.is_active():
            return Response({"message": "Success! You are subscribed."})
        else:
            return Response({"error": "You are not subscribed."}, status=403)
        
def success(request):
    """
    Renders a simple success page. This is the page the user sees after
    a successful one-time purchase from the /api/buy/ endpoint.
    """
    # Note: In a real app, you might want to query the Order status
    # using an ID from the URL to show more details, but for now,
    # a generic success page is fine.
    return render(request, 'success.html')


def cancel(request):
    """
    Renders a simple cancellation page.
    """
    return render(request, 'cancel.html')