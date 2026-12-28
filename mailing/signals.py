"""Сбрасывает кеш списков и деталей при изменении данных."""

from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Mailing, Message, Recipient


def _clear_all_caches() -> None:
    for pattern in ("*mailing*", "*recipient*", "*message*"):
        cache.delete_pattern(pattern)


@receiver(post_save, sender=Mailing)
@receiver(post_delete, sender=Mailing)
@receiver(post_save, sender=Recipient)
@receiver(post_delete, sender=Recipient)
@receiver(post_save, sender=Message)
@receiver(post_delete, sender=Message)
def clear_cache_on_change(sender, instance, **kwargs):
    _clear_all_caches()
