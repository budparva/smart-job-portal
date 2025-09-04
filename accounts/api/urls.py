from django.urls import path
from .views import SimpleTokenObtainView

app_name = 'accounts_api'

urlpatterns = [
    path('auth/token/', SimpleTokenObtainView.as_view(), name='simple_token_obtain'),
]
