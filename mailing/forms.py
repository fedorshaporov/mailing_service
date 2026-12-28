from django import forms
from django.utils import timezone

from mailing.models import Mailing, Message, Recipient


class RecipientForm(forms.ModelForm):
    """Форма получателя рассылки."""

    class Meta:
        model = Recipient
        fields = ("email", "full_name", "comment")


class MessageForm(forms.ModelForm):
    """Форма сообщения."""

    class Meta:
        model = Message
        fields = ("subject", "body")


class MailingForm(forms.ModelForm):
    """Форма рассылки с валидацией времени по заданию."""

    class Meta:
        model = Mailing
        fields = ("start_time", "end_time", "message", "recipients")
        widgets = {
            "start_time": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "end_time": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "recipients": forms.CheckboxSelectMultiple,
        }

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")

        # при редактировании разрешаем, если время не изменилось
        if not (self.instance.pk and self.instance.start_time == start):
            if start and start < timezone.now():
                self.add_error(
                    "start_time", "Дата и время начала не могут быть в прошлом."
                )

        if start and end and start >= end:
            self.add_error("end_time", "Дата окончания должна быть позже даты начала.")

        return cleaned_data
