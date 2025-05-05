

async function sendMessage() {
  const chatBox = document.getElementById('chat-box');
  const chatLog = document.getElementById('chat-log');
  const responseDiv = document.createElement('div');
  responseDiv.className = 'chatbotMessage';
  responseDiv.innerHTML = 'CulturalBot: Loading...';
  let userInput = document.getElementById('user-input').value
  chatLog.innerHTML += `<div class="userMessage">You: ${userInput}</div>`;
  chatBox.scrollTop = chatBox.scrollHeight;
  chatLog.appendChild(responseDiv);
  chatBox.scrollTop = chatBox.scrollHeight;
  userInput = userInput.toLowerCase();
  document.getElementById('user-input').value = ''; 
  const response = await generateResponse(userInput);
  responseDiv.innerHTML = `CulturalBot: ${response}`;
  chatBox.scrollTop = chatBox.scrollHeight;
}

async function generateResponse(userInput) {    
  const response = await fetch(`/ai-access/chatbot?user_input=${userInput}`);
  const data = await response.json();
  return data.response;
}
  
function toggleChat() {
  const popup = document.getElementById('chatbot-popup');
  const toggleButton = document.getElementById('chatbot-button');
  
  if (popup.style.display === "none" || popup.style.display === "") {
    const chatBox = document.getElementById('chat-box');
    popup.style.display = "flex";
    chatBox.scrollTop = chatBox.scrollHeight;
    toggleButton.style.display = "none";
  } else {
    popup.style.display = "none";
    toggleButton.style.display = "block"; 
    console.log(toggleButton.style.display);
  }
}
  

document.addEventListener('DOMContentLoaded', function() {
  const chatBox = document.getElementById('chat-box');
  const chatLog = document.getElementById('chat-log');
  console.log('DOM content loaded');
  document.getElementById("chatbot-popup").addEventListener("keypress", function(event) {
    if (event.key === "Enter") {
        if (document.getElementById("user-input").value === "") {
            return;
        }
        if (document.getElementById("chatbot-popup").style.display == "none") {
            return;
        }
        console.log("Enter key pressed");
        event.preventDefault();
        document.querySelector("button[onclick='sendMessage()']").click();
    }
  });
  fetch("/library/conversations/all/")
      .then(response => {
        if (!response.ok) {
            if (response.status === 401) {
                console.log("Unauthorized access. Please log in.");
                window.location.href = "/login/";
                return;
            }
        }
        return response.json()
      })
      .then(data => {
          data = data.messages;
          console.log(data);
          for (let i = 0; i < data.length; i++) {
              const message = document.createElement("div");
              message.className = "userMessage";
              message.innerHTML = "You: " + data[i].message;
              chatLog.appendChild(message);
              const reply = document.createElement("div");
              reply.className = "chatbotMessage";
              reply.innerHTML = "CulturalBot: " + data[i].ai_response;
              chatLog.appendChild(reply);
          }
      });
});

