const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export async function askGlossary(question, history = []) {
  const res = await fetch(`${API_BASE_URL}/api/v1/glossary/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question, history }),
  });

  if (!res.ok) {
    throw new Error(`glossary ask failed: ${res.status}`);
  }

  return res.json();
}
