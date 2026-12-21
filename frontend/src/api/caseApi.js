const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export async function getPrecedentDetail(caseId, searchQuery) {
  const res = await fetch(`${API_BASE_URL}/api/v1/analysis/precedents/detail`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ case_id: caseId, search_query: searchQuery }),
  });

  if (res.status === 404) {
    throw new Error('NOT_FOUND');
  }
  if (!res.ok) {
    throw new Error(`precedent detail failed: ${res.status}`);
  }

  return res.json();
}

export async function getWinLossComparison(comparisonQuery) {
  const res = await fetch(`${API_BASE_URL}/api/v1/analysis/precedents/win-loss`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ comparison_query: comparisonQuery }),
  });

  if (!res.ok) {
    throw new Error(`win-loss comparison failed: ${res.status}`);
  }

  return res.json();
}

export async function getIracReport({
  comparisonQuery,
  topIssue,
  winPrecedent,
  lossPrecedent,
  winSimilarityPercent,
  lossSimilarityPercent,
}) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), 45000);

  let res;
  try {
    res = await fetch(`${API_BASE_URL}/api/v1/analysis/irac-report`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        comparison_query: comparisonQuery,
        top_issue: topIssue,
        win_precedent: winPrecedent,
        loss_precedent: lossPrecedent,
        win_similarity_percent: winSimilarityPercent,
        loss_similarity_percent: lossSimilarityPercent,
      }),
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new Error('TIMEOUT', { cause: err });
    }
    throw err;
  } finally {
    clearTimeout(timeoutId);
  }

  if (!res.ok) {
    throw new Error(`irac report failed: ${res.status}`);
  }

  return res.json();
}

export async function saveIracReport(payload) {
  const res = await fetch(`${API_BASE_URL}/api/v1/analysis/results/save`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });

  if (!res.ok) {
    throw new Error(`irac report save failed: ${res.status}`);
  }

  return res.json();
}
