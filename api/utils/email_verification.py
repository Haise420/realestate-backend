import secrets
import hashlib
from datetime import timedelta

from django.utils import timezone
from django.conf import settings

from api.models import EmailVerificationCode


def generate_verification_code():
    return f"{secrets.randbelow(1000000):06d}"


def hash_verification_code(code):
    return hashlib.sha256(
        f"{settings.SECRET_KEY}:{code}".encode()
    ).hexdigest()


def create_verification_code(user):
    code = generate_verification_code()

    EmailVerificationCode.objects.update_or_create(
        user=user,
        defaults={
            "code_hash": hash_verification_code(code),
            "expires_at": timezone.now() + timedelta(minutes=10),
            "attempts": 0,
        }
    )

    return code