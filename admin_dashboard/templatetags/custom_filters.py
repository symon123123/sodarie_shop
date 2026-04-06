from django import template

register = template.Library()

@register.filter
def get_attribute(obj, attr):
    """Dynamically gets an attribute from an object."""
    return getattr(obj, attr, "")

@register.filter
def replace_underscore(value):
    """Replaces underscores with spaces for table headers."""
    if isinstance(value, str):
        return value.replace('_', ' ')
    return value