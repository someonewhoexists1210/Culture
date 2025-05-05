import json, requests
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from .models import LibraryCategory, LibraryObject, Message, Conversation, CustomUser
from .forms import  LibraryObjectForm, CustomUserCreationForm
from django.contrib.auth import authenticate, login as auth_login
from django.contrib.auth import logout as auth_logout
from django.template.loader import get_template


def home(request):
    objs = LibraryObject.objects.filter(status='APPROVED').order_by('-views')[:5].values('title', 'uniqueID')
    return render(request, 'index.html', {'trending': json.dumps(list(objs))})

def search(request):
    query = request.GET.get('term')
    if query:
        objectsToDisplay = LibraryObject.objects.filter(title__icontains=query, status='APPROVED').values('title', 'uniqueID')[:10]
        objectsToDisplay = [{'label': obj['title'], 'value': obj['uniqueID']} for obj in objectsToDisplay]
        return JsonResponse(objectsToDisplay, safe=False)
    return JsonResponse([], safe=False)

def libraryhome(request):
    categories = LibraryCategory.objects.all()
    objectsToDisplay = LibraryObject.objects.filter(status="APPROVED").order_by('-views')
    return render(request, 'library.html', {'categories': categories, 'objects': objectsToDisplay.distinct()})

def library(request, pk):
    if pk == 'all':
        objects_list = list(LibraryObject.objects.filter(status='APPROVED').order_by('-views').values())
        return JsonResponse({'objectsToDisplay': objects_list})
    category, *subcategories = pk.split('-')
    if category == 'all':
        objectsToDisplay = LibraryObject.objects.filter(status='APPROVED')
    else:
        objectsToDisplay = LibraryObject.objects.filter(category__name=category, status='APPROVED')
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
    if request.user != artefact.user and request.user not in artefact.viewers.all():
        artefact.views += 1
        artefact.viewers.add(request.user)
        artefact.save()
    return render(request, 'detail.html', {'artefact': artefact})

def convos(request, id):
    if not request.user.is_authenticated or isinstance(request.user, CustomUser) == False:
        return HttpResponse(status=401)

    if id == 'all':
        if Conversation.objects.filter(user=request.user, content=None).exists():
            conversation = Conversation.objects.get(user=request.user, content=None)
        else:
            return JsonResponse({'messages': []})
    else:
        id = int(id)
        obj = LibraryObject.objects.get(uniqueID=id)
        if Conversation.objects.filter(content=obj, user=request.user).exists():
            conversation = Conversation.objects.get(content=obj, user=request.user)
        else:
            return JsonResponse({'messages': []})
    
    if 'conversation' in locals():
        messages = list(Message.objects.filter(conversation=conversation).values('message', 'ai_response', 'timestamp'))
        return JsonResponse({'messages': messages})
    else:
        return JsonResponse({'messages': []})

@login_required()
def upload(request):
    if request.method == 'POST':
        library_object_form = LibraryObjectForm(request.POST, request.FILES)
        files = request.FILES.getlist('files')

        if library_object_form.is_valid():
            library_object = library_object_form.save(commit=False)
            library_object.user = request.user
            library_object.save()

            for file in files:
                library_object.files.create(file=file)
                
            a = requests.get(request.build_absolute_uri(reverse_lazy('aiApp:process_uploaded_files', kwargs={'content_id': library_object.uniqueID}))) 
            if a.status_code != 200:   
                if a.status_code == 400:
                    library_object.rejected_reason = a.json()['error']
                    library_object.status = 'REJECTED'
                    library_object.save()
                    return redirect('core:unsuccessful', id=library_object.uniqueID)
                else:
                    print('Error:', a.status_code, a.text)
                    library_object.status = 'ERROR'
                    library_object.save()
                    return redirect('core:error', error=a.status_code)
            return redirect('core:success')

    else:
        library_object_form = LibraryObjectForm()

    context = {
        'library_object_form': library_object_form,
    }

    return render(request, 'upload.html', context)

def error(request, error):
    if error == 404:
        return render(request, 'error.html', {'error': 'Page not found'})
    elif error == 500:
        return render(request, 'error.html', {'error': 'Something went wrong on our side. Please try again later'})
    return render(request, 'error.html', {'error': error})

def unapproved(request, id):
    obj = LibraryObject.objects.get(uniqueID=id)
    return render(request, 'unapproved.html', {'error': obj.rejected_reason, 'object': obj})


def success(request):
    return render(request, 'success.html')

def login(request):
    print('visit')
    if request.method == 'POST':
        username = request.POST.get('username')
        user = authenticate(request, username=username)
        if user is not None:
            auth_login(request, user)
            return redirect('core:home')
        else:
            return render(request, 'login.html', {'error': 'Invalid username or password'})

    print('visit2')
    print(get_template('login.html').origin)
    return render(request, 'login.html')

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('core:home')

    else:
        form = CustomUserCreationForm()

    return render(request, 'register.html', {'form': form})

@login_required(login_url=reverse_lazy('core:login'))
def logout(request):
    auth_logout(request)
    return redirect('core:login')