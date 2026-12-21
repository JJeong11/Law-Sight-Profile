import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GlossaryChatbot from '../components/GlossaryChatbot';
import './Search.css';

const COURT_OPTIONS = ['대법원', '지방법원', '국세청'];
const YEAR_OPTIONS = ['2020-2024', '2015-2019', '2010-2014'];
const CASE_OPTIONS = ['민사', '형사', '행정'];

export default function Search() {
  const navigate = useNavigate();
  const [query, setQuery] = useState('');
  const [court, setCourt] = useState('대법원');
  const [year, setYear] = useState('2020-2024');
  const [caseType, setCaseType] = useState('민사');

  const handleSearch = () => {
    if (!query.trim()) return;
    navigate('/result', { state: { query, court, year, caseType } });
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleSearch();
  };

  return (
    <div className="sh-page">
      <Navbar />

      <section className="sh-hero">
        <h1 className="sh-hero-title">판례를 검색하고, 전략을 수립하세요</h1>
        <p className="sh-hero-subtitle">자연어로 사건 내용을 입력하면 유사 판례를 분석하여 소송 전략을 제시합니다.</p>
        <div className="sh-search-bar">
          <input
            id="search-query"
            name="query"
            type="text"
            aria-label="판례 검색"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="예: 계약 불이행 손해배상 청구 사건 내용을 입력하세요"
            className="sh-search-input"
          />
          <button className="sh-search-btn" onClick={handleSearch}>검색</button>
        </div>
      </section>

      <section className="sh-filter-section">
        <p className="sh-filter-label">검색 필터</p>
        <div className="sh-filter-row">
          <span className="sh-filter-title">법원 유형:</span>
          <div className="sh-filter-chips">
            {COURT_OPTIONS.map((opt) => (
              <button
                key={opt}
                className={`sh-chip ${court === opt ? 'sh-chip-active' : ''}`}
                onClick={() => setCourt(opt)}
              >
                {opt}
              </button>
            ))}
          </div>

          <div className="sh-filter-divider" />

          <span className="sh-filter-title">판결 연도:</span>
          <div className="sh-filter-chips">
            {YEAR_OPTIONS.map((opt) => (
              <button
                key={opt}
                className={`sh-chip ${year === opt ? 'sh-chip-active' : ''}`}
                onClick={() => setYear(opt)}
              >
                {opt}
              </button>
            ))}
          </div>

          <div className="sh-filter-divider" />

          <span className="sh-filter-title">사건 유형:</span>
          <div className="sh-filter-chips">
            {CASE_OPTIONS.map((opt) => (
              <button
                key={opt}
                className={`sh-chip ${caseType === opt ? 'sh-chip-active' : ''}`}
                onClick={() => setCaseType(opt)}
              >
                {opt}
              </button>
            ))}
          </div>
        </div>
      </section>

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
