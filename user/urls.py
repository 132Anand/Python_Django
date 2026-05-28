from django.urls import path
from .views import (
    register, 
    send_otp,
    send_otp_email,
    verify_otp,
)
urlpatterns = [
    path('register/', register),
    path('send_otp/', send_otp),
    path('send_otp_email/', send_otp_email),
    path('verify_otp/', verify_otp),
]