# payments/urls.py

from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    # Authentication Endpoints
    # Full path will be /api/token/
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    
    # Full path will be /api/token/refresh/
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    
    path('subscribe/', views.SubscriptionStatusView.as_view(), name='subscribe-status'),
    path('buy/', views.ProductPurchaseView.as_view(), name='product-buy'),

    # Example Protected Endpoint
    # Full path will be /api/protected-feature/
    path('protected-feature/', views.ProtectedFeatureView.as_view(), name='protected-feature'),
]