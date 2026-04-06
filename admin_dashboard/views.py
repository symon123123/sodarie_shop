from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Count, Sum, Q
from django.apps import apps
from django.http import HttpResponseForbidden
from django.conf import settings
from django.contrib.auth.models import User
from datetime import datetime, timedelta

# Check if user is admin (staff or superuser)
def is_admin(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@login_required
@user_passes_test(is_admin)
def dashboard(request):
    """Main admin dashboard with statistics"""
    Product = apps.get_model('shop', 'Product')
    Category = apps.get_model('shop', 'Category')
    Order = apps.get_model('shop', 'Order')
    User = apps.get_model('auth', 'User')
    
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    total_orders = Order.objects.count()
    total_users = User.objects.count()
    
    pending_orders = Order.objects.filter(status='Pending').count()
    recent_orders = Order.objects.all().order_by('-created_at')[:5]
    low_stock = Product.objects.filter(stock__lt=10)[:5]
    recent_users = User.objects.all().order_by('-date_joined')[:5]
    
    total_sales = Order.objects.aggregate(Sum('total_price'))['total_price__sum'] or 0
    
    context = {
        'total_products': total_products,
        'total_categories': total_categories,
        'total_orders': total_orders,
        'total_users': total_users,
        'pending_orders': pending_orders,
        'recent_orders': recent_orders,
        'low_stock': low_stock,
        'recent_users': recent_users,
        'total_sales': total_sales,
    }
    return render(request, 'admin_dashboard/dashboard.html', context)

@login_required
@user_passes_test(is_admin)
def model_list(request, model_name):
    """Generic list view for any model"""
    try:
        app_label = 'auth' if model_name.lower() == 'user' else 'shop'
        model = apps.get_model(app_label, model_name.capitalize())
    except LookupError:
        messages.error(request, f"Model '{model_name}' not found")
        return redirect('admin_dashboard:dashboard')
    
    objects_list = model.objects.all()
    
    search_query = request.GET.get('search', '')
    if search_query:
        searchable_fields = [f.name for f in model._meta.fields if f.name in ['name', 'title', 'username', 'email']]
        if searchable_fields:
            q_filter = Q()
            for field in searchable_fields:
                q_filter |= Q(**{f"{field}__icontains": search_query})
            objects_list = objects_list.filter(q_filter)
    
    fields = [field.name for field in model._meta.fields if field.name not in ['id', 'password']]
    
    context = {
        'model_name': model_name,
        'objects': objects_list,
        'fields': fields,
        'search_query': search_query,
    }
    return render(request, 'admin_dashboard/model_list.html', context)

@login_required
@user_passes_test(is_admin)
def model_add(request, model_name):
    """Generic add view for any model"""
    try:
        app_label = 'auth' if model_name.lower() == 'user' else 'shop'
        model = apps.get_model(app_label, model_name.capitalize())
    except LookupError:
        messages.error(request, f"Model '{model_name}' not found")
        return redirect('admin_dashboard:dashboard')
    
    if request.method == 'POST':
        instance = model()
        for field in model._meta.fields:
            if field.name == 'id' or getattr(field, 'auto_now_add', False): 
                continue
            
            if field.is_relation and field.name in request.POST:
                rel_id = request.POST.get(field.name)
                if rel_id:
                    setattr(instance, field.name, field.related_model.objects.get(id=rel_id))
            elif field.get_internal_type() in ['FileField', 'ImageField']:
                if field.name in request.FILES:
                    setattr(instance, field.name, request.FILES[field.name])
            elif field.name in request.POST:
                setattr(instance, field.name, request.POST[field.name])
        
        instance.save()
        messages.success(request, f"{model_name.capitalize()} created successfully!")
        return redirect('admin_dashboard:model_list', model_name=model_name)
    
    fields_info = []
    for field in model._meta.fields:
        if field.name != 'id' and field.name != 'password':
            info = {
                'name': field.name,
                'verbose_name': field.verbose_name,
                'required': not field.blank,
                'type': 'text',
                'related_objects': field.related_model.objects.all() if field.is_relation else None,
            }
            if field.is_relation: info['type'] = 'select'
            elif field.get_internal_type() in ['ImageField', 'FileField']: info['type'] = 'file'
            fields_info.append(info)
            
    return render(request, 'admin_dashboard/model_form.html', {
        'model_name': model_name, 'fields': fields_info, 'is_edit': False
    })

@login_required
@user_passes_test(is_admin)
def model_edit(request, model_name, pk):
    """Generic edit view for any model"""
    try:
        app_label = 'auth' if model_name.lower() == 'user' else 'shop'
        model = apps.get_model(app_label, model_name.capitalize())
    except LookupError:
        messages.error(request, f"Model '{model_name}' not found")
        return redirect('admin_dashboard:dashboard')
    
    instance = get_object_or_404(model, id=pk)
    
    if request.method == 'POST':
        # FIXED: Track which fields were actually changed to avoid validation errors on dates
        updated_fields = []
        for field in model._meta.fields:
            # Skip ID and auto-generated date fields
            if field.name == 'id' or getattr(field, 'auto_now_add', False) or getattr(field, 'auto_now', False):
                continue
            
            if field.is_relation and field.name in request.POST:
                rel_id = request.POST.get(field.name)
                if rel_id:
                    setattr(instance, field.name, field.related_model.objects.get(id=rel_id))
                    updated_fields.append(field.name)
            elif field.get_internal_type() in ['FileField', 'ImageField']:
                if field.name in request.FILES:
                    setattr(instance, field.name, request.FILES[field.name])
                    updated_fields.append(field.name)
            elif field.name in request.POST:
                setattr(instance, field.name, request.POST[field.name])
                updated_fields.append(field.name)
        
        # Save only the fields that were processed
        if updated_fields:
            instance.save(update_fields=updated_fields)
        else:
            instance.save()
            
        messages.success(request, f"{model_name.capitalize()} updated successfully!")
        return redirect('admin_dashboard:model_list', model_name=model_name)
    
    fields_info = []
    for field in model._meta.fields:
        if field.name != 'id' and field.name != 'password':
            val = getattr(instance, field.name)
            info = {
                'name': field.name,
                'verbose_name': field.verbose_name,
                'required': not field.blank,
                'type': 'text',
                'value': val,
                'value_id': val.id if field.is_relation and val else None,
                'related_objects': field.related_model.objects.all() if field.is_relation else None,
                # Helpful flag for the template to know if it's a date
                'is_readonly': getattr(field, 'auto_now_add', False) or getattr(field, 'auto_now', False),
            }
            if field.is_relation: info['type'] = 'select'
            elif field.get_internal_type() in ['ImageField', 'FileField']: info['type'] = 'file'
            fields_info.append(info)
            
    return render(request, 'admin_dashboard/model_form.html', {
        'model_name': model_name, 'fields': fields_info, 'is_edit': True, 'object_id': pk
    })

@login_required
@user_passes_test(is_admin)
def model_delete(request, model_name, pk):
    """Generic delete view"""
    try:
        app_label = 'auth' if model_name.lower() == 'user' else 'shop'
        model = apps.get_model(app_label, model_name.capitalize())
    except LookupError:
        messages.error(request, f"Model '{model_name}' not found")
        return redirect('admin_dashboard:dashboard')
    
    instance = get_object_or_404(model, id=pk)
    if request.method == 'POST':
        instance.delete()
        messages.success(request, f"{model_name.capitalize()} deleted successfully!")
        return redirect('admin_dashboard:model_list', model_name=model_name)
        
    return render(request, 'admin_dashboard/model_confirm_delete.html', {'model_name': model_name, 'object': instance})