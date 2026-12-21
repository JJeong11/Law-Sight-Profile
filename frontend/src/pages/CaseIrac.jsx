import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GenerationProgress from '../components/GenerationProgress';
import GlossaryChatbot from '../components/GlossaryChatbot';
import { getIracReport, saveIracReport } from '../api/caseApi';
import { buildIracSections } from '../utils/buildIracSections';
import './CaseIrac.css';

const IRAC_STAGES = [
  '사실관계 파악 중...',
  '법적 쟁점 정리 중...',
  '관련 법리 적용 분석 중...',
  '결론 및 전략 도출 중...',
];

export default function CaseIrac() {
  const location = useLocation();
  const navigate = useNavigate();
  const comparisonQuery = location.state?.comparison_query;
  const topIssue = location.state?.top_issue;
  const winPrecedent = location.state?.win_precedent;
  const lossPrecedent = location.state?.loss_precedent;

  const hasComparisonInputs = Boolean(comparisonQuery && topIssue && winPrecedent && lossPrecedent);

  const [report, setReport] = useState(null);
  const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'error' | 'done'
  const [errorMessage, setErrorMessage] = useState('');
  const [activeSection, setActiveSection] = useState('fact');
  const [saveStatus, setSaveStatus] = useState('idle'); // 'idle' | 'saving' | 'saved' | 'error'
  const [saveError, setSaveError] = useState('');

  useEffect(() => {
    if (!hasComparisonInputs) return;

    let cancelled = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setStatus('loading');

    getIracReport({
      comparisonQuery,
      topIssue,
      winPrecedent,
      lossPrecedent,
      winSimilarityPercent: winPrecedent.similarity_percent,
      lossSimilarityPercent: lossPrecedent.similarity_percent,
    })
      .then((data) => {
        if (cancelled) return;
        setReport(data);
        setStatus('done');
      })
      .catch((err) => {
        if (cancelled) return;
        console.error('IRAC 리포트 조회 실패:', err);
        if (err.message === 'TIMEOUT') {
          setErrorMessage('리포트 생성이 지연되고 있습니다. 잠시 후 다시 시도해주세요.');
        } else {
          setErrorMessage('IRAC 리포트 서버에 연결할 수 없습니다.');
        }
        setStatus('error');
      });

    return () => {
      cancelled = true;
    };
  }, [hasComparisonInputs, comparisonQuery, topIssue, winPrecedent, lossPrecedent]);

  const goToSection = (id) => {
    setActiveSection(id);
    document.getElementById(`section-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const handleSaveReport = () => {
    if (saveStatus === 'saving') return;

    setSaveStatus('saving');
    setSaveError('');

    saveIracReport({
      comparison_query: comparisonQuery,
      win_similarity_percent: report.win_similarity_percent,
      loss_similarity_percent: report.loss_similarity_percent,
      facts: report.facts,
      issue: report.issue,
      rule: report.rule,
      application: report.application,
      conclusion: report.conclusion,
      win_precedent: report.win_precedent,
      loss_precedent: report.loss_precedent,
      win_probability: report.win_similarity_percent,
    })
      .then(() => {
        setSaveStatus('saved');
        setTimeout(() => setSaveStatus('idle'), 2000);
      })
      .catch((err) => {
        console.error('리포트 저장 실패:', err);
        setSaveError('저장에 실패했습니다.');
        setSaveStatus('error');
      });
  };

  if (!hasComparisonInputs) {
    return (
      <div className="irac-page">
        <Navbar />
        <div className="irac-guard">
          <p className="irac-status">
            IRAC 리포트를 생성하려면 <span className="irac-status-link" onClick={() => navigate('/compare')}>승소·패소 비교표</span>를 먼저 확인해주세요.
          </p>
        </div>
        <Footer />
      </div>
    );
  }

  if (status === 'loading' || status === 'idle') {
    return (
      <div className="irac-page">
        <Navbar />
        <GenerationProgress stages={IRAC_STAGES} />
        <Footer />
      </div>
    );
  }

  if (status === 'error') {
    return (
      <div className="irac-page">
        <Navbar />
        <div className="irac-guard">
          <p className="irac-status irac-status-error">{errorMessage}</p>
        </div>
        <Footer />
      </div>
    );
  }

  const { win_precedent, loss_precedent, win_similarity_percent, loss_similarity_percent } = report;
  const SECTIONS = buildIracSections(report);

  return (
    <div className="irac-page">
      <Navbar />

      <div className="irac-header">
        <p className="breadcrumb">
          <span className="breadcrumb-link" onClick={() => navigate('/compare')}>판례 비교 분석</span>
          <span className="breadcrumb-sep"> &gt; </span>
          <span className="breadcrumb-current">IRAC 전략 리포트</span>
        </p>
        <h1 className="irac-title">IRAC 소송 전략 리포트</h1>
        <div className="irac-meta">
          <span>승소 판례: <strong>{win_precedent?.case_number ?? '-'}</strong> ({win_precedent?.court_name ?? '-'})</span>
          <span className="irac-similarity-badge">유사도 {win_similarity_percent}%</span>
          <span>패소 판례: <strong>{loss_precedent?.case_number ?? '-'}</strong> ({loss_precedent?.court_name ?? '-'})</span>
          <span className="irac-similarity-badge">유사도 {loss_similarity_percent}%</span>
        </div>
      </div>

      <div className="irac-stepper">
        {SECTIONS.map((section, i) => (
          <div className="stepper-item" key={section.id}>
            <button
              type="button"
              className={`stepper-dot ${activeSection === section.id ? 'stepper-dot-active' : ''}`}
              onClick={() => goToSection(section.id)}
              aria-label={section.badge}
            />
            <span
              className={`stepper-label ${activeSection === section.id ? 'stepper-label-active' : ''}`}
              onClick={() => goToSection(section.id)}
            >
              {section.badge}
            </span>
            {i < SECTIONS.length - 1 && <span className="stepper-line" />}
          </div>
        ))}
      </div>

      <div className="irac-summary">
        <div className="summary-badge-row">
          <span className="summary-badge">전략 요약</span>
          <span className="summary-badge-text">{report.conclusion.closer_precedent}</span>
        </div>
        <p className="summary-text">{report.conclusion.expected_result}</p>
      </div>

      <div className="irac-body">
        <div className="irac-toc">
          <p className="toc-title">목차</p>
          {SECTIONS.map((section) => (
            <div
              key={section.id}
              className={`toc-item ${activeSection === section.id ? 'toc-item-active' : ''}`}
              onClick={() => goToSection(section.id)}
            >
              <span className="toc-badge">{section.badge}</span>
              <span className="toc-label">{section.title}</span>
            </div>
          ))}
        </div>

        <div className="irac-sections">
          {SECTIONS.map((section) => (
            <div className="irac-section" id={`section-${section.id}`} key={section.id}>
              <div className="section-header">
                <span className="section-badge">{section.badge}</span>
                <div>
                  <h2 className="section-title">{section.title}</h2>
                  <p className="section-subtitle">{section.subtitle}</p>
                </div>
              </div>
              <div className="section-content">{section.content}</div>
              {section.id === 'conclusion' && (
                <p className="irac-disclaimer">
                  ※ 본 전략 리포트는 AI가 생성한 참고 자료입니다. 실제 사건에 대한 법적 판단·전략 수립은 반드시 담당 변호사의 검토를 거쳐야 합니다.
                </p>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="irac-footer">
        <div className="footer-left">
          <button className="footer-btn" onClick={() => navigate('/compare')}>판례 비교로 돌아가기</button>
        </div>
        <div className="footer-right">
          <button
            className="footer-btn-primary"
            onClick={handleSaveReport}
            disabled={saveStatus === 'saving'}
          >
            {saveStatus === 'saving' ? '저장 중...' : saveStatus === 'saved' ? '저장됨' : '리포트 저장'}
          </button>
          {saveStatus === 'error' && <p className="irac-save-error">{saveError}</p>}
        </div>
      </div>

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
