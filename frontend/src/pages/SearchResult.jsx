import { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GenerationProgress from '../components/GenerationProgress';
import GlossaryChatbot from '../components/GlossaryChatbot';
import { searchCases } from '../api/searchApi';
import './SearchResult.css';

const COURT_OPTIONS = ['대법원', '지방법원', '국세청'];
const YEAR_OPTIONS = ['2020-2024', '2015-2019', '2010-2014'];
const CASE_OPTIONS = ['민사', '형사', '행정'];

const SEARCH_STAGES = [
  '키워드 기반 판례 검색 중...',
  '의미 기반 유사 판례 검색 중...',
  '검색 결과 순위 계산 중...',
  '결과 정리 중...',
];

export default function SearchResult() {
  const location = useLocation();
  const navigate = useNavigate();
  const { query = '', court: initCourt = '대법원', year: initYear = '2020-2024', caseType: initCase = '민사' } = location.state || {};

  const [searchQuery, setSearchQuery] = useState(query);
  const [court, setCourt] = useState(initCourt);
  const [year, setYear] = useState(initYear);
  const [caseType, setCaseType] = useState(initCase);

  const [results, setResults] = useState([]);
  const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'error' | 'done'
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    if (!query.trim()) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setResults([]);
      setStatus('done');
      return;
    }

    let cancelled = false;
    setStatus('loading');

    searchCases(query, 10, {
      court_type: initCourt,
      year_range: initYear,
      case_type:  initCase,
    })
      .then((data) => {
        if (cancelled) return;
        setResults(data.results || []);
        setStatus('done');
      })
      .catch((err) => {
        if (cancelled) return;
        console.error('검색 요청 실패:', err);
        setErrorMessage('검색 서버에 연결할 수 없습니다.');
        setStatus('error');
      });

    return () => {
      cancelled = true;
    };
  }, [query]);

  const handleSearch = () => {
    if (!searchQuery.trim()) return;
    navigate('/result', { state: { query: searchQuery, court, year, caseType } });
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSearch();
  };

  return (
    <div className="result-page">
      <Navbar />

      <section className="result-hero">
        <h1 className="result-hero-title">판례를 검색하고, 전략을 수립하세요</h1>
        <p className="result-hero-subtitle">자연어로 사건 내용을 입력하면 유사 판례를 분석하여 소송 전략을 제시합니다.</p>
        <div className="search-bar">
          <input
            id="search-query"
            name="query"
            type="text"
            aria-label="판례 검색"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="예: 계약 불이행 손해배상 청구 사건 내용을 입력하세요"
            className="search-input"
          />
          <button className="search-btn" onClick={handleSearch}>검색</button>
        </div>
      </section>

      <section className="filter-section">
        <p className="filter-label">검색 필터</p>
        <div className="filter-row">
          <span className="filter-title">법원 유형:</span>
          <div className="filter-chips">
            {COURT_OPTIONS.map((opt) => (
              <button key={opt} className={`chip ${court === opt ? 'chip-active' : ''}`} onClick={() => setCourt(opt)}>
                {opt}
              </button>
            ))}
          </div>
          <div className="filter-divider" />
          <span className="filter-title">판결 연도:</span>
          <div className="filter-chips">
            {YEAR_OPTIONS.map((opt) => (
              <button key={opt} className={`chip ${year === opt ? 'chip-active' : ''}`} onClick={() => setYear(opt)}>
                {opt}
              </button>
            ))}
          </div>
          <div className="filter-divider" />
          <span className="filter-title">사건 유형:</span>
          <div className="filter-chips">
            {CASE_OPTIONS.map((opt) => (
              <button key={opt} className={`chip ${caseType === opt ? 'chip-active' : ''}`} onClick={() => setCaseType(opt)}>
                {opt}
              </button>
            ))}
          </div>
        </div>
      </section>

      <section className="results-section">
        <div className="results-header">
          <h2 className="results-title">검색 결과</h2>
          {status === 'done' && <span className="results-count">총 {results.length}건</span>}
        </div>

        {status === 'loading' && <GenerationProgress stages={SEARCH_STAGES} />}
        {status === 'error' && <p className="results-status results-status-error">{errorMessage}</p>}
        {status === 'done' && results.length === 0 && (
          <p className="results-status">검색 결과가 없습니다.</p>
        )}

        {status === 'done' && results.length > 0 && (
          <div className="results-list">
            {results.map((item) => (
              <div key={`${item.case_id}-${item.chunk_index}`} className="result-card">
                <div className="card-top">
                  <div className="card-meta">
                    <span className="case-id">사건 ID {item.case_id}</span>
                  </div>
                  {typeof item.similarity_percent === 'number' && (
                    <span className="similarity-badge">유사도 {Math.round(item.similarity_percent)}%</span>
                  )}
                </div>
                <h3 className="card-title">{item.title}</h3>
                <p className="card-summary">{item.snippet}</p>
                <div className="card-actions">
                  <button className="action-btn" onClick={() => navigate('/detail', { state: { case_id: item.case_id, search_query: query } })}>상세 분석</button>
                  <button className="action-btn" onClick={() => navigate('/compare')}>비교표 추가</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
