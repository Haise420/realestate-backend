import hmac
import re

from django.contrib.auth import authenticate, get_user_model
from django.db import transaction
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode

from rest_framework.decorators import (
    api_view,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.throttling import AnonRateThrottle
from rest_framework.exceptions import AuthenticationFailed

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.exceptions import TokenError, InvalidToken

from drf_spectacular.utils import extend_schema

from api.models import EmailVerificationCode
from api.utils.email_verification import (
    create_verification_code,
    hash_verification_code,
)

from ..serializers import *

from ..services.email_service import (
    send_verification_email,
    send_password_reset_email,
)

from ..utils.email_tokens import (
    email_verification_token,
    password_reset_token,
    build_verification_url,
    build_password_reset_url,
)

from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from google.auth.exceptions import GoogleAuthError

User = get_user_model()


# ==========================================
# EMAIL THROTTLE
# ==========================================

class AuthEmailThrottle(AnonRateThrottle):
    scope = "auth_email"


# ==========================================
# REGISTER
# ==========================================

@extend_schema(
    request=RegisterSerializer,
    responses={201: dict},
)
@api_view(["POST"])
@permission_classes([])
def register(request):
    serializer = RegisterSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    user = serializer.save()

    verification_url = build_verification_url(user)

    verification_code = create_verification_code(user)

    send_verification_email(
        user,
        verification_url,
        verification_code,
    )

    return Response(
        {
            "detail": (
                "Registracija je uspešna. "
                "Proverite email kako biste verifikovali nalog."
            ),
            "email": user.email,
        },
        status=status.HTTP_201_CREATED
    )


# ==========================================
# LOGIN
# ==========================================

@api_view(["POST"])
@permission_classes([])
def login(request):
    email = request.data.get("email", "").strip().lower()
    password = request.data.get("password")

    if not email or not password:
        return Response(
            {"detail": "Email i lozinka su obavezni."},
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        request,
        username=email,
        password=password
    )

    if user is None:
        return Response(
            {
                "detail": (
                    "Neispravni kredencijali "
                    "ili deaktiviran nalog."
                )
            },
            status=status.HTTP_401_UNAUTHORIZED
        )

    if not user.email_verified:
        return Response(
            {
                "detail": "Morate verifikovati email adresu pre prijave.",
                "code": "email_not_verified",
            },
            status=status.HTTP_403_FORBIDDEN
        )

    refresh = RefreshToken.for_user(user)

    return Response({
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "user": {
            "id": user.id,
            "email": user.email,
        }
    })


# ==========================================
# CURRENT USER
# ==========================================

@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def me(request):
    user = request.user

    if request.method == "GET":
        serializer = MeSerializer(user)
        return Response(serializer.data)

    serializer = MeSerializer(
        user,
        data=request.data,
        partial=True
    )

    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )


# ==========================================
# VERIFY EMAIL
# ==========================================

@api_view(["GET", "POST"])
@permission_classes([])
def verify_email(request):

    # ==========================================
    # POST: OTP VERIFICATION
    # ==========================================

    if request.method == "POST":

        email = str(request.data.get("email") or "").strip().lower()
        code = str(request.data.get("code") or "").strip()

        if not email or not re.fullmatch(r"\d{6}", code):
            return Response(
                {"detail": "Unesite ispravnu email adresu i šestocifreni kod."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():

            user = User.objects.select_for_update().filter(
                email=email
            ).first()

            if not user:
                return Response(
                    {"detail": "Neispravan email ili verifikacioni kod."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if user.email_verified:
                return Response(
                    {"detail": "Email adresa je već verifikovana."},
                    status=status.HTTP_200_OK
                )

            if not user.is_active:
                return Response(
                    {"detail": "Nalog je deaktiviran."},
                    status=status.HTTP_403_FORBIDDEN
                )

            verification = EmailVerificationCode.objects.select_for_update().filter(
                user=user
            ).first()

            if not verification:
                return Response(
                    {"detail": "Verifikacioni kod ne postoji. Zatražite novi kod."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Maximum 5 attempts
            if verification.attempts >= 5:
                return Response(
                    {"detail": "Previše neuspešnih pokušaja. Zatražite novi kod."},
                    status=status.HTTP_429_TOO_MANY_REQUESTS
                )

            # Expiration check
            if timezone.now() >= verification.expires_at:
                verification.delete()

                return Response(
                    {"detail": "Verifikacioni kod je istekao. Zatražite novi kod."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Compare hashed codes
            submitted_hash = hash_verification_code(code)

            if not hmac.compare_digest(
                verification.code_hash,
                submitted_hash
            ):
                verification.attempts += 1
                verification.save(update_fields=["attempts"])

                remaining = 5 - verification.attempts

                return Response(
                    {
                        "detail": (
                            "Neispravan verifikacioni kod. "
                            f"Preostalo pokušaja: {remaining}."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Successful verification
            user.email_verified = True
            user.save(update_fields=["email_verified"])

            verification.delete()

            return Response(
                {"detail": "Email adresa je uspešno verifikovana."},
                status=status.HTTP_200_OK
            )

    # ==========================================
    # GET: EXISTING VERIFICATION LINK
    # ==========================================

    uid = request.query_params.get("uid")
    token = request.query_params.get("token")

    if not uid or not token:
        return Response(
            {"detail": "Neispravan verifikacioni link."},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        user_id = urlsafe_base64_decode(uid).decode()
        user = User.objects.get(pk=user_id)

    except (
        ValueError,
        TypeError,
        OverflowError,
        UnicodeDecodeError,
        User.DoesNotExist,
    ):
        return Response(
            {"detail": "Neispravan verifikacioni link."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if user.email_verified:
        return Response(
            {"detail": "Email adresa je već verifikovana."},
            status=status.HTTP_200_OK
        )

    if not user.is_active:
        return Response(
            {"detail": "Nalog je deaktiviran."},
            status=status.HTTP_403_FORBIDDEN
        )

    if not email_verification_token.check_token(user, token):
        return Response(
            {
                "detail": (
                    "Verifikacioni link je istekao "
                    "ili nije validan."
                )
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    user.email_verified = True
    user.save(update_fields=["email_verified"])

    EmailVerificationCode.objects.filter(user=user).delete()

    return Response(
        {"detail": "Email adresa je uspešno verifikovana."},
        status=status.HTTP_200_OK
    )


# ==========================================
# RESEND VERIFICATION EMAIL
# ==========================================

@api_view(["POST"])
@permission_classes([])
@throttle_classes([AuthEmailThrottle])
def resend_verification(request):
    email = request.data.get("email", "").strip().lower()

    if email:
        user = User.objects.filter(email=email).first()

        if user and user.is_active and not user.email_verified:

            verification_code = create_verification_code(user)
            verification_url = build_verification_url(user)

            send_verification_email(
                user,
                verification_url,
                verification_code,
            )

    return Response(
        {
            "detail": (
                "Ako nalog postoji i nije verifikovan, "
                "poslali smo novi verifikacioni email."
            )
        },
        status=status.HTTP_200_OK
    )

# ==========================================
# VERIFIED JWT REFRESH
# ==========================================

class VerifiedTokenRefreshSerializer(TokenRefreshSerializer):

    def validate(self, attrs):
        try:
            refresh = self.token_class(attrs["refresh"])

        except TokenError as exc:
            raise InvalidToken(exc.args[0])

        user_id = refresh.payload.get(
            api_settings.USER_ID_CLAIM
        )

        user = User.objects.filter(pk=user_id).first()

        if not user or not user.is_active or not user.email_verified:
            raise AuthenticationFailed(
                "Nalog nije aktivan ili email nije verifikovan."
            )

        return super().validate(attrs)


class VerifiedTokenRefreshView(TokenRefreshView):
    serializer_class = VerifiedTokenRefreshSerializer



# ==========================================
# FORGOT PASSWORD
# ==========================================

@api_view(["POST"])
@permission_classes([])
@throttle_classes([AuthEmailThrottle])
def forgot_password(request):
    email = (request.data.get("email") or "").strip().lower()

    if email:
        user = User.objects.filter(
            email=email,
            is_active=True,
        ).first()

        if user:
            reset_url = build_password_reset_url(user)

            send_password_reset_email(
                user,
                reset_url,
            )

    return Response(
        {
            "detail": (
                "Ako nalog sa ovom email adresom postoji, "
                "poslali smo instrukcije za resetovanje lozinke."
            )
        },
        status=status.HTTP_200_OK,
    )


# ==========================================
# RESET PASSWORD
# ==========================================

@api_view(["POST"])
@permission_classes([])
@throttle_classes([AuthEmailThrottle])
def reset_password(request):
    serializer = ResetPasswordSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    uid = serializer.validated_data["uid"]
    token = serializer.validated_data["token"]
    new_password = serializer.validated_data["new_password"]

    try:
        user_id = urlsafe_base64_decode(uid).decode()

        user = User.objects.get(pk=user_id)

    except (ValueError, TypeError, OverflowError, User.DoesNotExist):
        return Response(
            {
                "detail": "Neispravan ili istekao link za resetovanje lozinke."
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not user.is_active:
        return Response(
            {"detail": "Nalog nije aktivan."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not password_reset_token.check_token(user, token):
        return Response(
            {
                "detail": "Neispravan ili istekao link za resetovanje lozinke."
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    user.set_password(new_password)
    user.save(update_fields=["password"])

    return Response(
        {"detail": "Lozinka je uspešno promenjena."},
        status=status.HTTP_200_OK,
    )


# ==========================================
# CHANGE PASSWORD
# ==========================================

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    serializer = ChangePasswordSerializer(
        data=request.data,
        context={"request": request},
    )

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    user = request.user
    new_password = serializer.validated_data["new_password"]

    user.set_password(new_password)
    user.save(update_fields=["password"])

    return Response(
        {"detail": "Lozinka je uspešno promenjena."},
        status=status.HTTP_200_OK,
    )
    


# ==========================================
# GOOGLE LOGIN / REGISTER
# ==========================================

@extend_schema(
    request=GoogleAuthSerializer,
    responses={
        200: dict,
        400: dict,
        401: dict,
        403: dict,
        409: dict,
    },
)
@api_view(["POST"])
@permission_classes([])
@throttle_classes([AuthEmailThrottle])
def google_auth(request):
    serializer = GoogleAuthSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    token = serializer.validated_data["id_token"]

    try:
        google_user = id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            settings.GOOGLE_OAUTH_CLIENT_ID,
        )

    except (ValueError, GoogleAuthError):
        return Response(
            {"detail": "Google token nije validan."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if google_user.get("iss") not in [
        "accounts.google.com",
        "https://accounts.google.com",
    ]:
        return Response(
            {"detail": "Neispravan Google issuer."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not google_user.get("email_verified"):
        return Response(
            {"detail": "Google email adresa nije verifikovana."},
            status=status.HTTP_403_FORBIDDEN,
        )

    google_sub = google_user.get("sub")
    email = google_user.get("email", "").strip().lower()

    if not google_sub or not email:
        return Response(
            {"detail": "Google nije dostavio potrebne podatke."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        with transaction.atomic():

            google_account = (
                GoogleAccount.objects
                .select_related("user")
                .filter(google_sub=google_sub)
                .first()
            )

            # Postojeći Google korisnik
            if google_account:
                user = google_account.user

                if not user.is_active:
                    return Response(
                        {"detail": "Nalog nije aktivan."},
                        status=status.HTTP_403_FORBIDDEN,
                    )

                created = False

            else:
                # Provera da li email već postoji
                existing_user = User.objects.filter(
                    email=email
                ).first()

                if existing_user:
                    return Response(
                        {
                            "detail": (
                                "Nalog sa ovom email adresom već postoji. "
                                "Prijavite se postojećim načinom prijave "
                                "i kasnije povežite Google nalog."
                            ),
                            "code": "account_exists",
                        },
                        status=status.HTTP_409_CONFLICT,
                    )

                first_name = (
                    google_user.get("given_name")
                    or "Google"
                )

                last_name = (
                    google_user.get("family_name")
                    or "User"
                )

                user = User.objects.create_user(
                    email=email,
                    password=None,
                    email_verified=True,
                )

                Client.objects.create(
                    user=user,
                    first_name=first_name[:50],
                    last_name=last_name[:50],
                )

                GoogleAccount.objects.create(
                    user=user,
                    google_sub=google_sub,
                )

                created = True

        # JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "created": created,
                "user": {
                    "id": user.id,
                    "email": user.email,
                },
            },
            status=status.HTTP_200_OK,
        )

    except Exception:
        return Response(
            {"detail": "Došlo je do greške prilikom Google prijave."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )