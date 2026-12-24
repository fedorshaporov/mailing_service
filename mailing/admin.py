from django.contrib import admin

from mailing.models import Mailing, MailingAttempt, Message, Recipient


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    """Админка получателей: поиск и фильтр по email."""

    list_display = ("email", "full_name", "owner")
    search_fields = ("email", "full_name")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """Админка сообщений."""

    list_display = ("subject", "owner")


@admin.register(Mailing)
class MailingAdmin(admin.ModelAdmin):
    """Админка рассылок: статус, время, фильтрация."""

    list_display = ("message", "status", "start_time", "end_time", "owner")
    list_filter = ("status",)


@admin.register(MailingAttempt)
class MailingAttemptAdmin(admin.ModelAdmin):
    """Админка попыток отправки."""

    list_display = ("mailing", "status", "attempt_time")
    list_filter = ("status",)
