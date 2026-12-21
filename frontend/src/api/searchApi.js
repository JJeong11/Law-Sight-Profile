const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export async function searchCases(query, topK = 10, filters = null) {
  const body = { query, top_k: topK };

  if (filters) {
    body.filters = {
      court_type: filters.court_type || null,
      year_range: filters.year_range || null,
      case_type:  filters.case_type  || null,
    };
  }

  const res = await fetch(`${API_BASE_URL}/api/v1/search/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

  if (!res.ok) {
    throw new Error(`검색 요청 실패: ${res.status}`);
  }

  return res.json();
}
