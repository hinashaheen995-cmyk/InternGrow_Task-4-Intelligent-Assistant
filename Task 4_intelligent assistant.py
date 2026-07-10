import http.server
import socketserver
import json
import requests
from bs4 import BeautifulSoup
import threading
import webbrowser
import re

# --- 1. BOT LOGIC & WEB SCRAPING ---
RULES = {
    "hello": "Hello! I am your Intelligent Rule-Based Assistant.",
    "hi": "Hi there! How can I help you today?",
    "how are you": "I am a local Python bot, running perfectly!",
    "who created you": "I was created as an InternGrow Python Task.",
    "thank you": "You're very welcome! I'm always here to help you out.",
    "thanks": "Happy to help! Let me know if you need anything else.",
    "bye": "Goodbye! Have a great day!"
}

def clean_query_for_wikipedia(query):
    # Extract the main topic by removing common question words
    query = query.lower().replace("?", "").strip()
    prefixes = ["what is a ", "what is ", "who is ", "tell me about ", "explain ", "define ", "what are "]
    
    for prefix in prefixes:
        if query.startswith(prefix):
            query = query[len(prefix):].strip()
            break
    return query

def scrape_wikipedia(raw_query):
    search_term = clean_query_for_wikipedia(raw_query)
    # Wikipedia URLs are case-sensitive. Title casing helps hit the right page.
    formatted_query = search_term.title().replace(' ', '_')
    print(f"-> Backend: Scraping Wikipedia for '{formatted_query}'")
    
    try:
        url = f"https://en.wikipedia.org/wiki/{formatted_query}"
        # A full User-Agent string is crucial so Wikipedia doesn't block the request as a bot
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Follow redirects is True by default in requests, which helps with variations like "Python Programming"
        res = requests.get(url, headers=headers)
        
        if res.status_code == 200:
            soup = BeautifulSoup(res.text, 'html.parser')
            # Look inside the main content text to avoid sidebar and footer paragraphs
            content = soup.find(id='mw-content-text')
            
            if content:
                # Find all paragraphs
                paragraphs = content.find_all('p')
                
                for p in paragraphs:
                    text = p.get_text().strip()
                    # A valid summary is usually > 80 chars and not a disambiguation page notice
                    if len(text) > 80 and "may refer to" not in text.lower():
                        # Clean up Wikipedia citation brackets like [1], [2] for a professional UI
                        clean_text = re.sub(r'\[\d+\]', '', text)
                        return clean_text, True
                        
        return f"I couldn't find a summary on Wikipedia for '{search_term}'. Try being more specific (e.g., 'Python programming').", False
    except Exception as e:
        return "Network error: I couldn't reach Wikipedia right now.", False

def get_bot_response(user_text):
    clean_text = user_text.lower().strip()
    
    # 1. Process basic pre-mapped responses
    for key in RULES:
        if key in clean_text:
            return RULES[key], False
            
    # 2. Upgrade Feature: Fallback to real-time Wikipedia scraping
    return scrape_wikipedia(user_text)


# --- 2. LOCAL SERVER & API BRIDGE ---
class ChatHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        # Serve the Professional UI
        if self.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_UI.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        # Handle chat messages from the frontend
        if self.path == '/api/chat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))
            
            user_message = data.get('message', '')
            bot_reply, is_wiki = get_bot_response(user_message)
            
            response_data = {
                "reply": bot_reply,
                "is_wiki": is_wiki
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response_data).encode('utf-8'))

class ReuseAddrServer(socketserver.TCPServer):
    allow_reuse_address = True


# --- 3. PROFESSIONAL DYNAMIC UI ---
HTML_UI = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Intelligent Assistant</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #121212; }
        .floating-card { box-shadow: 0 15px 40px -5px rgba(0,0,0,0.6); }
        
        /* Custom scrollbar for sleek look */
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #374151; border-radius: 10px; }
        ::-webkit-scrollbar-thumb:hover { background: #4b5563; }
        
        .chat-bubble { animation: fadeIn 0.3s ease-in-out forwards; opacity: 0; transform: translateY(10px); }
        @keyframes fadeIn { to { opacity: 1; transform: translateY(0); } }
    </style>
</head>
<body class="min-h-screen flex items-center justify-center p-6">
    <div class="floating-card bg-[#1a1a1a] rounded-2xl p-6 border border-[#2a2a2a] w-full max-w-lg">
        
        <h2 class="text-xl font-bold mb-6 text-white flex items-center tracking-wide">
            <span class="w-2.5 h-2.5 bg-teal-400 rounded-full mr-3 shadow-[0_0_8px_#2dd4bf]"></span> 
            Intelligent Assistant
        </h2>
        
        <div id="chat-box" class="bg-[#141414] rounded-xl p-5 w-full flex flex-col space-y-5 overflow-y-auto mb-5 border border-[#2a2a2a]" style="height: 420px; min-height: 420px; max-height: 420px;">
            <div class="flex justify-start chat-bubble" style="animation-delay: 0.1s">
                <div class="bg-[#1e2329] border border-[#2a303c] text-gray-200 text-[15px] px-5 py-4 rounded-2xl rounded-tl-sm max-w-[85%] shadow-sm leading-relaxed">
                    Hello! I am your Intelligent Rule-Based Assistant.
                </div>
            </div>
        </div>
        
        <div class="flex items-center space-x-3">
            <input type="text" id="user-input" class="flex-1 bg-[#141414] rounded-full py-3.5 px-6 text-gray-200 text-[15px] border border-[#2a2a2a] focus:outline-none focus:border-indigo-500 transition-colors shadow-inner" placeholder="Type a message..." autocomplete="off">
            <button id="send-btn" class="bg-indigo-600 text-white px-7 py-3.5 rounded-full text-[15px] font-bold hover:bg-indigo-500 transition-colors shadow-lg active:scale-95 transform duration-150">Done</button>
        </div>
        
    </div>

    <script>
        const chatBox = document.getElementById('chat-box');
        const userInput = document.getElementById('user-input');
        const sendBtn = document.getElementById('send-btn');

        function scrollToBottom() {
            chatBox.scrollTo({ top: chatBox.scrollHeight, behavior: 'smooth' });
        }

        function appendUserMessage(text) {
            const html = `
            <div class="flex justify-end chat-bubble">
                <div class="bg-indigo-600 text-white text-[15px] px-5 py-3.5 rounded-2xl rounded-tr-sm max-w-[85%] shadow-md leading-relaxed">
                    ${text}
                </div>
            </div>`;
            chatBox.insertAdjacentHTML('beforeend', html);
            scrollToBottom();
        }

        function appendBotMessage(text, isWiki) {
            // Styling for the Wikipedia Badge
            let wikiBadge = isWiki ? `<span class="text-[9px] uppercase tracking-wider text-teal-400 absolute -top-3 left-0 bg-[#141414] px-2 py-0.5 rounded-sm border border-[#2a303c]">Wikipedia Scrape</span>` : '';
            let marginTop = isWiki ? 'mt-3' : '';
            
            const html = `
            <div class="flex justify-start chat-bubble ${marginTop}">
                <div class="bg-[#1e2329] border border-[#2a303c] text-gray-200 text-[15px] px-5 py-4 rounded-2xl rounded-tl-sm max-w-[85%] relative shadow-sm leading-relaxed">
                    ${wikiBadge}
                    ${text}
                </div>
            </div>`;
            chatBox.insertAdjacentHTML('beforeend', html);
            scrollToBottom();
        }

        async function sendMessage() {
            const text = userInput.value.trim();
            if (!text) return;

            appendUserMessage(text);
            userInput.value = '';
            userInput.focus();
            
            // Temporary Typing Indicator
            const typingId = "typing-" + Date.now();
            const typingHtml = `
            <div id="${typingId}" class="flex justify-start chat-bubble">
                <div class="bg-[#1e2329] border border-[#2a303c] text-gray-400 text-xs px-4 py-3 rounded-2xl rounded-tl-sm flex items-center space-x-1">
                    <span class="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce"></span>
                    <span class="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce" style="animation-delay: 0.1s"></span>
                    <span class="w-1.5 h-1.5 bg-gray-500 rounded-full animate-bounce" style="animation-delay: 0.2s"></span>
                </div>
            </div>`;
            chatBox.insertAdjacentHTML('beforeend', typingHtml);
            scrollToBottom();

            try {
                // Bridge to Python Backend
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: text })
                });
                
                const data = await response.json();
                
                // Remove indicator and display response
                document.getElementById(typingId).remove();
                appendBotMessage(data.reply, data.is_wiki);
                
            } catch (error) {
                document.getElementById(typingId).remove();
                appendBotMessage("Connection error. Ensure the Python server is running.", false);
            }
        }

        sendBtn.addEventListener('click', sendMessage);
        userInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') sendMessage();
        });
    </script>
</body>
</html>
"""

# --- 4. SERVER EXECUTION ---
PORT = 8085

def start_server():
    with ReuseAddrServer(("", PORT), ChatHandler) as httpd:
        print(f"✅ Professional Assistant Backend running at http://localhost:{PORT}")
        httpd.serve_forever()

if __name__ == "__main__":
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # Auto-launch frontend
    webbrowser.open(f'http://localhost:{PORT}')
    
    print("Dashboard launched. Press Ctrl+C in terminal to shut down.")
    try:
        while True:
            pass
    except KeyboardInterrupt:
        print("\nShutting down server...")