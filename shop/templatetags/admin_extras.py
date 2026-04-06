from django import template

register = template.Library()

@register.filter
def get_attribute(obj, attr):
    """Allows template to access attribute dynamically: obj.field_name"""
    return getattr(obj, attr, "")

@register.filter
def replace_underscore(value):
    """Changes 'total_price' to 'total price' for table headers"""
    if isinstance(value, str):
        return value.replace('_', ' ')
    return value