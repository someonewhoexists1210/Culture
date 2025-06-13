from typing import Optional
from pydantic import BaseModel
import os
from .models import *
from openai import OpenAI
import base64
from PIL import Image
import imagehash

max_width, max_height = 1920, 1080

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")
    
def image_similarity(uploaded_image, db_images):
    uploaded_hash = imagehash.phash(Image.open(uploaded_image))
    scores = []
    for f in db_images:
        db_hash = imagehash.phash(Image.open(f.path))
        diff = uploaded_hash - db_hash
        scores.append((f.id, 1 - diff / 64))
    return scores

def compare_uploaded_file(file, id):
    try:
        db_files = LibraryObject.objects.filter(thumbnail__isnull=False).exclude(uniqueID=id).distinct().values_list('thumbnail', flat=True)
        results = image_similarity(file, db_files)

        # Sort results by similarity score descending
        sorted_results = sorted(results, key=lambda x: x[1], reverse=True)
        return {'scores': sorted_results[:5], 'error': None}
    except Exception as e:
        return {'error': str(e)}

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

def check_for_inappropriate_content(image, image_ext, description, topic=''):
    """Check for inappropriate content."""

    class Response(BaseModel):
        appropriate: bool
        appropriate_explanation: Optional[str]
        valid_topic: bool
        valid_topic_explanation: Optional[str]

    prompt = f"""
    Review the image and description for cultural preservation content.
    - Is the content appropriate?. Check if it is appropriate for a cultural preservation content library.
    - If no, tell why it's inappropriate.
    - If yes, check if it is a valid cultural topic and if the topic is related to the content.

    """
    try:
        response = client.responses.parse(
            model="gpt-4.1-nano",
            input=[
                {"role": "system", "content": [
                    {'type': 'input_text', 'text': prompt}
                ]},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_image",
                            "image_url": f"data:image/{image_ext};base64,{image}",
                            "detail": "low"
                        }
                    ]
                },
                {"role": "user", "content": [
                    {'type': 'input_text', 'text': "Description: " + description}
                ]},
                {"role": "user", "content": [
                    {'type': 'input_text', 'text': "Topic: " + topic}
                ]}
            ],
            text_format=Response,
        )
        response_content = response.output_parsed
        return response_content
    except Exception as e:
        raise RuntimeError(f"Error checking content: {str(e)}")

def process_uploaded_files(content_id):
    """Process all files in a provided folder."""
    content_entry = LibraryObject.objects.get(uniqueID=content_id)
    thumbnail = content_entry.thumbnail
    ext = thumbnail.name.split('.')[-1].lower()
    if ext not in ['jpg', 'jpeg', 'png', 'webp']:
        content_entry.status = "REJECTED"
        content_entry.rejected_reason = "Invalid thumbnail format. Only JPG, PNG, or WEBP images are allowed."
        content_entry.save()
    
    description = content_entry.description
    try:      
        similarity_score = compare_uploaded_file(thumbnail)
        if similarity_score < 0.5:
            content_entry.status = "REJECTED"
            content_entry.rejected_reason = "File(s) are not closely related or not related to title and selected categories."
            content_entry.save()
        inappropriate = check_for_inappropriate_content(encode_image(thumbnail.path), ext, description, content_entry.title)
        if inappropriate['appropriate'] == "False":
            content_entry.status = "REJECTED"
            content_entry.rejected_reason = inappropriate['appropriate_explanation'] or "Inappropriate content detected."
            content_entry.save()
        if inappropriate['topic'] == "False":
            content_entry.status = "REJECTED"
            content_entry.rejected_reason = inappropriate['topic_explanation'] or "Invalid cultural topic detected."
            content_entry.save()

        content_entry.status = "APPROVED"
        content_entry.save()

    except Exception as e:
        if isinstance(e, ConnectionError):
            raise RuntimeError("Connection error. Please try again later.")
        raise RuntimeError(str(e))

def get_age_range(age):
    if age <= 6:
        margin = 1
    elif age <= 12:
        margin = 2
    elif age <= 17:
        margin = 3
    elif age <= 25:
        margin = 4
    elif age <= 39:
        margin = 5
    elif age <= 59:
        margin = 7
    else:
        margin = 9

    return age - margin, age + margin

def generate_combined_explanation(content_id, age):
    """Generate a combined explanation for a cultural content."""
    user_age = age
    content_entry = LibraryObject.objects.get(uniqueID=content_id)
    min_age, max_age = get_age_range(user_age)
    if Summary.objects.filter(content=content_entry, age__gte=min_age, age__lte=max_age).exists():
        summary = Summary.objects.filter(content=content_entry, age__gte=min_age, age__lte=max_age).first()
        return {"Summary": summary.summary}
    
    metadata_present = Metadata.objects.filter(content=content_entry).exists()

    class Response(BaseModel):
        class Metadatac(BaseModel):
            timeToExplore: int
            type: str
            origin: str
            period: str
            practitioners: str
            occasions: str
            significance: str

        Summary: str
        Metadata: Optional[Metadatac] = None

        class Config:
            extra = "forbid"

    if metadata_present:
        prompt = f"""
        Based on the user's age, generate a simplified cultural summary of around 250 words. Dont include metadata.:

        Content title and Content: 
        Age: {user_age}
        Title: '{content_entry.title}'
        Description: {content_entry.description}

        """
    else:
        prompt = f"""
        Based on the user's age, generate a simplified cultural explanation of around 250 words:
        The metadata fields should be answered in 2 or 3 words each.
        Content title and Content: 
        Age: {user_age}
        Title: '{content_entry.title}'
        Description: {content_entry.description}
        """
    try:
        response = client.responses.parse(
            model="gpt-4.1-nano",
            input=[
                {
                    "role": "system", 
                    "content": "You are an assistant generating cultural explanations."
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {
                            "type": "input_image",
                            "image_url": f"data:image/{content_entry.thumbnail.name.split('.')[-1].lower()};base64,{encode_image(content_entry.thumbnail.path)}",
                            "detail": "low"
                        }
                    ]
                },
            ],
            text_format=Response
        )
        explanation = response.output_parsed

        Summary.objects.create(
            content=content_entry,
            age=user_age,
            summary=explanation.Summary
        )

        if not metadata_present:
            Metadata.objects.create(
                content=content_entry,
                timeToExplore=explanation.Metadata.timeToExplore,
                type=explanation.Metadata.type,
                origin=explanation.Metadata.origin,
                period=explanation.Metadata.period,
                practitioners=explanation.Metadata.practitioners,
                occasions=explanation.Metadata.occasions,
                significance=explanation.Metadata.significance
            )
        return explanation.model_dump()
    except Exception as e:
        raise RuntimeError(str(e))    
    
def conversation(content_id, user_message, user):
    try:
        conversation, _ = Conversation.objects.get_or_create(content_id=content_id, user=user)
    except Exception:
        return Message(), AIResponse(), {'error': 'Invalid conversation.'}

    # Get last 5 user and AI messages for context
    previous_messages = list(
        Message.objects.filter(conversation=conversation).order_by('-timestamp')[:5].values_list('message', flat=True)
    )
    previous_ai = list(
        AIResponse.objects.filter(conversation=conversation).order_by('-timestamp')[:5].values_list('response', flat=True)
    )
    previous_context = []
    for m, a in zip(previous_messages, previous_ai):
        previous_context.append({"user": m, "ai": a})

    # Fetch the object and its details
    try:
        content_entry = LibraryObject.objects.get(uniqueID=content_id)
    except LibraryObject.DoesNotExist:
        return Message(), AIResponse(), {'error': 'Artefact not found.'}

    # Gather all relevant details for context
    context_parts = [
        f"Title: {content_entry.title}",
        f"Thumbnail: {encode_image(content_entry.thumbnail.path)}",
        f"Description: {content_entry.description}",
        f"Category: {content_entry.category}",
        f"Region: {content_entry.region}",
    ]
    # Add metadata if available
    metadata = Metadata.objects.filter(content=content_entry).first()
    if metadata:
        context_parts.append(
            f"Metadata: type={metadata.type}, origin={metadata.origin}, period={metadata.period}, "
            f"practitioners={metadata.practitioners}, occasions={metadata.occasions}, significance={metadata.significance}, "
            f"timeToExplore={metadata.timeToExplore} min"
        )
    # Add summary if available
    summary = Summary.objects.filter(content=content_entry).order_by('-id').first()
    if summary:
        context_parts.append(f"Summary: {summary.summary}")


    # Compose the prompt for the AI
    prompt = (
        "You are a cultural artefact expert. Use the following artefact details to answer the user's question as accurately and concisely as possible (max 100 words). "
        "If the answer is not in the context, say so. Link to previous messages if relevant.\n\n"
        f"Artefact Details:\n" +
        "\n".join(context_parts) +
        "\n\nPrevious conversation:\n" +
        "\n".join([f"User: {c['user']}\nAI: {c['ai']}" for c in previous_context]) +
        f"\n\nUser: {user_message}\nAI:"
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        answer = {'message': response.choices[0].message.content}
    except Exception:
        answer = {'error': "Sorry, I encountered an error. Please try again later."}

    me = Message(conversation=conversation, message=user_message)
    if 'error' in answer:
        an = AIResponse(conversation=conversation, response=answer['error'])
    else:
        an = AIResponse(conversation=conversation, response=answer['message'])

    return me, an, answer

def conversation_general(question, user):
        if Conversation.objects.filter(user=user, content=None).exists():
            conversation = Conversation.objects.get(user=user, content=None)
        else:
            conversation = Conversation.objects.create(user=user, content=None)
        
        previous_messages = list(Message.objects.filter(conversation=conversation).order_by('-timestamp')[:5].values('message'))
        previous_messages.append(list(AIResponse.objects.filter(conversation=conversation).order_by('-timestamp')[:5].values('response')))
        prompt = (
            "You are a chatbot for a cultural artefact library. "
            "Below I have given you a overview of the website and the titles of some of the most popular artefacts. "
            "You are to answer the user's question based on the context given, by giving navigation help or suggesting artefacts. "
            "Make sure you answer the question as briefly as possible and link back to previous messages when relevant. \n\n"
            "If you can't find the answer or don't understand the question, you can say so. \n\n"
            "Overview of the website: The website is a cultural artefact library that provides information on various artefacts. "
            "The website has a search feature that allows users to search for artefacts by title, region or by title "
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
            answer = {'message': response.choices[0].message.content}
        except Exception as e:
            answer = {"error", "Sorry, I encountered an error. Please try again later."}

        me = Message(conversation=conversation, message=question)
        if 'error' in answer:
            an = AIResponse(conversation=conversation, response=answer['error'])
        else:
            an = AIResponse(conversation=conversation, response=answer['message'])
        return me, an, answer
