from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib import messages
from django.urls import reverse
from django.contrib.auth import logout

def register_view(request):
    if request.method == 'POST':
        username = request.POST['username'].strip()
        email = request.POST['email'].strip()
        password = request.POST['password'].strip()

        # Check for duplicates
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already taken")
            return redirect('accounts:register')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect('accounts:register')

        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )

        
        login(request, user)
        messages.success(request, f"Account created! Welcome {user.username}!")
        return redirect(reverse('shop:product_list'))

    return render(request, 'accounts/register.html')

def logout_view(request):
    logout(request)
    messages.success(request, "You have successfully logged out.")
    return redirect('accounts:login')

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome {user.username}!")
            
            # Check if user is admin (staff or superuser)
            if user.is_staff or user.is_superuser:
                return redirect('admin_dashboard:dashboard')
            else:
                return redirect('shop:product_list')
        else:
            return render(request, 'accounts/login.html', {'error':'Invalid login'})
    
    return render(request, 'accounts/login.html')