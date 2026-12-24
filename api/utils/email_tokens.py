
from django.contrib.auth.tokens import PasswordResetTokenGenerator


class EmailVerificationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "nadjigajbu.email_verification"

    def _make_hash_value(self, user, timestamp):
        return (
            str(user.pk)
            + str(timestamp)
            + str(user.email)
            + str(user.email_verified)
        )


class PasswordResetTokenGeneratorCustom(PasswordResetTokenGenerator):
    key_salt = "nadjigajbu.password_reset"


email_verification_token = EmailVerificationTokenGenerator()
password_reset_token = PasswordResetTokenGeneratorCustom()



from django.conf import settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from urllib.parse import urlencode


def build_verification_url(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = email_verification_token.make_token(user)

    query = urlencode({
        "uid": uid,
        "token": token,
    })

    return (
        f"{settings.AUTH_PUBLIC_BASE_URL}"
        f"/api/auth/verify-email/?{query}"
    )


def build_password_reset_url(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = password_reset_token.make_token(user)

    query = urlencode({
        "uid": uid,
        "token": token,
    })

    return (
        f"{settings.AUTH_PUBLIC_BASE_URL}"
        f"/api/auth/reset-password/?{query}"
    )
