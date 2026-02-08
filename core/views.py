from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import Organization
from django.contrib import messages

def public_index(request):
    organizations = Organization.objects.all()
    return render(request, 'core/index.html', {'organizations': organizations})

def org_detail(request, org_id):
    org = get_object_or_404(Organization, id=org_id)
    events = org.events.all().order_by('-date')
    return render(request, 'core/org_detail.html', {'org': org, 'events': events})

def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Create Organization for the user
            Organization.objects.create(user=user, name=f"{user.username} 的机构")
            login(request, user)
            return redirect('dashboard_home')
    else:
        form = UserCreationForm()
    return render(request, 'core/register.html', {'form': form})

@login_required
def dashboard_home(request):
    org = request.user.organization
    if request.method == 'POST':
        org.name = request.POST.get('name')
        org.description = request.POST.get('description')
        if request.FILES.get('logo'):
            org.logo = request.FILES.get('logo')
        org.save()
        messages.success(request, '机构信息更新成功')
    
    return render(request, 'core/dashboard.html', {'org': org})
