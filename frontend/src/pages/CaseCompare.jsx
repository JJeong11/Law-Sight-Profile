import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GenerationProgress from '../components/GenerationProgress';
import GlossaryChatbot from '../components/GlossaryChatbot';
import { getWinLossComparison } from '../api/caseApi';
import './CaseCompare.css';

const GUIDE_ITEMS = ['사건 발생 시점', '사건 경위', '상대방과의 관계', '금액/계약 등 주요 조건', '현재 분쟁 상황', '궁금한 점'];

const COMPARE_STAGES = [
  '사건 쟁점 분석 중...',
  '관련 판례 검색 중...',
  '승소·패소 판례 비교 중...',
  '비교표 구성 중...',
];

const INPUT_PLACEHOLDER =
  '2025년 1월 자동차보험에 가입한 뒤 교통사고가 발생했습니다. 제 과실은 30%, 상대방 과실은 70%로 산정되었습니다. 수리비 중 보험금 180만 원을 지급받았지만 자기부담금 20만 원은 직접 부담했습니다.';

const COMPARE_ROWS = [
  { label: '핵심 증거', key: 'key_evidence' },
  { label: '적용 법리', key: 'legal_principle' },
  { label: '논리 구조', key: 'reasoning_structure' },
  { label: '판결 결과', key: 'judgment_result' },
];

function formatDate(isoDate) {
  if (!isoDate) return '';
  return `${isoDate.replaceAll('-', '. ')}.`;
}

export default function CaseCompare() {
  const navigate = useNavigate();
  const [expanded, setExpanded] = useState(true);
  const [caseInput, setCaseInput] = useState('');
  const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'error' | 'done'
  const [errorMessage, setErrorMessage] = useState('');
  const [result, setResult] = useState(null);

  const handleGenerate = () => {
    if (!caseInput.trim()) return;

    setStatus('loading');
    setExpanded(false);
    setResult(null);

    getWinLossComparison(caseInput)
      .then((data) => {
        setResult(data);
        setStatus('done');
      })
      .catch((err) => {
        console.error('승소·패소 비교표 생성 실패:', err);
        setErrorMessage('비교표를 생성할 수 없습니다. 잠시 후 다시 시도해주세요.');
        setStatus('error');
      });
  };

  return (
    <div className="compare-page">
      <Navbar />

      <div className="compare-header">
        <p className="breadcrumb">
          <span className="breadcrumb-link" onClick={() => navigate('/result')}>판례 검색</span>
          <span className="breadcrumb-sep"> &gt; </span>
          <span className="breadcrumb-current">판례 비교 분석</span>
        </p>
        <h1 className="compare-title">승소·패소 판례 비교표</h1>
        <p className="compare-subtitle">동일 쟁점에 대한 상반된 판결을 분석하여 핵심 차이를 확인하세요.</p>
      </div>

      {expanded ? (
        <div className="compare-input-section">
          <p className="compare-input-label">사건 상황 입력</p>
          <p className="compare-input-guide">
            <span className="compare-input-guide-title">작성 가이드:</span>
            {GUIDE_ITEMS.join(' · ')}을 포함해서 작성해주세요
          </p>
          <textarea
            className="compare-input-textarea"
            value={caseInput}
            onChange={(e) => setCaseInput(e.target.value)}
            placeholder={INPUT_PLACEHOLDER}
            rows={6}
          />
          <div className="compare-input-actions">
            <button
              className="footer-btn-primary"
              disabled={!caseInput.trim()}
              onClick={handleGenerate}
            >
              비교표 생성
            </button>
          </div>
        </div>
      ) : (
        <div className="compare-input-section compare-input-collapsed">
          <span className="compare-input-collapsed-label">사건 상황 입력</span>
          <span className="compare-input-collapsed-sep">▸</span>
          <span className="compare-input-collapsed-preview">{caseInput}</span>
          <button className="compare-input-edit-btn" onClick={() => setExpanded(true)}>다시 작성하기</button>
        </div>
      )}

      {status === 'loading' && <GenerationProgress stages={COMPARE_STAGES} />}
      {status === 'error' && <p className="compare-status compare-status-error">{errorMessage}</p>}
      {status === 'done' && result && (!result.win_precedent || !result.loss_precedent) && (
        <p className="compare-status">
          이 쟁점에 대해 승소·패소 판례를 모두 찾지 못했습니다. 사건 설명을 조금 더 구체적으로 작성해 다시 시도해주세요.
        </p>
      )}

      {status === 'done' && result && result.win_precedent && result.loss_precedent && (
        <>
          <div className="vs-bar">
            <p className="vs-issue-caption">
              <span className="vs-issue-label">비교 쟁점:</span>
              {result.top_issue.issue_title}
            </p>
            <div className="vs-cases-row">
              <div className="vs-case">
                <span className="vs-badge vs-badge-win">승소 A</span>
                <span className="vs-case-id">{result.win_precedent.case_number}</span>
                <span className="vs-case-meta">{result.win_precedent.court_name}</span>
                <span className="vs-case-meta">{formatDate(result.win_precedent.decision_date)}</span>
              </div>
              <span className="vs-label">VS</span>
              <div className="vs-case">
                <span className="vs-badge vs-badge-lose">패소 B</span>
                <span className="vs-case-id">{result.loss_precedent.case_number}</span>
                <span className="vs-case-meta">{result.loss_precedent.court_name}</span>
                <span className="vs-case-meta">{formatDate(result.loss_precedent.decision_date)}</span>
              </div>
            </div>
          </div>

          <div className="compare-table">
            <div className="compare-row compare-row-head">
              <span className="compare-cell compare-label">비교 항목</span>
              <span className="compare-cell">승소 판례 A</span>
              <span className="compare-cell">패소 판례 B</span>
            </div>
            {COMPARE_ROWS.map((row, i) => (
              <div key={row.key} className={`compare-row ${i % 2 === 1 ? 'compare-row-alt' : ''}`}>
                <span className="compare-cell compare-label">{row.label}</span>
                <span className="compare-cell">{result.win_precedent[row.key]}</span>
                <span className="compare-cell">{result.loss_precedent[row.key]}</span>
              </div>
            ))}
          </div>

          <p className="compare-disclaimer">
            ※ 본 비교 결과는 판례 유사도 기반 AI 분석이며, 실제 승패를 보장하지 않습니다. 사건 적용 여부는 변호사가 최종 판단합니다.
          </p>

          <div className="compare-footer">
            <div className="footer-right">
              <button
                className="footer-btn-primary"
                onClick={() => navigate('/irac', {
                  state: {
                    comparison_query: caseInput,
                    top_issue: result.top_issue,
                    win_precedent: result.win_precedent,
                    loss_precedent: result.loss_precedent,
                  },
                })}
              >
                IRAC 전략 리포트 생성
              </button>
            </div>
          </div>
        </>
      )}

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
