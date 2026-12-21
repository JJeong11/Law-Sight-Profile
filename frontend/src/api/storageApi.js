const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

function authHeaders() {
  const token = localStorage.getItem('token');
  return token ? { 'Authorization': `Bearer ${token}` } : {};
}

export async function getAnalysisResultList({ limit = 20, offset = 0 } = {}) {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/analysis/results/list?limit=${limit}&offset=${offset}`,
    { headers: authHeaders() },
  );

  if (!res.ok) {
    throw new Error(`analysis result list failed: ${res.status}`);
  }

  return res.json();
}

export async function getAnalysisResult(resultId) {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/analysis/results/${resultId}`,
    { headers: authHeaders() },
  );

  if (res.status === 404) {
    throw new Error('NOT_FOUND');
  }
  if (!res.ok) {
    throw new Error(`analysis result detail failed: ${res.status}`);
  }

  return res.json();
}

export async function deleteAnalysisResult(resultId) {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/analysis/results/${resultId}`,
    {
      method: 'DELETE',
      headers: authHeaders(),
    },
  );

  if (!res.ok) {
    throw new Error(`analysis result delete failed: ${res.status}`);
  }
}

export async function exportAnalysisResult(resultId) {
  const res = await fetch(
    `${API_BASE_URL}/api/v1/analysis/results/${resultId}/export`,
    { headers: authHeaders() },
  );

  if (!res.ok) {
    throw new Error(`analysis result export failed: ${res.status}`);
  }

  const disposition = res.headers.get('Content-Disposition') ?? '';
  const filenameMatch = disposition.match(/filename="?([^"]+)"?/);
  const contentType = res.headers.get('Content-Type') ?? '';
  const extension = contentType.includes('pdf') ? 'pdf' : 'json';
  const filename = filenameMatch ? filenameMatch[1] : `irac_report_${resultId}.${extension}`;

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
