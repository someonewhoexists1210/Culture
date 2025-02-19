from io import BytesIO
from django.http import JsonResponse
from django.urls import reverse_lazy
from core.models import Conversation, LibraryObject, UploadedFile, Summary, Message
from openai import OpenAI
from PIL import Image
from langdetect import detect
from langdetect.lang_detect_exception import LangDetectException
from dotenv import load_dotenv
from django.conf import settings
import base64, json, pymupdf, subprocess, os, pytesseract, ghostscript
import requests

load_dotenv('.env')

bot_name = "CulturalBot"

GHOSTSCRIPT_PATH = os.getenv("GHOSTSCRIPT_PATH")
os.environ["PATH"] += os.pathsep + os.path.dirname(GHOSTSCRIPT_PATH)
pytesseract.pytesseract.tesseract_cmd = os.getenv("TESSERACT_PATH")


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

    args = [
        "ps2pdf",
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        "-dPDFSETTINGS=/ebook", 
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        f"-sOutputFile={temp_output_file}",
        input_file,
    ]

    gs_args = [a.encode("utf-8") for a in args]

    try:
        ghostscript.Ghostscript(*gs_args)
        os.replace(temp_output_file, input_file)
        print(f"Optimized PDF has replaced the original: {input_file}")
    except ghostscript.GhostscriptError as e:
        print(f"Error optimizing PDF: {e}")
        if os.path.exists(temp_output_file):
            os.remove(temp_output_file)
    except Exception as e:
        print(f"Unexpected error: {e}")
        if os.path.exists(temp_output_file):
            os.remove(temp_output_file)


def extract_text_from_pdf(file_path):
    """
    Extract text from a PDF file. Use OCR for non-text PDFs.
    """
    optimize_pdf(file_path)
    try:
        pdf_document = pymupdf.open(file_path)
        text = ""

        for page_num in range(len(pdf_document)):
            page = pdf_document[page_num]
            page_text = page.get_text()
            pix = page.get_pixmap(dpi=300)
            img = Image.open(BytesIO(pix.tobytes("png")))
            print("Extracted text from image.")
            text += f'\n Page {page_num + 1} Text: {page_text if page_text else ""} |Extracted text from OCR: {pytesseract.image_to_string(img)}'
        pdf_document.close()
        print("Extracted text from PDF: \n ", text)
        return text

    except Exception as e:
        return f"Error extracting text from PDF: {str(e)}"

def extract_text_from_image(file_path):
    """Perform OCR on an image file."""
    try:
        image = Image.open(file_path)
        text = pytesseract.image_to_string(image)
        print("Extracted text from image: \n ", text)
        return text
    except Exception as e:
        return f"Error extracting text from image: {str(e)}"


def process_video(file_path):
    """Process a video to generate an overall description."""

    def extract_optimized_frames(video_path, output_dir, scene_threshold=0.5, fps=0.5):
        """Extract optimized frames using scene detection and interval-based fallback."""

        

        ffmpeg_path = os.path.abspath('C:\\Users\\darsh\\OneDrive\\Desktop\\Coding\\Culture\\ffmpeg-7.1-essentials_build\\bin\\ffmpeg.exe')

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
        print("Transcribed audio content: \n", transcription)

        return transcription

    try:
        temp_dir = "temporary/process/frames"
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

        extract_optimized_frames(file_path, temp_dir)
        audio_text = transcribe_audio(file_path)
        image_text = ""
        for i, image_name in enumerate(os.listdir("temporary/process/frames")):
            image_path = os.path.join("temporary/process/frames", image_name)
            image_text += f"Frame {i}: " + classify_image(image_path, 'png') + "\n"

        combined_text = f"Audio: {audio_text}\n Frame descriptions: {image_text}"
        print("Processed video content: \n", combined_text)
        
        for root, dirs, files in os.walk(temp_dir, topdown=False):
            for name in files:
                os.remove(os.path.join(root, name))
            for name in dirs:
                os.rmdir(os.path.join(root, name))
    

        return combined_text
    except Exception as e:
        print(f"Error processing video: {str(e)}")
        return f"Error processing video: {str(e)}"



def classify_image(file_path, file_type):
    """Classify image content with GPT."""
    image = image_to_base64(file_path)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": [
                {'type': 'text', 'text': "You are a cultural content analyzer."}
            ]},
            {"role": "user", "content": [
                {'type': 'text', 'text': f"Analyze the following image for cultural significance: Give only detailed description in at max 250 words and use no other words."},
                {'type': 'image_url', "image_url": {"url": f"data:image/{file_type};base64,{image}"}},
            ]},
        ],
        max_tokens=150,
    )
    re = response.choices[0].message.content
    print("Classified image content: \n", re)
    return re

def check_for_inappropriate_content(text, topic=''):
    """Check for inappropriate content in text."""

    prompt = f"""
    Review the following content {text}:

    - Is the content appropriate?.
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
        print("Inappropriate content check response: \n", cleaned_response)
        return response_json
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON decode error: {str(e)}")

def process_uploaded_files(request, content_id):
    """Process all files in a provided folder."""
    content_entry = LibraryObject.objects.get(uniqueID=content_id)
    folder_path = os.path.join(settings.MEDIA_ROOT, 'library/objects/' + str(content_id) + '/content')


    print(f"Processing files in folder: {folder_path}")
    if not folder_path or not os.path.exists(folder_path):
        print("Invalid folder path.")
        return JsonResponse({"error": "Invalid folder path."}, status=500)

    try:
        allcontent = []
        for file_name in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file_name)
            print(f"Processing file: {file_path}")
            if not os.path.isfile(file_path):
                continue

            file_type = file_name.split(".")[-1].lower()
            processed_content = None

            if file_type == "pdf":
                processed_content = extract_text_from_pdf(file_path)
            elif file_type in {"jpg", "jpeg", "png"}:
                processed_content = classify_image(file_path, file_type)
            elif file_type in {"mp4", "avi", "mov"}:
                processed_content = process_video(file_path)
            elif file_type in {"txt", "docx"}:
                with open(file_path, "r") as file:
                    processed_content = file.read()

            
            url = request.build_absolute_uri(reverse_lazy('filevalidation:validate_file'))
            with open(file_path, 'rb') as f:
                response = requests.post(url, files={'file': f})
            if response.status_code != 200:
                print(f"Error calling URL: {response.status_code} - {response.text}")
            else:
                print(f"URL called successfully: {response.text}")
                res = response.json()
                print(f"Response: {res['message']}")
                scores = map(lambda x: x >=0.9, list(res['scores']))
                if any(scores):
                    print(f"File {file_name} is similar to existing files.")
                    return JsonResponse({"error": "File is similar to existing files."}, status=400)

            if not processed_content:
                continue

            allcontent.append(f"\n--- File: {file_name} ({file_type}) ---\n{processed_content}")

            inappropriate = check_for_inappropriate_content(processed_content, content_entry.title)
            if inappropriate['appropriate'] == "False":
                content_entry.status = "REJECTED"
                content_entry.save()
                return JsonResponse({"error": "Inappropriate content detected.", 'response': inappropriate}, status=400)
            if inappropriate['topic'] == "False":
                content_entry.status = "REJECTED"
                content_entry.save()
                return JsonResponse({"error": "Invalid cultural topic detected.", 'response': inappropriate}, status=400)

            try:
                detected_language = detect(processed_content)
            except LangDetectException:
                detected_language = "unknown"

            print(f"Detected language: {detected_language}")

            UploadedFile.objects.create(
                content=content_entry,
                file_name=file_name,
                file_type=file_type,
                processed_content=processed_content,
                language=detected_language 
            )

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
                print("Single content similarity score: ", score)
                print("Reason: ", resp['reason'])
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
                print("Multiple content similarity score: ", score)
                print("Reason: ", resp['reason'])
            except json.JSONDecodeError as e:
                return JsonResponse({"error": f"JSON decode error: {str(e)}"}, status=500)


        if score < 0.5:
            content_entry.status = "REJECTED"
            content_entry.save()
            return JsonResponse({"error": "File(s) are not closely related or not related to title and selected categories."}, status=400)
        
        content_entry.status = "APPROVED"
        content_entry.save()
        return JsonResponse({"message": "Files processed successfully."}, status=200)

    except Exception as e:
        print(f"Error processing files: {str(e)}")

        return JsonResponse({"error": str(e)}, status=500)

def generate_combined_explanation(request, content_id):
    """Generate a combined explanation for a cultural content."""
    if request.method != "GET":
        return JsonResponse({"error": "Invalid request method."}, status=405)
    user_age = int(request.user.age or 18)
    content_entry = LibraryObject.objects.get(uniqueID=content_id)
    if Summary.objects.filter(content=content_entry, age=user_age).exists():
        summary = Summary.objects.get(content=content_entry, age=user_age)
        return JsonResponse({'Summary': summary.summary, 'Significance': summary.significance, 'Fact': summary.facts}, status=200)

    files = content_entry.files.all()

    combined_content = ""

    for file in files:
        combined_content += f"\n--- File: {file.file_name} ({file.file_type}) ---\n"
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
        print(previous_messages)

        content_entry = LibraryObject.objects.get(uniqueID=content_id)
        cultural_context = content_entry.description + ". "
        
        matched_files = []
        for artefact_file in UploadedFile.objects.filter(content=content_entry):
            if artefact_file.file_name.lower() in user_message.lower():
                matched_files.append(artefact_file)

        if matched_files != []:
            for file in matched_files:
                cultural_context += (
                    f"The file '{file.file_name}' contains the following details: {file.processed_content}. "
                )
        else:
            keywords = ['inscription', 'document', 'chapter', 'detail', 'text']
            if any(keyword in user_message.lower() for keyword in keywords):
                answer = "I'm sorry, I couldn't find any relevant details in the provided files."
                Message.objects.create(conversation=conversation, message=user_message, ai_response=answer)
                return JsonResponse({'response': answer})
                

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