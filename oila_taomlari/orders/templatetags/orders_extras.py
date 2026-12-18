from django import template

from ..services import MIN_ORDER, format_som

register = template.Library()


@register.filter
def som(value):
    """30000 → «30 000 so‘m»"""
    try:
        return format_som(value)
    except (TypeError, ValueError):
        return value


@register.simple_tag
def min_order():
    return format_som(MIN_ORDER)
