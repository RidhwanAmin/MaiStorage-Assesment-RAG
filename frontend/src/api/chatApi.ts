import { ChatRequest, ChatResponse } from '../types/chat';

// Use environment variable if set, otherwise default to relative path
// This allows flexibility for different deployment scenarios
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

export async function sendChatMessage(request: ChatRequest): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    // Read response as text first, then try to parse as JSON
    const text = await response.text();
    let errorMessage = 'Failed to send message';

    try {
      const error = JSON.parse(text);
      errorMessage = error.detail || error.message || errorMessage;
    } catch (e) {
      // Response is not JSON, use the text content
      errorMessage = text || `Server error (${response.status})`;
    }
    throw new Error(errorMessage);
  }

  return response.json();
}

export async function getConfig(): Promise<any> {
  const response = await fetch(`${API_BASE_URL}/config`);

  if (!response.ok) {
    throw new Error('Failed to fetch config');
  }

  return response.json();
}
