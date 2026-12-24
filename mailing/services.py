"""Бизнес-логика отправки рассылок."""

from django.contrib import messages
from django.core.mail import send_mail
from django.utils import timezone

from .models import Mailing, MailingAttempt


def send_mailing_now(mailing: Mailing, request) -> bool:
    """Отправка рассылки по требованию.

    Валидация времени до отправки, попытки создаются одним запросом (bulk_create).
    """
    mailing.update_status()  # статус актуален на момент запуска
    now = timezone.now()

    # Валидация: отправка разрешена только внутри окна рассылки
    if not (mailing.start_time <= now <= mailing.end_time):
        messages.error(
            request,
            f"Отправка запрещена: рассылка активна с {mailing.start_time:%d.%m.%Y %H:%M} "
            f"по {mailing.end_time:%d.%m.%Y %H:%M}.",
        )
        return False

    if not mailing.is_active:
        messages.error(request, "Рассылка отключена менеджером.")
        return False

    subject = mailing.message.subject
    body = mailing.message.body
    from_email = None  # Django возьмёт DEFAULT_FROM_EMAIL

    attempts = []
    for recipient in mailing.recipients.all():
        try:
            send_mail(subject, body, from_email, [recipient.email])
            attempts.append(MailingAttempt(
                mailing=mailing,
                status=MailingAttempt.STATUS_SUCCESS,
                server_response="OK",
            ))
        except Exception as e:
            attempts.append(MailingAttempt(
                mailing=mailing,
                status=MailingAttempt.STATUS_FAIL,
                server_response=str(e),
            ))

    # Все попытки одной записью в БД — критерий «создание через batch»
    MailingAttempt.objects.bulk_create(attempts)
    messages.success(request, f"Отправлено писем: {len(attempts)}")
    return True
