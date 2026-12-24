
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string


def send_email(
    *,
    subject: str,
    recipient: str,
    template: str,
    context: dict,
):
    html_content = render_to_string(template, context)

    message = EmailMultiAlternatives(
        subject=subject,
        body="Molimo koristite email klijent koji podržava HTML.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient],
    )

    message.attach_alternative(html_content, "text/html")

    return message.send(fail_silently=False)


def send_verification_email(user, verification_url, verification_code):
    return send_email(
        subject="Potvrdite svoju email adresu | NadjiGajbu",
        recipient=user.email,
        template="emails/verify_email.html",
        context={
            "user": user,
            "verification_url": verification_url,
            "verification_code": verification_code,
        },
    )


def send_password_reset_email(user, reset_url):
    return send_email(
        subject="Resetovanje lozinke | NadjiGajbu",
        recipient=user.email,
        template="emails/password_reset.html",
        context={
            "user": user,
            "reset_url": reset_url,
        },
    )
