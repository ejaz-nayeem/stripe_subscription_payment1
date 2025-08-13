# myproject/urls.py

from django.contrib import admin
from django.urls import path, include
from payment import views as payment_views  # Import views from your app

urlpatterns = [
    # 1. Admin panel
    path('admin/', admin.site.urls),

    # 2. All API endpoints will be handled by the 'payments' app,
    #    and will be prefixed with /api/
    path('api/', include('payment.urls')),

    # 3. All user-facing pages and webhooks are handled here directly
    path('success/', payment_views.success, name='success'),
    path('cancel/', payment_views.cancel, name='cancel'),
    path('stripe-webhook/', payment_views.stripe_webhook, name='stripe-webhook'),
]