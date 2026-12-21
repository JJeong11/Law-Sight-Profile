import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GenerationProgress from '../components/GenerationProgress';
import GlossaryChatbot from '../components/GlossaryChatbot';
import { getPrecedentDetail } from '../api/caseApi';
import './CaseDetail.css';

const DETAIL_STAGES = [
  '판례 원문 조회 중...',
  '판결 요지 분석 중...',
  '관련 정보 정리 중...',
  '상세 페이지 구성 중...',
];

function formatDate(isoDate) {
  if (!isoDate) return '';
  return `${isoDate.replaceAll('-', '. ')}.`;
}

export default function CaseDetail() {
  const location = useLocation();
  const navigate = useNavigate();
  const caseId = location.state?.case_id;
  const searchQuery = location.state?.search_query;

  const [detail, setDetail] = useState(null);
  const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'error' | 'not_found' | 'done'
  const [errorMessage, setErrorMessage] = useState('');

  useEffect(() => {
    if (!caseId || !searchQuery) return;

    let cancelled = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setStatus('loading');

    getPrecedentDetail(caseId, searchQuery)
      .then((data) => {
        if (cancelled) return;
        setDetail(data);
        setStatus('done');
      })
      .catch((err) => {
        if (cancelled) return;
        if (err.message === 'NOT_FOUND') {
          setStatus('not_found');
        } else {
          console.error('판례 상세 조회 실패:', err);
          setErrorMessage('판례 서버에 연결할 수 없습니다.');
          setStatus('error');
        }
      });

    return () => {
      cancelled = true;
    };
  }, [caseId, searchQuery]);

  if (!caseId || !searchQuery) {
    return (
      <div className="detail-page">
        <Navbar />
        <p className="detail-status detail-status-error">
          잘못된 접근입니다. 판례 검색에서 다시 시도해주세요.
        </p>
        <Footer />
      </div>
    );
  }

  if (status === 'loading' || status === 'idle') {
    return (
      <div className="detail-page">
        <Navbar />
        <GenerationProgress stages={DETAIL_STAGES} />
        <Footer />
      </div>
    );
  }

  if (status === 'error') {
    return (
      <div className="detail-page">
        <Navbar />
        <p className="detail-status detail-status-error">{errorMessage}</p>
        <Footer />
      </div>
    );
  }

  if (status === 'not_found') {
    return (
      <div className="detail-page">
        <Navbar />
        <p className="detail-status detail-status-error">판례를 찾을 수 없습니다.</p>
        <Footer />
      </div>
    );
  }

  const { case_name, case_number, court_name, decision_date, judgment, summary } = detail;

  return (
    <div className="detail-page">
      <Navbar />

      <div className="detail-header">
        <p className="breadcrumb">
          <span className="breadcrumb-link" onClick={() => navigate('/result')}>판례 검색</span>
          <span className="breadcrumb-sep"> &gt; </span>
          <span className="breadcrumb-current">판례 상세 분석</span>
        </p>
        <h1 className="detail-title">{case_name}</h1>
        <div className="detail-meta">
          <span>사건번호: <strong>{case_number}</strong></span>
          <span>법원: <strong>{court_name}</strong></span>
          <span>선고일: <strong>{formatDate(decision_date)}</strong></span>
        </div>
      </div>

      <div className="detail-body">
        {/* 왼쪽: 판결문 원문 */}
        <div className="panel-left">
          <div className="panel-header">
            <h2 className="panel-title">판결문 원문</h2>
            <span className="panel-badge">대법원 판례정보</span>
          </div>

          <div className="fulltext-section">
            <h3 className="fulltext-heading">주 문</h3>
            <p className="fulltext-body">{judgment.order}</p>
          </div>

          <div className="fulltext-section">
            <h3 className="fulltext-heading">이 유</h3>
            <p className="fulltext-body">{judgment.reason}</p>

            <div className="fulltext-subsection">
              <p className="fulltext-subheading">원심의 판단</p>
              <p className="fulltext-body">{judgment.lower_court_decision}</p>
            </div>

            <div className="fulltext-subsection">
              <p className="fulltext-subheading">대법원의 판단</p>
              <p className="fulltext-body">{judgment.supreme_court_decision}</p>
            </div>

            <div className="fulltext-subsection">
              <p className="fulltext-subheading">결론</p>
              <p className="fulltext-body">{judgment.conclusion}</p>
            </div>
          </div>
        </div>

        {/* 오른쪽: AI 분석 */}
        <div className="panel-right">
          <div className="analysis-cards">
            <div className="analysis-card">
              <div className="analysis-card-header">
                <span className="analysis-num">01</span>
                <h3 className="analysis-card-title">사건 개요</h3>
              </div>
              <p className="analysis-text">{summary.overview}</p>
            </div>

            <div className="analysis-card">
              <div className="analysis-card-header">
                <span className="analysis-num">02</span>
                <h3 className="analysis-card-title">유사 쟁점</h3>
              </div>
              <div className="analysis-issues">
                {summary.key_issues.map((issue, idx) => (
                  <div key={idx} className="analysis-issue-item">
                    <p className="analysis-issue-title">{issue.issue_title}</p>
                    <p className="analysis-issue-desc">{issue.issue_description}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="analysis-card">
              <div className="analysis-card-header">
                <span className="analysis-num">03</span>
                <h3 className="analysis-card-title">법원 판단</h3>
              </div>
              <p className="analysis-text">{summary.court_decision}</p>
            </div>
          </div>
        </div>
      </div>

      {/* 하단 액션 바 */}
      <div className="detail-footer">
        <div className="footer-left">
          <button className="footer-btn" onClick={() => navigate('/result')}>목록으로</button>
        </div>
        <div className="footer-right">
          <button className="footer-btn" onClick={() => navigate('/compare')}>비교표 보기</button>
          <button className="footer-btn-primary" onClick={() => navigate('/irac')}>IRAC 전략 생성</button>
        </div>
      </div>

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
