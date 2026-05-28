import json
import random
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from datetime import timedelta
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User


def send_otp_email(email, full_name, otp):

    subject = "OTP Verification"

    plain_message = f"Your OTP is {otp}"

    html_message = f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">

        <div style="
            max-width: 500px;
            margin: auto;
            background: #ffffff;
            padding: 30px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0px 2px 10px rgba(0,0,0,0.1);
        ">

            <h2 style="color: #333;">
                OTP Verification
            </h2>

            <p>Hello <b>{full_name}</b>,</p>

            <p>Your OTP verification code is:</p>

            <h1 style="
                color: #ffffff;
                background: #007bff;
                display: inline-block;
                padding: 15px 30px;
                border-radius: 8px;
                letter-spacing: 5px;
            ">
                {otp}
            </h1>

            <p style="margin-top: 20px;">
                Please do not share this OTP with anyone.
            </p>

            <p style="color: gray;">
                Thank You
            </p>

        </div>

    </body>
    </html>
    """

    send_mail(
        subject,
        plain_message,
        settings.EMAIL_HOST_USER,
        [email],
        fail_silently=False,
        html_message=html_message
    )

# Registration API
@csrf_exempt
def register(request):

    if request.method == 'POST':

        data = json.loads(request.body)

        full_name = data.get('full_name')
        mobile_number = data.get('mobile_number')
        email = data.get('email')
        user_type = data.get('user_type')

        # Check mobile exists
        if User.objects.filter(mobile_number=mobile_number).exists():
            return JsonResponse({
                'status': False,
                'message': 'Mobile number already exists'
            })

        # Check email exists
        if User.objects.filter(email=email).exists():
            return JsonResponse({
                'status': False,
                'message': 'Email already exists'
            })

        otp = random.randint(1000, 9999)

        user = User.objects.create(
            full_name=full_name,
            mobile_number=mobile_number,
            email=email,
            user_type=user_type,
            otp=str(otp),
            otp_created_at=timezone.now()
        )

         # Call OTP mail function
        send_otp_email(email, full_name, otp)

        return JsonResponse({
            'status': True,
            'message': 'Registration successful',
            'otp': otp,
            'data': {
                'id': user.id,
                'full_name': user.full_name,
                'mobile_number': user.mobile_number,
                'email': user.email,
                'user_type': user.user_type
            }
        })

    return JsonResponse({
        'status': False,
        'message': 'Invalid request method'
    })


@csrf_exempt
def send_otp(request):

    if request.method == 'POST':

        data = json.loads(request.body)

        email = data.get('email')
        mobile_number = data.get('mobile_number')

        if not email and not mobile_number:
            return JsonResponse({
                'status': False,
                'message': 'Email or Mobile Number is required'
            })

        try:
            # Check user exists
            if email:
                user = User.objects.get(email=email)

            else:
                user = User.objects.get(
                    mobile_number=mobile_number
                )

            # Generate OTP
            otp = random.randint(1000, 9999)

             # Update OTP if user already registered
            user.otp = str(otp)
            user.otp_created_at = timezone.now()
            user.save()

            send_otp_email(
                user.email,
                user.full_name,
                otp
            )


            return JsonResponse({
                'status': True,
                'message': 'OTP sent successfully',
                'otp': otp  # remove in production
            })

        except User.DoesNotExist:

            return JsonResponse({
                'status': False,
                'message': 'User not found'
            })

    return JsonResponse({
        'status': False,
        'message': 'Invalid request method'
    })



@csrf_exempt
def verify_otp(request):

    if request.method == 'POST':

        data = json.loads(request.body)

        email = data.get('email')
        mobile_number = data.get('mobile_number')
        otp = data.get('otp')

        # Validate input
        if not otp:
            return JsonResponse({
                'status': False,
                'message': 'OTP is required'
            })

        # Email or mobile required
        if not email and not mobile_number:
            return JsonResponse({
                'status': False,
                'message': 'Email or Mobile Number is required'
            })

        try:

            # Find user by email OR mobile
            user = User.objects.filter(
                email=email
            ).first() or User.objects.filter(
                mobile_number=mobile_number
            ).first()

            if not user:
                return JsonResponse({
                    'status': False,
                    'message': 'User not found'
                })

            # Check OTP
            if user.otp != str(otp):
                return JsonResponse({
                    'status': False,
                    'message': 'Invalid OTP'
                })

            # Check OTP expiry (5 min)
            if timezone.now() > (
                user.otp_created_at +
                timedelta(minutes=5)
            ):
                return JsonResponse({
                    'status': False,
                    'message': 'OTP expired'
                })

            # Generate JWT Token
            refresh = RefreshToken.for_user(user)

            return JsonResponse({
                'status': True,
                'message': 'Login successful',
                'token': {
                    'access_token': str(
                        refresh.access_token
                    ),
                    'refresh_token': str(
                        refresh
                    )
                },
                'data': {
                    'id': user.id,
                    'full_name': user.full_name,
                    'mobile_number': user.mobile_number,
                    'email': user.email,
                    'user_type': user.user_type
                }
            })

        except Exception as e:

            return JsonResponse({
                'status': False,
                'message': str(e)
            })

    return JsonResponse({
        'status': False,
        'message': 'Invalid request method'
    })