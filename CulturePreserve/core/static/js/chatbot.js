async function sendMessage() {
    const chatLog = document.getElementById('chat-log');
    const responseDiv = document.createElement('div');

    responseDiv.innerHTML = 'CulturalBot: Loading...';
    let userInput = document.getElementById('user-input').value
    chatLog.innerHTML += `<div>You: ${userInput}</div>`;
    chatLog.appendChild(responseDiv);
    userInput = userInput.toLowerCase();
    document.getElementById('user-input').value = ''; 

    const response = await generateResponse(userInput);

    responseDiv.innerHTML = `CulturalBot: ${response}`;
    chatLog.scrollTop = chatLog.scrollHeight; 
  }

  async function generateResponse(userInput) {    
    const response = await fetch(`ai-access/chatbot?user_input=${userInput}`);
    const data = await response.json();
    return data.response;
  }
  
  function toggleChat() {
    const popup = document.getElementById('chatbot-popup');
    const toggleButton = document.getElementById('chatbot-toggle');
    
    if (popup.style.display === "none" || popup.style.display === "") {
      popup.style.display = "flex"; // Show the popup
      toggleButton.style.display = "none"; // Hide the toggle button when chatbot is open
    } else {
      popup.style.display = "none"; // Hide the popup
      toggleButton.style.display = "block"; // Show the toggle button
    }
  }
  