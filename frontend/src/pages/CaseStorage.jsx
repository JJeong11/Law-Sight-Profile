import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GlossaryChatbot from '../components/GlossaryChatbot';
import { getAnalysisResultList, getAnalysisResult, exportAnalysisResult, deleteAnalysisResult } from '../api/storageApi';
import { buildIracSections } from '../utils/buildIracSections';
import './CaseStorage.css';

function formatDate(isoString) {
  if (!isoString) return '-';
  const d = new Date(isoString);
  if (Number.isNaN(d.getTime())) return '-';
  return `${d.getFullYear()}. ${String(d.getMonth() + 1).padStart(2, '0')}. ${String(d.getDate()).padStart(2, '0')}.`;
}

function formatPrecedentLine(precedent) {
  if (!precedent) return '정보 없음';
  return [precedent.case_number, precedent.court_name, formatDate(precedent.decision_date)]
    .filter(Boolean)
    .join(' · ');
}

function formatWinProbability(value) {
  if (value === null || value === undefined) return '정보 없음';
  return `승소 가능성 ${Math.round(value * 100)}%`;
}

export default function CaseStorage() {
  const navigate = useNavigate();
  const [status, setStatus] = useState('idle'); // 'idle' | 'loading' | 'error' | 'done'
  const [items, setItems] = useState([]);
  const [errorMessage, setErrorMessage] = useState('');
  const [openIds, setOpenIds] = useState(() => new Set());
  const [detailStatus, setDetailStatus] = useState({}); // { [result_id]: 'loading' | 'error' | 'done' }
  const [details, setDetails] = useState({}); // { [result_id]: fullDetailObject }
  const [exportError, setExportError] = useState({}); // { [result_id]: message }
  const [exportingIds, setExportingIds] = useState(() => new Set());
  const [deleteError, setDeleteError] = useState({}); // { [result_id]: message }
  const [deletingIds, setDeletingIds] = useState(() => new Set());
  const isMountedRef = useRef(true);

  // 로그인 여부 확인 — 토큰 없으면 로그인 페이지로 리디렉션
  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) {
      navigate('/login');
    }
  }, [navigate]);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setStatus('loading');

    getAnalysisResultList({ limit: 20, offset: 0 })
      .then((data) => {
        if (cancelled) return;
        setItems(data);
        setStatus('done');
      })
      .catch((err) => {
        if (cancelled) return;
        console.error('보관함 목록 조회 실패:', err);
        setErrorMessage('보관함을 불러올 수 없습니다.');
        setStatus('error');
      });

    return () => {
      cancelled = true;
    };
  }, []);

  const toggleExpand = (resultId) => {
    const willOpen = !openIds.has(resultId);

    setOpenIds((prev) => {
      const next = new Set(prev);
      if (next.has(resultId)) {
        next.delete(resultId);
      } else {
        next.add(resultId);
      }
      return next;
    });

    if (!willOpen) return;

    const currentStatus = detailStatus[resultId];
    if (currentStatus === 'loading' || currentStatus === 'done') return;

    setDetailStatus((prev) => ({ ...prev, [resultId]: 'loading' }));

    getAnalysisResult(resultId)
      .then((data) => {
        if (!isMountedRef.current) return;
        setDetails((prev) => ({ ...prev, [resultId]: data }));
        setDetailStatus((prev) => ({ ...prev, [resultId]: 'done' }));
      })
      .catch((err) => {
        if (!isMountedRef.current) return;
        console.error('보관함 상세 조회 실패:', err);
        setDetailStatus((prev) => ({ ...prev, [resultId]: 'error' }));
      });
  };

  const handleExport = (resultId) => {
    if (exportingIds.has(resultId)) return;

    setExportingIds((prev) => new Set(prev).add(resultId));
    setExportError((prev) => ({ ...prev, [resultId]: '' }));

    exportAnalysisResult(resultId)
      .catch((err) => {
        console.error('보관함 내보내기 실패:', err);
        setExportError((prev) => ({ ...prev, [resultId]: '내보내기에 실패했습니다.' }));
      })
      .finally(() => {
        setExportingIds((prev) => {
          const next = new Set(prev);
          next.delete(resultId);
          return next;
        });
      });
  };

  const handleDelete = (resultId) => {
    if (deletingIds.has(resultId)) return;
    if (!window.confirm('이 리포트를 삭제하시겠습니까?')) return;

    setDeletingIds((prev) => new Set(prev).add(resultId));
    setDeleteError((prev) => ({ ...prev, [resultId]: '' }));

    deleteAnalysisResult(resultId)
      .then(() => {
        setItems((prev) => prev.filter((item) => item.result_id !== resultId));
      })
      .catch((err) => {
        console.error('보관함 삭제 실패:', err);
        setDeleteError((prev) => ({ ...prev, [resultId]: '삭제에 실패했습니다.' }));
      })
      .finally(() => {
        setDeletingIds((prev) => {
          const next = new Set(prev);
          next.delete(resultId);
          return next;
        });
      });
  };

  return (
    <div className="storage-page">
      <Navbar />

      <div className="storage-header">
        <h1 className="storage-title">보관함</h1>
        <p className="storage-subtitle">저장한 IRAC 분석 결과를 확인하세요.</p>
      </div>

      {status === 'loading' && <p className="storage-status">불러오는 중입니다...</p>}
      {status === 'error' && <p className="storage-status storage-status-error">{errorMessage}</p>}

      {status === 'done' && items.length === 0 && (
        <p className="storage-empty">보관된 항목이 없습니다.</p>
      )}

      {status === 'done' && items.length > 0 && (
        <div className="storage-grid">
          {items.map((item) => {
            const isOpen = openIds.has(item.result_id);
            const dStatus = detailStatus[item.result_id];
            const detail = details[item.result_id];
            const sections = dStatus === 'done' && detail ? buildIracSections(detail) : null;
            const sectionById = sections ? Object.fromEntries(sections.map((s) => [s.id, s])) : null;

            return (
              <div className="storage-card" key={item.result_id}>
                <div className="storage-card-header">
                  <p className="storage-card-title">IRAC 분석 결과</p>
                  <button
                    className="storage-card-delete"
                    onClick={() => handleDelete(item.result_id)}
                    disabled={deletingIds.has(item.result_id)}
                  >
                    삭제
                  </button>
                </div>
                <p className="storage-card-line">{item.comparison_query}</p>
                <p className="storage-card-line">저장일자: {formatDate(item.created_at)}</p>
                <p className="storage-card-stat">{formatWinProbability(item.win_probability)}</p>

                <div className="storage-card-actions">
                  <button className="storage-card-btn" onClick={() => toggleExpand(item.result_id)}>
                    {isOpen ? '접기' : '보기'}
                  </button>
                  <button
                    className="storage-card-btn"
                    onClick={() => handleExport(item.result_id)}
                    disabled={exportingIds.has(item.result_id)}
                  >
                    PDF 저장
                  </button>
                </div>

                {exportError[item.result_id] && (
                  <p className="storage-export-error">{exportError[item.result_id]}</p>
                )}
                {deleteError[item.result_id] && (
                  <p className="storage-export-error">{deleteError[item.result_id]}</p>
                )}

                {isOpen && (
                  <div className="storage-card-detail">
                    {dStatus === 'loading' && <p className="storage-detail-loading">불러오는 중입니다...</p>}
                    {dStatus === 'error' && <p className="storage-detail-error">상세 내용을 불러올 수 없습니다.</p>}
                    {dStatus === 'done' && detail && sectionById && (
                      <>
                        <p className="storage-detail-row"><strong>사건 설명</strong></p>
                        <p className="storage-detail-text">{detail.comparison_query}</p>
                        <p className="storage-detail-row"><strong>유사도</strong></p>
                        <p className="storage-detail-text">
                          승소 판례 {detail.win_similarity_percent}% / 패소 판례 {detail.loss_similarity_percent}%
                        </p>
                        <p className="storage-detail-row"><strong>핵심 쟁점</strong></p>
                        <div className="section-content">{sectionById.issue.content}</div>
                        <p className="storage-detail-row"><strong>사실관계</strong></p>
                        <div className="section-content">{sectionById.fact.content}</div>
                        <p className="storage-detail-row"><strong>관련 법령</strong></p>
                        <div className="section-content">{sectionById.rule.content}</div>
                        <p className="storage-detail-row"><strong>법리 적용</strong></p>
                        <div className="section-content">{sectionById.application.content}</div>
                        <p className="storage-detail-row"><strong>결론 및 전략</strong></p>
                        <div className="section-content">{sectionById.conclusion.content}</div>
                        <p className="storage-detail-row"><strong>승소 판례</strong></p>
                        <p className="storage-detail-text">{formatPrecedentLine(detail.win_precedent)}</p>
                        <p className="storage-detail-row"><strong>패소 판례</strong></p>
                        <p className="storage-detail-text">{formatPrecedentLine(detail.loss_precedent)}</p>
                      </>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
