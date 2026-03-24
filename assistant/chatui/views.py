import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

# We need to import the `chat` function from the core `chatbot.py` script.
import sys
import os

# Ensure the root project directory allows us to import `chatbot`
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import chatbot

def index(request):
    """Render the main chat dashboard interface."""
    return render(request, 'chatui/index.html')

@csrf_exempt
def chat_api(request):
    """API endpoint to receive chat messages and return bot replies."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            query = data.get('query', '')
            if not query:
                return JsonResponse({'error': 'Empty query provided.'}, status=400)
            
            # Using the Chatbot Script Logic
            response_json_str = chatbot.chat(query)
            
            # Parse the returned JSON so it can be passed natively via JsonResponse
            response_data = json.loads(response_json_str)
            return JsonResponse(response_data)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Invalid request method.'}, status=405)
