import os, tempfile, imagehash, cv2, pysimilar
from django.http import JsonResponse
from core.models import UploadedFile
from PIL import Image


def get_extension(file):
    return os.path.splitext(file.name)[1].lower()

def image_similarity(uploaded_image, db_images):
    uploaded_hash = imagehash.phash(Image.open(uploaded_image))
    scores = []
    for f in db_images:
        db_hash = imagehash.phash(Image.open(f.file.path))
        diff = uploaded_hash - db_hash
        scores.append((f.id, 1 - diff / 64))  # normalize
    return scores

def video_histogram_similarity(uploaded_path, db_videos):
    def get_histogram(path):
        cap = cv2.VideoCapture(path)
        ret, frame = cap.read()
        cap.release()
        if ret:
            hist = cv2.calcHist([frame], [0], None, [256], [0, 256])
            return cv2.normalize(hist, hist).flatten()
        return None

    uploaded_hist = get_histogram(uploaded_path)
    similarities = []
    for f in db_videos:
        db_hist = get_histogram(f.file.path)
        if db_hist is not None:
            score = cv2.compareHist(uploaded_hist, db_hist, cv2.HISTCMP_CORREL)
            similarities.append((f.id, score))
    return similarities

def compare_uploaded_file(file):
    try:
        ext = get_extension(file)
        db_files = UploadedFile.objects.filter(file__iendswith=ext, content__status='APPROVED')
        
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            for chunk in file.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        results = []

        if ext in ['.txt', '.docx', '.pdf']:
            # Text similarity
            uploaded_text = tmp_path
            db_texts = [f.file.path for f in db_files]
            text_similarities = [pysimilar.Pysimilar.compare(uploaded_text, db_text, isfile=True) for db_text in db_texts]
            results.extend([(f.id, sim) for f, sim in zip(db_files, text_similarities)])

        elif ext in ['.jpg', '.jpeg', '.png']:
            results = image_similarity(tmp_path, db_files)

        elif ext == '.mp4':
            results = video_histogram_similarity(tmp_path, db_files)

        os.remove(tmp_path)

        # Sort results by similarity score descending
        sorted_results = sorted(results, key=lambda x: x[1], reverse=True)
        return {'scores': sorted_results[:5], 'error': None}
    except Exception as e:
        return {'error': str(e)}