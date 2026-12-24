from django.db import models


class Recipient(models.Model):
    """Получатель рассылки: email, Ф. И. О. и произвольный комментарий."""

    email = models.EmailField(unique=True, verbose_name="Email")
    full_name = models.CharField(max_length=200, verbose_name="Ф. И. О.")
    comment = models.TextField(blank=True, null=True, verbose_name="Комментарий")
    owner = models.ForeignKey(
        "auth.User", on_delete=models.CASCADE,
        related_name="recipients", verbose_name="Владелец",
    )

    class Meta:
        verbose_name = "Получатель рассылки"
        verbose_name_plural = "Получатели рассылок"

    def __str__(self) -> str:
        return self.full_name


class Message(models.Model):
    """Письмо рассылки: тема и тело."""

    subject = models.CharField(max_length=300, verbose_name="Тема письма")
    body = models.TextField(verbose_name="Тело письма")
    owner = models.ForeignKey(
        "auth.User", on_delete=models.CASCADE,
        related_name="messages", verbose_name="Владелец",
    )

    class Meta:
        verbose_name = "Сообщение"
        verbose_name_plural = "Сообщения"

    def __str__(self) -> str:
        return self.subject


class Mailing(models.Model):
    """Рассылка: окно отправки, письмо и список получателей."""

    STATUS_CREATED = "Создана"
    STATUS_STARTED = "Запущена"
    STATUS_FINISHED = "Завершена"

    start_time = models.DateTimeField(verbose_name="Начало отправки")
    end_time = models.DateTimeField(verbose_name="Конец отправки")
    status = models.CharField(
        max_length=20, default=STATUS_CREATED, editable=False,
        verbose_name="Статус",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Активна (не отключена менеджером)",
    )
    message = models.ForeignKey(
        Message, on_delete=models.CASCADE,
        related_name="mailings", verbose_name="Сообщение",
    )
    recipients = models.ManyToManyField(
        Recipient, related_name="mailings", verbose_name="Получатели",
    )
    owner = models.ForeignKey(
        "auth.User", on_delete=models.CASCADE,
        related_name="mailings", verbose_name="Владелец",
    )

    class Meta:
        verbose_name = "Рассылка"
        verbose_name_plural = "Рассылки"

    def __str__(self) -> str:
        return f"{self.message.subject} ({self.start_time:%d.%m.%Y %H:%M})"

    def update_status(self) -> None:
        """Пересчитывает статус по текущему времени и сохраняет, если он изменился."""
        from django.utils import timezone

        now = timezone.now()
        if now < self.start_time:
            new_status = self.STATUS_CREATED
        elif now <= self.end_time:
            new_status = self.STATUS_STARTED
        else:
            new_status = self.STATUS_FINISHED
        if self.status != new_status:
            self.status = new_status
            self.save(update_fields=["status"])

class MailingAttempt(models.Model):
    """Попытка отправки рассылки одному циклу получателей."""

    STATUS_SUCCESS = "Успешно"
    STATUS_FAIL = "Не успешно"

    attempt_time = models.DateTimeField(auto_now_add=True, verbose_name="Дата и время попытки")
    status = models.CharField(
        max_length=20,
        choices=[(STATUS_SUCCESS, "Успешно"), (STATUS_FAIL, "Не успешно")],
        verbose_name="Статус",
    )
    server_response = models.TextField(blank=True, null=True, verbose_name="Ответ почтового сервера")
    mailing = models.ForeignKey(
        Mailing, on_delete=models.CASCADE,
        related_name="attempts", verbose_name="Рассылка",
    )

    class Meta:
        verbose_name = "Попытка рассылки"
        verbose_name_plural = "Попытки рассылок"

    def __str__(self) -> str:
        return f"{self.mailing} — {self.status} ({self.attempt_time:%d.%m.%Y %H:%M})"