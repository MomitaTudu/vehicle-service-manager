document.addEventListener('DOMContentLoaded', () => {
  const widget = document.getElementById('service-chat');
  if (!widget) return;

  const panel = document.getElementById('service-chat-panel');
  const launcher = widget.querySelector('.service-chat-launcher');
  const closeButton = widget.querySelector('.service-chat-close');
  const form = document.getElementById('service-chat-form');
  const input = document.getElementById('service-chat-input');
  const messages = document.getElementById('service-chat-messages');
  const sendButton = form.querySelector('button[type="submit"]');
  const csrfToken = form.querySelector('[name="csrfmiddlewaretoken"]').value;

  function setOpen(open) {
    panel.hidden = !open;
    launcher.setAttribute('aria-expanded', String(open));
    if (open) input.focus();
    else launcher.focus();
  }

  function addMessage(text, sender, link) {
    const message = document.createElement('div');
    message.className = `service-chat-message ${sender}`;
    message.textContent = text;

    if (link) {
      const anchor = document.createElement('a');
      anchor.href = link.url;
      anchor.textContent = link.label;
      message.append(document.createElement('br'), anchor);
    }

    messages.appendChild(message);
    messages.scrollTop = messages.scrollHeight;
    return message;
  }

  launcher.addEventListener('click', () => setOpen(panel.hidden));
  closeButton.addEventListener('click', () => setOpen(false));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !panel.hidden) setOpen(false);
  });

  widget.querySelectorAll('[data-chat-prompt]').forEach(button => {
    button.addEventListener('click', () => {
      input.value = button.dataset.chatPrompt;
      form.requestSubmit();
    });
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    addMessage(message, 'user');
    input.value = '';
    input.disabled = true;
    sendButton.disabled = true;
    const typingMessage = addMessage('Checking the service information...', 'assistant');

    try {
      const response = await fetch(widget.dataset.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken,
        },
        body: JSON.stringify({ message }),
      });
      const data = await response.json();
      typingMessage.remove();
      if (!response.ok) {
        addMessage(data.error || 'I could not process that message. Please try again.', 'assistant');
      } else {
        addMessage(data.reply, 'assistant', data.link);
      }
    } catch (error) {
      typingMessage.remove();
      addMessage('I could not connect right now. Please try again in a moment.', 'assistant');
    } finally {
      input.disabled = false;
      sendButton.disabled = false;
      input.focus();
    }
  });
});
