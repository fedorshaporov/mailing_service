import smtplib
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail

from mailing.models import Mailing, MailingAttempt


def send_mailing(mailing: Mailing) -> int:
    """Отправляет рассылку всем получателям и пишет попытки в базу.

    Возвращает количество успешных отправок.
    """
    message = mailing.message
    successful = 0

    for recipient in mailing.recipients.all():
        attempt = MailingAttempt(
            mailing=mailing,
            status=MailingAttempt.STATUS_SUCCESS,
        )
        try:
            send_mail(
                subject=message.subject,
                message=message.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=False,
            )
        except SMTPException as error:
            attempt.status = MailingAttempt.STATUS_FAIL
            attempt.server_response = str(error)
        else:
            attempt.server_response = "Письмо отправлено"
            successful += 1
        finally:
            attempt.save()

    return successful
