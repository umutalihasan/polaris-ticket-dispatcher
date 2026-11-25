"""Учебные упражнения практикума №1, не часть будущего API."""

import re
from decimal import Decimal


def is_valid_email(email: str) -> bool:
    """Упрощённая проверка ASCII-адреса для учебного приложения.

    Не проверяет существование ящика и не реализует RFC полностью.
    """
    if not isinstance(email, str) or len(email) > 254 or not email.isascii():
        return False
    if email.count('@') != 1:
        return False
    local, domain = email.split('@')
    if not 1 <= len(local) <= 64 or local.startswith('.') or local.endswith('.') or '..' in local:
        return False
    if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+", local):
        return False
    labels = domain.split('.')
    return (
        len(labels) >= 2
        and all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?', label) for label in labels)
        and bool(re.fullmatch(r'[A-Za-z]{2,63}', labels[-1]))
    )


def discount_rate(amount: Decimal, promo: str | None = None) -> Decimal:
    """Вернуть долю скидки, например Decimal('0.05') для 5%."""
    if not isinstance(amount, Decimal) or not amount.is_finite() or amount < 0:
        raise ValueError('Сумма должна быть конечным неотрицательным Decimal')
    if promo not in (None, 'VIP'):
        raise ValueError('Неизвестный промокод')
    if amount >= 20000:
        rate = Decimal('0.15')
    elif amount >= 5000:
        rate = Decimal('0.10')
    elif amount >= 1000:
        rate = Decimal('0.05')
    else:
        rate = Decimal('0')
    return min(rate + (Decimal('0.05') if promo == 'VIP' else Decimal('0')), Decimal('0.20'))


def order_total(amount: Decimal, promo: str | None = None) -> Decimal:
    """Вернуть сумму к оплате в рублях, округлённую до копеек."""
    from decimal import ROUND_HALF_UP
    return (amount * (1 - discount_rate(amount, promo))).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
