# Customer Service Agent Flask Integration

This project integrates your Google ADK customer service agent with Flask, providing both REST API and WebSocket endpoints for real-time chat functionality.

## Features

- 🚀 **REST API**: Simple HTTP endpoints for chat integration
- 🔌 **WebSocket Support**: Real-time bidirectional communication
- 💬 **Session Management**: Persistent conversation state
- 🎨 **Modern Web UI**: Beautiful responsive chat interface
- 📱 **Mobile Friendly**: Works on desktop and mobile devices
- 🔄 **Real-time Typing Indicators**: Live feedback during agent responses
- 📝 **Chat History**: Persistent conversation history per session
- ⚡ **Async Processing**: Non-blocking agent execution
- 🛡️ **Error Handling**: Comprehensive error handling and logging

## Installation

**GOOGLE API KEY**
  Generate api key from [Google AI Studio](https://aistudio.google.com/apikey) and replace the **GOOGLE_API_KEY** in .e.v files in
  - root
  - customer_support

**GOOGLE ADK EXAMPLE**
  - [Customer support agent](https://github.com/google/adk-samples/tree/main/python/agents/customer-service)
  - [Google ADK Builtin tools](https://google.github.io/adk-docs/tools/built-in-tools/#vertex-ai-search)

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Verify Google ADK Setup**
   Make sure your Google ADK agent is properly configured and working in terminal mode.

## Usage

### 1. Starting the Server

**Using the startup script (recommended):**
```bash
python run_server.py --debug
```

**Or directly:**
```bash
python app.py
```

**Server Options:**
```bash
python run_server.py --help
python run_server.py --host 0.0.0.0 --port 8080 --debug
```

### 2. Accessing the Chat Interface

Open your browser and navigate to:
- **Chat Interface**: http://localhost:5000/
- **Health Check**: http://localhost:5000/api/health

### 3. Using the REST API

**Send a message:**
```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, I need help with my order"}'
```

**Get chat history:**
```bash
curl http://localhost:5000/api/sessions/{session_id}/history
```

### 4. API Client Example

Run the example API client:
```bash
python api_client_example.py
```

This provides an interactive command-line interface to test the API.

## API Endpoints

### REST API

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Chat web interface |
| `GET` | `/api/health` | Health check |
| `POST` | `/api/chat` | Send message to agent |
| `GET` | `/api/sessions/{id}/history` | Get chat history |
| `DELETE` | `/api/sessions/{id}` | Delete session |

### WebSocket Events

| Event | Direction | Description |
|-------|-----------|-------------|
| `connect` | Client → Server | Client connection |
| `join_session` | Client → Server | Join chat session |
| `send_message` | Client → Server | Send chat message |
| `message_received` | Server → Client | New message in chat |
| `agent_typing` | Server → Client | Agent is typing |
| `agent_stopped_typing` | Server → Client | Agent finished typing |
| `error` | Server → Client | Error occurred |

## Request/Response Examples

### REST API

**Send Message Request:**
```json
{
  "message": "I need help with my order",
  "session_id": "session_123" // optional
}
```

**Send Message Response:**
```json
{
  "response": "I'd be happy to help you with your order. Could you please provide your order number?",
  "session_id": "session_123",
  "timestamp": "2025-01-08T10:30:00.000Z"
}
```

**Chat History Response:**
```json
{
  "session_id": "session_123",
  "history": [
    {
      "role": "user",
      "content": "I need help with my order",
      "timestamp": "2025-01-08T10:30:00.000Z"
    },
    {
      "role": "assistant", 
      "content": "I'd be happy to help...",
      "timestamp": "2025-01-08T10:30:05.000Z"
    }
  ],
  "created_at": "2025-01-08T10:30:00.000Z",
  "last_activity": "2025-01-08T10:30:05.000Z"
}
```

### WebSocket

**Send Message Event:**
```json
{
  "message": "Hello!",
  "session_id": "session_123"
}
```

**Message Received Event:**
```json
{
  "role": "assistant",
  "content": "Hello! How can I help you today?",
  "timestamp": "2025-01-08T10:30:00.000Z"
}
```

## Integration Examples

### JavaScript Fetch API
```javascript
async function sendMessage(message, sessionId) {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId })
  });
  return await response.json();
}
```

### Python Requests
```python
import requests

response = requests.post('http://localhost:5000/api/chat', json={
    'message': 'Hello!',
    'session_id': 'my_session'
})
data = response.json()
print(data['response'])
```

### WebSocket Client (JavaScript)
```javascript
const socket = io();
socket.emit('send_message', {
  message: 'Hello!',
  session_id: 'my_session'
});

socket.on('message_received', (data) => {
  console.log(`${data.role}: ${data.content}`);
});
```

## Configuration

### Environment Variables

The agent uses the same configuration as your existing setup:
- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_CLOUD_LOCATION` 
- `GOOGLE_GENAI_USE_VERTEXAI`
- `GOOGLE_API_KEY`

### Flask Configuration

You can modify `app.py` to customize:
- Session timeout
- Thread pool size
- Logging configuration
- CORS settings

## Deployment

### Production Deployment

For production, use a proper WSGI server:

```bash
pip install gunicorn eventlet
gunicorn --worker-class eventlet -w 1 --bind 0.0.0.0:5000 app:app
```

### Docker Deployment

Create a `Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "--worker-class", "eventlet", "-w", "1", "--bind", "0.0.0.0:5000", "app:app"]
```

## Troubleshooting

### Common Issues

1. **Import Error for Google ADK**
   - Ensure Google ADK is properly installed
   - Check if your agent module is in the Python path

2. **WebSocket Connection Failed**
   - Check firewall settings
   - Verify the port is not in use
   - Try using different port with `--port` option

3. **Agent Response Timeout**
   - Check Google ADK configuration
   - Verify API credentials
   - Check network connectivity

### Debugging

Enable debug mode:
```bash
python run_server.py --debug
```

Check logs:
```bash
tail -f agent_server.log
```

### Performance Tuning

For high-traffic scenarios:
- Increase thread pool size in `app.py`
- Use Redis for session storage
- Implement connection pooling
- Add response caching

## Security Considerations

- Change the default secret key in production
- Implement authentication for API endpoints
- Use HTTPS in production
- Validate and sanitize user inputs
- Implement rate limiting

## License

This integration follows the same license as your Google ADK agent.
