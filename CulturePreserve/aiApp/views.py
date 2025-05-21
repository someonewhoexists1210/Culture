from io import BytesIO
from django.http import JsonResponse
from django.urls import reverse_lazy
from core.models import Conversation, LibraryObject, RejectDetail, UploadedFile, Summary, Message
from openai import OpenAI
from langdetect import detect
from langdetect.lang_detect_exception import LangDetectException
from dotenv import load_dotenv
import base64, json, subprocess, os, pymupdf
from requests.exceptions import ConnectionError
from PIL import Image
from .validation import compare_uploaded_file

load_dotenv('.env')

max_width, max_height = 1920, 1080

bot_name = "CulturalBot"

GHOSTSCRIPT_PATH = os.getenv("GHOSTSCRIPT_PATH")
os.environ["PATH"] += os.pathsep + os.path.dirname(GHOSTSCRIPT_PATH)


def image_to_base64(image_path):
    """Convert an image to a Base64-encoded string."""
    try:
        with open(image_path, "rb") as image_file:
            binary_data = image_file.read()
            base64_data = base64.b64encode(binary_data)
            base64_string = base64_data.decode("utf-8")
        return base64_string
    except Exception as e:
        print(f"Error encoding image: {str(e)}")
        return None

load_dotenv('.env')

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

def optimize_pdf(input_file):
    temp_output_file = "temp_optimized.pdf"
    if not os.path.isfile(input_file):
        raise FileNotFoundError(f"Input file not found: {input_file}")

    args = [
        "ps2pdf",
        "-dCompatibilityLevel=1.4",
        "-dPDFSETTINGS=/ebook", 
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        input_file,
        temp_output_file,
    ]

    try:
        subprocess.run(args, check=True)
        os.replace(temp_output_file, input_file)
        print(f"Optimized PDF: {input_file}")
    except subprocess.CalledProcessError as e:
        print(f"Ghostscript error: {e}")
        if os.path.exists(temp_output_file):
            os.remove(temp_output_file)
    except Exception as e:
        print(f"Unexpected error: {e}")
        if os.path.exists(temp_output_file):
            os.remove(temp_output_file)

def pdf_analysis(file_path):
    """
    Extract text from a PDF file. Use OCR for non-text PDFs.
    """
    optimize_pdf(file_path)
    
    try:
        pdf_document = pymupdf.open(file_path)
        pdf_data = []
        for page_num in range(len(pdf_document)):
            page = pdf_document.load_page(page_num)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            buffered = BytesIO()
            img.save(buffered, format="JPEG")
            pdf_data.append(base64.b64encode(buffered.getvalue()).decode("utf-8"))
        pdf_document.close()

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a PDF content analyzer."},
                {"role": "user", "content": 'Analyze the following PDF content for cultural significance and provide a detailed analysis of mainly what is in the pdf only. Give at max 1000 words.'},
                {"role": "user", "content": [{"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}} for image in pdf_data]},
            ],
            max_tokens=1500,
            temperature=0.0,
        )
        
        analysis = response.choices[0].message.content
        return analysis
    except Exception as e:
        return f"Error extracting text from PDF: {str(e)}"

def process_video(file_path):
    """Process a video to generate an overall description."""

    def extract_optimized_frames(video_path, output_dir, scene_threshold=0.5, fps=0.1):
        """Extract optimized frames using scene detection and interval-based fallback."""

        

        ffmpeg_path = os.getenv('FFMPEG_PATH')

        # Normalize paths
        video_path = os.path.abspath(video_path)
        output_dir = os.path.abspath(output_dir)

        scene_command = [
            ffmpeg_path,
            "-i", video_path,
            "-vf", f"select='gt(scene,{scene_threshold})',showinfo",
            "-fps_mode", "vfr",
            f"{output_dir}\\scene_%04d.png"
        ]
        subprocess.run(scene_command)

        interval_command = [
            ffmpeg_path,
            "-i", video_path,
            "-vf", f"fps={fps}",
            f"{output_dir}\\interval_%04d.png"
        ]
        subprocess.run(interval_command)

    def transcribe_audio(video_path):
        """Transcribe the audio in the video using Whisper."""
        audio_file = open(video_path, "rb")
        transcription = client.audio.transcriptions.create(
            model="whisper-1", 
            file=audio_file, 
            response_format="text"
        )
        audio_file.close()
        transcription = ' '.join(transcription.strip().split(' '))

        return transcription

    try:
        temp_dir = "temporary/process/frames"
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

        extract_optimized_frames(file_path, temp_dir)
        audio_text = transcribe_audio(file_path)
        image_text = ""

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": [
                        {'type': 'text', 'text': "You are a cultural content analyzer."}
                    ]},
                    {"role": "user", "content": [
                        {'type': 'text', 'text': f"Attached are multiple frames of a video.Give a overall description of the video in about 120 words"}
                    ]},
                ] + [{'role': 'user', 'content': 
                      [
                        {'type': 'image_url', 'image_url': {'url': f"data:image/png;base64,{image}"}} for image in [image_to_base64(os.path.join(temp_dir, f)) for f in os.listdir(temp_dir)]
                    ]
                      
                    }]
            )
            image_text = response.choices[0].message.content
        except Exception as e:
            print(f"Error processing video: {str(e)}")
            return f"Error processing video: {str(e)}"
        

        combined_text = f"Audio: {audio_text}\n Frame descriptions: {image_text}"
        
        for root, dirs, files in os.walk(temp_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
    

        return combined_text
    except Exception as e:
        print(f"Error processing video: {str(e)}")
        return f"Error processing video: {str(e)}"

def classify_image(file_path, file_type, detail=True):
    """Classify image content with GPT."""
    image = image_to_base64(file_path)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": [
                {'type': 'text', 'text': "You are a cultural content analyzer."}
            ]},
            {"role": "user", "content": [
                {'type': 'text', 'text': f"Analyze the following image for cultural significance: Give only {"detailed" if detail else 'around 20 words with very very brief'} description in at max 250 words and use no other words."},
                {'type': 'image_url', "image_url": {"url": f"data:image/{file_type};base64,{image}"}},
            ]},
        ],
        max_tokens=150,
    )
    re = response.choices[0].message.content
    return re

def check_for_inappropriate_content(text, topic=''):
    """Check for inappropriate content in text."""

    prompt = f"""
    Review the following content {text}:

    - Is the content appropriate?. Check if it is appropriate for a cultural preservation content library.
    - If yes, check if "{topic}" is a valid cultural topic and if the topic is related to the content.
    - If no, tell why it's inappropriate.

    Respond in this format:
    {{
        "appropriate": "<True/False>",
        "topic": "<is the topic a valid cultural topic True/False>?",
        "explanation": "<If inappropriate, provide a reason.>",
        "explanation2": "<How is the topic a valid cultural topic and how is it related to the content?>"
    }}
    """


    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": [
                {'type': 'text', 'text': "You are a cultural content reviewer."}
            ]},
            {"role": "user", "content": [
                {'type': 'text', 'text': prompt}
            ]},
        ],
    )
    try:
        response_content = response.choices[0].message.content
        cleaned_response = response_content.strip('```json\n').strip('```').strip()
        response_json = json.loads(cleaned_response)
        return response_json
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON decode error: {str(e)}")

def process_uploaded_files(request, content_id):
    """Process all files in a provided folder."""
    content_entry = LibraryObject.objects.get(uniqueID=content_id)

    try:
        allcontent = []
        files = content_entry.files.all()
        for file in files:
            file_path = file.file.path
            file_name = file.file.name
            if not os.path.isfile(file_path):
                continue

            file_type = file_name.split(".")[-1].lower()
            processed_content = None

            if file_type == "pdf":
                processed_content = pdf_analysis(file_path)
            elif file_type in {"jpg", "jpeg", "png"}:
                processed_content = classify_image(file_path, file_type)
            elif file_type in {"mp4", "avi", "mov"}:
                processed_content = process_video(file_path)
            elif file_type in {"txt", "docx"}:
                with open(file_path, "r") as file:
                    processed_content = file.read()

            
            if "Error" in processed_content:
                return JsonResponse({"error": processed_content}, status=500)

                
            res = compare_uploaded_file(file.file)

            if res['error']:
                print(f"Error validating file: {res['error']}")
                return JsonResponse({"error": res['error']}, status=400)
            scores = list(map(lambda x: x[1] >=0.95, list(res['scores'])))
            if any(scores):
                content_entry.status = "REJECTED"
                content_entry.save()
                RejectDetail.objects.create(content=content_entry, file=file, reason=f"File was too similar to {scores.count(True)} files already on the library.")
                return JsonResponse({"error": "File is similar to existing files."}, status=400)


            allcontent.append(f"\n--- File: {file_name} ({file_type}) ---\n{processed_content}")

            inappropriate = check_for_inappropriate_content(processed_content, content_entry.title)
            if inappropriate['appropriate'] == "False":
                content_entry.status = "REJECTED"
                content_entry.save()
                RejectDetail.objects.create(content=content_entry, file=file, reason=inappropriate['explanation'])
                return JsonResponse({"error": "Inappropriate content detected.", 'response': inappropriate}, status=400)
            if inappropriate['topic'] == "False":
                content_entry.status = "REJECTED"
                content_entry.save()
                RejectDetail.objects.create(content=content_entry, file=file, reason=inappropriate['explanation2'])
                return JsonResponse({"error": "Invalid cultural topic detected.", 'response': inappropriate}, status=400)

            try:
                detected_language = detect(processed_content)
            except LangDetectException:
                detected_language = "unknown"

            file.processed_content = processed_content
            file.language = detected_language
            file.save()

        if not allcontent:
            content_entry.status = "REJECTED"
            content_entry.save()
            return JsonResponse({"error": "No valid files found."}, status=400)


        if len(allcontent) == 1:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": [
                        {'type': 'text', 'text': "You are a cultural content analyzer."}
                    ]},
                    {"role": "user", "content": [
                        {'type': 'text', 'text': f'''{allcontent}  -----  Provided is a file. Give a number from 0 to 1 based on how closely related it is to title: {content_entry.title}, description: {content_entry.description} and if they fit these criterias: ERA: {content_entry.era}, STYLE: {content_entry.style}, REGION: {content_entry.region}. Give in this format: {{"score": <number>, "reason": "<short reason for score>"}}'''}
                    ]},
                ],
                max_tokens=150,
            )
            resp = response.choices[0].message.content
            try:
                resp = json.loads(resp)
                score = float(resp['score'])
                reason = resp['reason']
                print(score, reason)
            except json.JSONDecodeError as e:
                return JsonResponse({"error": f"JSON decode error: {str(e)}"}, status=500)
            
        else:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": [
                        {'type': 'text', 'text': "You are a cultural content analyzer."}
                    ]},
                    {"role": "user", "content": [
                        {'type': 'text', 'text': f'''{allcontent}  -----  Provided is a list of processed material from multiple files. Give a number from 0 to 1 based on how closely related you think they are, how related to title: {content_entry.title}, description: {content_entry.description}, and if they fit these criterias: ERA: {content_entry.era}, STYLE: {content_entry.style}, REGION: {content_entry.region}. Give in this format: {{"score": <number>, "reason": "<short reason for score>"}}'''}
                    ]},
                ],
                max_tokens=150,
            )
            resp = response.choices[0].message.content
            try:
                resp = json.loads(resp)
                score = float(resp['score'])
                reason = resp['reason']
                
            except json.JSONDecodeError as e:
                return JsonResponse({"error": f"JSON decode error: {str(e)}"}, status=500)

        if score < 0.5:
            content_entry.status = "REJECTED"
            content_entry.save()
            RejectDetail.objects.create(content=content_entry, file=file, reason=f'Similarity score given: {score * 100} Reason: {reason}')
            return JsonResponse({"error": "File(s) are not closely related or not related to title and selected categories."}, status=400)
        
        content_entry.status = "APPROVED"
        content_entry.save()
        return JsonResponse({"message": "Files processed successfully."}, status=200)

    except Exception as e:
        if isinstance(e, ConnectionError):
            return JsonResponse({"error": "Connection error. Please try again later."}, status=500)
        return JsonResponse({"error": str(e)}, status=500)

def generate_combined_explanation(request, content_id):
    """Generate a combined explanation for a cultural content."""
    if request.method != "GET":
        return JsonResponse({"error": "Invalid request method."}, status=405)
    user_age = int(request.user.age or 18)
    content_entry = LibraryObject.objects.get(uniqueID=content_id)
    if Summary.objects.filter(content=content_entry, age=user_age).exists():
        summary = Summary.objects.get(content=content_entry, age=user_age)
        print('Summary found from cache')
        return JsonResponse({'Summary': summary.summary, 'Significance': summary.significance, 'Fact': summary.facts}, status=200)

    files = content_entry.files.all()

    combined_content = ""

    for file in files:
        name = file.file.name.split("/")[-1]
        combined_content += f"\n--- File: {name.split('.')[0]} ({name.split('.')[1]}) ---\n"
        combined_content += file.processed_content or ""

    prompt = f"""

    

    Based on the user's age, generate a simplified cultural explanation that includes:
    {'''{
        "Summary": "<A brief summary of the content.>",
        "Significance": "<The cultural significance of the content.>",
        "Fact": "<A fun fact or story that inspires curiosity.>"
    }'''}

    Follow the exact format above in answer. Don't include json delimiter but make it JSON parsable by including the curly braces and quotes.

    Content title and Combined Extracted Content: 
    Age: {user_age}
    Title: '{content_entry.title}'
    Content: {combined_content}

    """

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": [{
                        "type": "text",
                        "text": "You are an assistant generating cultural explanations."
                }]},
                {"role": "user", "content": [{'type': 'text', 'text': prompt}]},
            ],
            max_tokens=900,
            temperature=0.7,
        )
        explanation = response.choices[0].message.content

        try:
            explanation_json = json.loads(explanation)
            Summary.objects.create(
                content=content_entry,
                age=user_age,
                summary=explanation_json["Summary"],
                significance=explanation_json["Significance"],
                facts=explanation_json["Fact"]
            )
            if user_age == 18:
                content_entry.summary = explanation_json["Summary"]
                content_entry.save()
        except json.JSONDecodeError as e:
            return JsonResponse({"error": f"JSON decode error: {str(e)}"}, status=500)
        


        return JsonResponse(explanation_json, status=200)   
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
    
def conversation(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            content_id = data.get('content_id', None)
            user_message = data.get('message', '')
            if Conversation.objects.filter(content_id=content_id, user=request.user).exists():
                conversation = Conversation.objects.get(content_id=content_id, user=request.user)
            else:
                conversation = Conversation.objects.create(content_id=content_id, user=request.user)
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        

        previous_messages = list(Message.objects.filter(conversation=conversation).order_by('-timestamp')[:5].values('message', 'ai_response'))

        content_entry = LibraryObject.objects.get(uniqueID=content_id)
        cultural_context = content_entry.description + ". "
        
        matched_files = []
        for artefact_file in UploadedFile.objects.filter(content=content_entry):
            if artefact_file.file_name.lower() in user_message.lower() or artefact_file.file_ in user_message.lower():
                matched_files.append(artefact_file)

        if matched_files != []:
            for file in matched_files:
                cultural_context += (
                    f"The file '{file.file_name}' contains the following details: {file.processed_content}. "
                )

        prompt = (
            "You are a cultural artefact expert who inspires curiosity. "
            "Answer the following question by weaving in both general cultural context and any specific details provided when relevant. "
            "Make sure you answer the question correctly, and if asked, use data from the context provided. "
            "Link back to previous messages as well. \n\n"
            "If you can't find the answer or don't understand the question, you can say so. \n\n"
            "Don't make the message too long, at max 100 words \n\n"
            f"Previous messages: {previous_messages}"
            f"Context: {cultural_context}\n\n"
            f"User: {user_message}\n"
            "Chatbot:"
        )

        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7 
            )
            answer = response.choices[0].message.content
        except Exception as e:
            answer = "Sorry, I encountered an error. Please try again later."

        Message.objects.create(conversation=conversation, message=user_message, ai_response=answer)
        return JsonResponse({'response': answer})
    else:
        if request.user.is_authenticated:
            question = request.GET.get('user_input', '')
            if Conversation.objects.filter(user=request.user, content=None).exists():
                conversation = Conversation.objects.get(user=request.user, content=None)
            else:
                conversation = Conversation.objects.create(user=request.user, content=None)
            
            previous_messages = list(Message.objects.filter(conversation=conversation).order_by('-timestamp')[:5].values('message', 'ai_response'))
            prompt = (
                "You are a chatbot for a cultural artefact library. "
                "Below I have given you a overview of the website and the titles of some of the most popular artefacts. "
                "You are to answer the user's question based on the context given, by giving navigation help or suggesting artefacts. "
                "Make sure you answer the question as briefly as possible and link back to previous messages when relevant. \n\n"
                "If you can't find the answer or don't understand the question, you can say so. \n\n"
                "Overview of the website: The website is a cultural artefact library that provides information on various artefacts. "
                "The website has a search feature that allows users to search for artefacts by title, era, style, and region or by title "
                "The website also has a chat feature that allows users to ask questions about artefacts. "
                "The website has a summary feature that provides a brief summary of an artefact based on the user's age. "
                "The website has a file upload feature that allows users to upload files related to an artefact. "
                "The website has 9 pages: Home page, Upload page, Detail Page, Login page, Register page, Success page, Error page, Library Page, and a Unapproved page. "
                "The website has buttons for home page in every page near the bottom"
                f"Popular artefacts: The most popular artefacts are: {list(LibraryObject.objects.all().order_by('-views')[:10].values('title'))} "
                f"Previous messages: {previous_messages}\n\n"
                f"User: {question}\n"
            )

            try:
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7 
                )
                answer = response.choices[0].message.content
            except Exception as e:
                answer = "Sorry, I encountered an error. Please try again later."

            Message.objects.create(conversation=conversation, message=question, ai_response=answer)
            return JsonResponse({'response': answer})
        return JsonResponse({'error': 'User not authenticated.'}, status=401)