from django.contrib import messages
from django.http import Http404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User
from django.urls import reverse_lazy
from django.utils import timezone
from django.core.cache import cache


from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
    View,
)
from django.shortcuts import redirect, get_object_or_404
from .services import send_mailing_now
from mailing.models import Mailing, MailingAttempt, Message, Recipient
from django.views.decorators.cache import cache_control
from django.utils.decorators import method_decorator
from mailing.forms import MailingForm, MessageForm, RecipientForm


class ManagerCheckMixin(LoginRequiredMixin):
    def is_manager(self):
        user = self.request.user
        return user.is_superuser or user.groups.filter(name="Менеджеры").exists()


class OwnerQuerysetMixin(ManagerCheckMixin):
    def get_queryset(self):
        qs = super().get_queryset()
        if self.is_manager():
            return qs
        return qs.filter(owner=self.request.user)


class OwnerPermissionMixin(ManagerCheckMixin):
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        if not self.is_manager() and obj.owner != self.request.user:
            raise Http404("Запись не найдена")
        return obj

class ManagerNoDeleteMixin(OwnerPermissionMixin):
    """Менеджер не может удалять записи — только просматривать."""

    def post(self, request, *args, **kwargs):
        if self.is_manager():
            obj = self.get_object()
            messages.error(
                request,
                "Менеджер не может удалять записи. "
                "Обратитесь к администратору.",
            )
            return redirect(
                "mailing:" + self.model.__name__.lower() + "_detail",
                pk=obj.pk,
            )
        return super().post(request, *args, **kwargs)


class OwnerFormMixin:
    """Проставляет владельца записи — текущего пользователя."""

    def form_valid(self, form):
        user = self.request.user
        if not user.is_authenticated:
            user = User.objects.filter(is_superuser=True).first()
        form.instance.owner = user
        return super().form_valid(form)


class ClientCacheMixin:
    """Клиентское кеширование: браузер хранит страницу 60 секунд."""

    client_cache_timeout = 60

    @method_decorator(cache_control(max_age=client_cache_timeout, must_revalidate=True))
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)



class HomeView(TemplateView):
    """Главная страница: показатели по заданию и статистика пользователя."""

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

        user = self.request.user
        if user.is_authenticated:
            user_attempts = MailingAttempt.objects.filter(
                mailing__owner=user,
            )
            context["total_attempts"] = user_attempts.count()
            context["success_attempts"] = user_attempts.filter(
                status=MailingAttempt.STATUS_SUCCESS,
            ).count()
            context["fail_attempts"] = user_attempts.filter(
                status=MailingAttempt.STATUS_FAIL,
            ).count()
            context["messages_sent"] = context["success_attempts"]
        else:
            context["total_attempts"] = 0
            context["success_attempts"] = 0
            context["fail_attempts"] = 0
            context["messages_sent"] = 0
        return context




class RecipientListView(OwnerQuerysetMixin, ClientCacheMixin, ListView):
    model = Recipient
    template_name = "shared_list.html"
    title = "Клиенты"
    list_url_name = "mailing:recipient_list"
    detail_url_name = "mailing:recipient_detail"
    create_url_name = "mailing:recipient_create"

    def get_queryset(self):
        key = f"recipients:user:{self.request.user.pk}"
        qs = cache.get(key)
        if qs is None:
            qs = list(super().get_queryset())
            cache.set(key, qs, 60)
        return qs



class RecipientDetailView(OwnerPermissionMixin, ClientCacheMixin, DetailView):
    model = Recipient
    template_name = "recipient_detail.html"


class RecipientCreateView(ManagerCheckMixin, OwnerFormMixin, CreateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "shared_form.html"
    title = "Новый клиент"
    success_url = reverse_lazy("mailing:recipient_list")


class RecipientUpdateView(OwnerPermissionMixin, OwnerFormMixin, UpdateView):
    model = Recipient
    form_class = RecipientForm
    template_name = "shared_form.html"
    title = "Редактирование клиента"
    success_url = reverse_lazy("mailing:recipient_list")


class RecipientDeleteView(ManagerNoDeleteMixin, DeleteView):
    model = Recipient
    template_name = "shared_delete.html"
    success_url = reverse_lazy("mailing:recipient_list")
    success_url_name = "mailing:recipient_list"


class MessageListView(OwnerQuerysetMixin, ClientCacheMixin, ListView):
    model = Message
    template_name = "shared_list.html"
    title = "Сообщения"
    list_url_name = "mailing:message_list"
    detail_url_name = "mailing:message_detail"
    create_url_name = "mailing:message_create"

    def get_queryset(self):
        key = f"messages:user:{self.request.user.pk}"
        qs = cache.get(key)
        if qs is None:
            qs = list(super().get_queryset())
            cache.set(key, qs, 60)
        return qs



class MessageDetailView(OwnerPermissionMixin, ClientCacheMixin, DetailView):
    model = Message
    template_name = "message_detail.html"


class MessageCreateView(ManagerCheckMixin, OwnerFormMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "shared_form.html"
    title = "Новое сообщение"
    success_url = reverse_lazy("mailing:message_list")


class MessageUpdateView(OwnerPermissionMixin, OwnerFormMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "shared_form.html"
    title = "Редактирование сообщения"
    success_url = reverse_lazy("mailing:message_list")


class MessageDeleteView(ManagerNoDeleteMixin, DeleteView):
    model = Message
    template_name = "shared_delete.html"
    success_url = reverse_lazy("mailing:message_list")
    success_url_name = "mailing:message_list"


class MailingListView(OwnerQuerysetMixin, ClientCacheMixin, ListView):

    model = Mailing
    template_name = "shared_list.html"
    title = "Рассылки"
    list_url_name = "mailing:mailing_list"
    detail_url_name = "mailing:mailing_detail"
    create_url_name = "mailing:mailing_create"

    def get_queryset(self):
        key = f"mailings:user:{self.request.user.pk}"
        qs = cache.get(key)
        if qs is None:
            qs = list(super().get_queryset())
            cache.set(key, qs, 300)
        return qs


class MailingDetailView(OwnerPermissionMixin, ClientCacheMixin, DetailView):
    """При открытии рассылки пересчитываем её статус (пункт 3 задания)."""

    model = Mailing
    template_name = "mailing_detail.html"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.update_status()
        return obj


class MailingCreateView(ManagerCheckMixin, OwnerFormMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "shared_form.html"
    title = "Новая рассылка"
    success_url = reverse_lazy("mailing:mailing_list")


class MailingUpdateView(OwnerPermissionMixin, OwnerFormMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "shared_form.html"
    title = "Редактирование рассылки"
    success_url = reverse_lazy("mailing:mailing_list")


class MailingDeleteView(ManagerNoDeleteMixin, DeleteView):
    model = Mailing
    template_name = "shared_delete.html"
    success_url = reverse_lazy("mailing:mailing_list")
    success_url_name = "mailing:mailing_list"


class MailingSendView(OwnerPermissionMixin, DetailView):
    """Отправка рассылки вручную (кнопка «Отправить сейчас»)."""

    model = Mailing
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        mailing = self.get_object()

        if send_mailing_now(mailing):
            messages.success(request, f"Отправлено писем: {mailing.recipients.count()}")
        elif not (mailing.start_time <= timezone.now() <= mailing.end_time):
            messages.error(
                request,
                f"Отправка запрещена: рассылка активна с {mailing.start_time:%d.%m.%Y %H:%M} "
                f"по {mailing.end_time:%d.%m.%Y %H:%M}.",
            )
        else:
            messages.error(request, "Рассылка отключена менеджером. Запуск невозможен.")

        return redirect("mailing:mailing_detail", pk=mailing.pk)



class UserListView(ManagerCheckMixin, ListView):
    """Список пользователей сервиса — только для менеджеров и админа."""

    model = User
    template_name = "user_list.html"
    context_object_name = "users"

    def get_queryset(self):
        return User.objects.exclude(pk=self.request.user.pk)


class UserBlockView(ManagerCheckMixin, View):
    """Блокировка/разблокировка пользователя (флаг is_active)."""

    def post(self, request, *args, **kwargs):
        user = get_object_or_404(User, pk=kwargs["pk"])
        if user.is_superuser:
            messages.error(request, "Администратора заблокировать нельзя.")
        elif user == request.user:
            messages.error(request, "Нельзя заблокировать самого себя.")
        else:
            user.is_active = not user.is_active
            user.save(update_fields=["is_active"])
            if user.is_active:
                messages.success(request, f"Пользователь {user.username} разблокирован.")
            else:
                messages.error(request, f"Пользователь {user.username} заблокирован.")
        return redirect("mailing:user_list")


class ManagerDisableMixin(ManagerCheckMixin):
    """Менеджер может включать/отключать рассылку."""

    def get_object(self):
        return get_object_or_404(Mailing, pk=self.kwargs["pk"])

    def post(self, request, *args, **kwargs):
        mailing = self.get_object()
        mailing.is_active = not mailing.is_active
        mailing.save(update_fields=["is_active"])
        if mailing.is_active:
            messages.success(request, "Рассылка включена.")
        else:
            messages.error(request, "Рассылка отключена. Пользователь не сможет её запустить.")
        return redirect("mailing:mailing_detail", pk=mailing.pk)


class MailingToggleActiveView(ManagerDisableMixin, View):
    pass

