from django.forms import modelformset_factory
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from .models import LibraryCategory, LibraryObjectFile, LibraryObject
from .forms import LibraryObjectFileForm, LibraryObjectForm, CustomUserCreationForm
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout

@login_required(login_url=reverse_lazy('core:login'))
def home(request):
    objs = LibraryObject.objects.filter(status='APPROVED').order_by('-views')[:5]
    return render(request, 'index.html', {'trending': objs})

@login_required(login_url=reverse_lazy('core:login'))
def libraryhome(request):
    categories = LibraryCategory.objects.all()
    objectsToDisplay = LibraryObject.objects.all().order_by('-views')
    return render(request, 'library.html', {'categories': categories, 'objects': objectsToDisplay.distinct()})

def library(request, pk):
    if pk == 'all':
        objectsToDisplay = LibraryObject.objects.all().order_by('-views')
        return render(request, 'category.html', {'objectsToDisplay': objectsToDisplay.distinct()})
    category, *subcategories = pk.split('-')
    objectsToDisplay = LibraryObject.objects.filter(category__id=int(category))
    for subcategory in subcategories:
        objectsToDisplay = objectsToDisplay.filter(subcategory__id=int(subcategory))

    return render(request, 'category.html', {'objectsToDisplay': objectsToDisplay.distinct().order_by('-views')})

@login_required(login_url=reverse_lazy('core:login'))
def detail(request, pk):
    artefact = get_object_or_404(LibraryObject, uniqueID=pk)
    return render(request, 'detail.html', {'artefact': artefact})

@login_required(login_url=reverse_lazy('core:login'))
def upload(request):
    FileFormSet = modelformset_factory(LibraryObjectFile, form=LibraryObjectFileForm, extra=1, can_delete=True)

    if request.method == 'POST':
        library_object_form = LibraryObjectForm(request.POST, request.FILES)
        file_formset = FileFormSet(request.POST, request.FILES, queryset=LibraryObjectFile.objects.none())

        if library_object_form.is_valid() and file_formset.is_valid():
            library_object = library_object_form.save(commit=False)
            library_object.user = request.user
            library_object.save()

            for form in file_formset:
                if form.cleaned_data and not form.cleaned_data.get('DELETE', False):
                    file_instance = form.save(commit=False)
                    file_instance.object = library_object
                    file_instance.save()

            return redirect('core:success')

    else:
        library_object_form = LibraryObjectForm()
        file_formset = FileFormSet(queryset=LibraryObjectFile.objects.none())

    context = {
        'library_object_form': library_object_form,
        'file_formset': file_formset,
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