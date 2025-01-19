import os
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from .models import LibraryCategory, LibraryObject
from .forms import  LibraryObjectForm, CustomUserCreationForm
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
import json

@login_required(login_url=reverse_lazy('core:login'))
def home(request):
    objs = LibraryObject.objects.filter(status='APPROVED').order_by('-views')[:5].values('title', 'uniqueID')
    return render(request, 'index.html', {'trending': json.dumps(list(objs))})

def search(request):
    query = request.GET.get('term')
    if query:
        objectsToDisplay = LibraryObject.objects.filter(title__icontains=query, status='APPROVED').values('title', 'uniqueID')[:10]
        print(objectsToDisplay)
        objectsToDisplay = [{'label': obj['title'], 'value': obj['uniqueID']} for obj in objectsToDisplay]
        return JsonResponse(objectsToDisplay, safe=False)
    return JsonResponse([], safe=False)

@login_required(login_url=reverse_lazy('core:login'))
def libraryhome(request):
    categories = LibraryCategory.objects.all()
    objectsToDisplay = LibraryObject.objects.filter(status="APPROVED").order_by('-views')
    return render(request, 'library.html', {'categories': categories, 'objects': objectsToDisplay.distinct()})

def library(request, pk):
    if pk == 'all':
        objectsToDisplay = LibraryObject.objects.all().order_by('-views')
        return render(request, 'category.html', {'objectsToDisplay': objectsToDisplay.distinct()})
    category, *subcategories = pk.split('-')
    objectsToDisplay = LibraryObject.objects.filter(category__name=category)
    if subcategories:
        subcategories = list(map(lambda x: x.upper(), subcategories))
        if subcategories[0]:
            objectsToDisplay = objectsToDisplay.filter(era=subcategories[0])
        if subcategories[1]:
            objectsToDisplay = objectsToDisplay.filter(region=subcategories[1])
        if subcategories[2]:
            objectsToDisplay = objectsToDisplay.filter(style=subcategories[2])

    objects_list = list(objectsToDisplay.distinct().order_by('-views').values())
    return JsonResponse({'objectsToDisplay': objects_list})

@login_required(login_url=reverse_lazy('core:login'))
def detail(request, pk):
    artefact = get_object_or_404(LibraryObject, uniqueID=pk)
    return render(request, 'detail.html', {'artefact': artefact})

@login_required(login_url=reverse_lazy('core:login'))
def upload(request):
    if request.method == 'POST':
        library_object_form = LibraryObjectForm(request.POST, request.FILES)
        files = request.FILES.getlist('files')

        if library_object_form.is_valid():
            library_object = library_object_form.save(commit=False)
            library_object.user = request.user
            library_object.save()

            folder_path = os.path.join('media/library/objects', str(library_object.uniqueID), 'content')
            os.makedirs(folder_path, exist_ok=True)
            for file in files:
                file_path = os.path.join(folder_path, file.name)
                with open(file_path, 'wb+') as destination:
                    for chunk in file.chunks():
                        destination.write(chunk)


            return redirect('core:success')

    else:
        library_object_form = LibraryObjectForm()

    context = {
        'library_object_form': library_object_form,
    }

    return render(request, 'upload.html', context)

def success(request):
    return render(request, 'success.html')

def login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            return redirect('core:home')
        else:
            return render(request, 'login.html', {'error': 'Invalid username or password'})

    return render(request, 'login.html')

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(request, username=username, password=password)
            if user is not None:
                auth_login(request, user)
                return redirect('core:home')
    else:
        form = CustomUserCreationForm()

    return render(request, 'register.html', {'form': form})
@login_required(login_url=reverse_lazy('core:login'))
def logout(request):
    auth_logout(request)
    return redirect('core:login')