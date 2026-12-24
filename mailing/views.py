from django.contrib.auth.models import User
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)
from django.shortcuts import redirect

from mailing.models import Mailing, MailingAttempt, Message, Recipient
from mailing.services import send_mailing

from mailing.forms import MailingForm, MessageForm, RecipientForm


class OwnerFormMixin:
    """Проставляет владельца записи. Пока нет логина — берём суперпользователя."""

    def form_valid(self, form):
        user = self.request.user
        if not user.is_authenticated:
            user = User.objects.filter(is_superuser=True).first()
        form.instance.owner = user
        return super().form_valid(form)


class HomeView(TemplateView):
    """Главная страница с показателями по заданию (пункт 6)."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        mailings = Mailing.objects.all()
        context["total_mailings"] = mailings.count()
        context["active_mailings"] = mailings.filter(
            start_time__lte=now,
            end_time__gte=now,
            status=Mailing.STATUS_STARTED,
        ).count()
        context["total_recipients"] = Recipient.objects.count()
        return context


class RecipientListView(ListView):
    model = Recipient
    template_name = "shared_list.html"
    title = "Клиенты"
    list_url_name = "mailing:recipient_list"
    detail_url_name = "mailing:recipient_detail"
    create_url_name = "mailing:recipient_create"


class RecipientDetailView(DetailView):
    model = Recipient
    template_name = "recipient_detail.html"


class RecipientCreateView(OwnerFormMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "shared_form.html"
    title = "Новый клиент"
    success_url = reverse_lazy("mailing:recipient_list")


class RecipientUpdateView(OwnerFormMixin, UpdateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "shared_form.html"
    title = "Редактирование клиента"
    success_url = reverse_lazy("mailing:recipient_list")


class RecipientDeleteView(DeleteView):
    model = Recipient
    template_name = "shared_delete.html"
    success_url = reverse_lazy("mailing:recipient_list")
    success_url_name = "mailing:recipient_list"


class MessageListView(ListView):
    model = Message
    template_name = "shared_list.html"
    title = "Сообщения"
    list_url_name = "mailing:message_list"
    detail_url_name = "mailing:message_detail"
    create_url_name = "mailing:message_create"


class MessageDetailView(DetailView):
    model = Message
    template_name = "message_detail.html"


class MessageCreateView(OwnerFormMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "shared_form.html"
    title = "Новое сообщение"
    success_url = reverse_lazy("mailing:message_list")


class MessageUpdateView(OwnerFormMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "shared_form.html"
    title = "Редактирование сообщения"
    success_url = reverse_lazy("mailing:message_list")


class MessageDeleteView(DeleteView):
    model = Message
    template_name = "shared_delete.html"
    success_url = reverse_lazy("mailing:message_list")
    success_url_name = "mailing:message_list"


class MailingListView(ListView):
    model = Mailing
    template_name = "shared_list.html"
    title = "Рассылки"
    list_url_name = "mailing:mailing_list"
    detail_url_name = "mailing:mailing_detail"
    create_url_name = "mailing:mailing_create"


class MailingDetailView(DetailView):
    """При открытии рассылки пересчитываем её статус (пункт 3 задания)."""

    model = Mailing
    template_name = "mailing_detail.html"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(OwnerFormMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "shared_form.html"
    title = "Новая рассылка"
    success_url = reverse_lazy("mailing:mailing_list")


class MailingUpdateView(OwnerFormMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "shared_form.html"
    title = "Редактирование рассылки"
    success_url = reverse_lazy("mailing:mailing_list")


class MailingDeleteView(DeleteView):
    model = Mailing
    template_name = "shared_delete.html"
    success_url = reverse_lazy("mailing:mailing_list")
    success_url_name = "mailing:mailing_list"


class MailingSendView(DetailView):
    """Отправка рассылки вручную (кнопка «Отправить сейчас»)."""

    model = Mailing
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        mailing = self.get_object()
        mailing.update_status()

        if mailing.status not in (Mailing.STATUS_STARTED, Mailing.STATUS_CREATED):
            return redirect("mailing:mailing_detail", pk=mailing.pk)

        mailing.status = Mailing.STATUS_STARTED
        mailing.save(update_fields=["status"])

        send_mailing(mailing)
        return redirect("mailing:mailing_detail", pk=mailing.pk)
