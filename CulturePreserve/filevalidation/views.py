import os
import cv2
import numpy as np
import librosa
import PyPDF2
from docx import Document
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from skimage.metrics import structural_similarity as ssim
from core.models import UploadedFile, LibraryObject

# Utility function to extract text content from supported files
def extract_text_from_file(file_path, file_type):
    if file_type in ["txt"]:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    
    elif file_type in ["pdf"]:
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            return " ".join([page.extract_text() for page in reader.pages if page.extract_text()])
    
    elif file_type in ["doc", "docx"]:
        doc = Document(file_path)
        return "\n".join([para.text for para in doc.paragraphs])
    
    return None  # Return None for unsupported text types

# Function to compute text similarity
def compute_text_similarity(new_text, existing_texts):
    texts = existing_texts + [new_text]
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(texts)
    
    similarity_scores = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1])
    return similarity_scores.flatten()

# Function to compute image similarity using SSIM
def compute_image_similarity(new_image_path, existing_image_paths):
    new_image = cv2.imread(new_image_path, cv2.IMREAD_GRAYSCALE)
    scores = []

    for existing_path in existing_image_paths:
        existing_image = cv2.imread(existing_path, cv2.IMREAD_GRAYSCALE)
        existing_image = cv2.resize(existing_image, (new_image.shape[1], new_image.shape[0]))
        score = ssim(new_image, existing_image)
        scores.append(score)

    return scores

# Function to extract key audio features
def extract_audio_features(file_path):
    y, sr = librosa.load(file_path)
    return np.mean(librosa.feature.mfcc(y=y, sr=sr), axis=1)

# Function to compute audio similarity
def compute_audio_similarity(new_audio_path, existing_audio_paths):
    new_features = extract_audio_features(new_audio_path)
    scores = []

    for existing_path in existing_audio_paths:
        existing_features = extract_audio_features(existing_path)
        score = np.dot(new_features, existing_features) / (np.linalg.norm(new_features) * np.linalg.norm(existing_features))
        scores.append(score)

    return scores

# View to handle file upload and similarity checking
@csrf_exempt
def upload_and_check_similarity(request):
    if request.method == "POST" and request.FILES.get("file"):
        uploaded_file = request.FILES["file"]
        file_name = uploaded_file.name
        file_extension = os.path.splitext(file_name)[1].lower().strip(".")
        
        if file_extension not in ["jpeg", "jpg", "png", "mp4", "pdf", "doc", "docx", "txt"]:
            return JsonResponse({"error": "Unsupported file format"}, status=400)
        
        # Save file temporarily
        temp_file_path = default_storage.save("temp/" + file_name, ContentFile(uploaded_file.read()))
        file_path = default_storage.path(temp_file_path)

        # Determine file type
        file_type = None
        if file_extension in ["jpeg", "jpg", "png"]:
            file_type = "image"
        elif file_extension in ["mp4"]:
            file_type = "video"
        elif file_extension in ["pdf", "doc", "docx", "txt"]:
            file_type = "text"

        similarity_scores = []
        
        # Compare text files
        if file_type == "text":
            new_text = extract_text_from_file(file_path, file_extension)
            existing_files = UploadedFile.objects.filter(file_type="text")
            existing_texts = [f.processed_content for f in existing_files if f.processed_content]
            similarity_scores = compute_text_similarity(new_text, existing_texts)
        
        # Compare images
        elif file_type == "image":
            existing_files = UploadedFile.objects.filter(file_type="image")
            existing_image_paths = [f.file.path for f in existing_files]
            similarity_scores = compute_image_similarity(file_path, existing_image_paths)
        
        # Compare audio (MP4 as audio)
        elif file_type == "video":
            existing_files = UploadedFile.objects.filter(file_type="video")
            existing_audio_paths = [f.file.path for f in existing_files]
            similarity_scores = compute_audio_similarity(file_path, existing_audio_paths)


        return JsonResponse({
            "message": "File uploaded successfully",
            "score": similarity_scores
        })

    return JsonResponse({"error": "No file uploaded"}, status=400)
