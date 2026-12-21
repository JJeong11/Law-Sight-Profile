import { useState, useRef, useEffect, useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GlossaryChatbot from '../components/GlossaryChatbot';
import searchResultPreview from '../assets/search-result-preview.png';
import comparePreview from '../assets/compare-preview.png';
import iracPreview from '../assets/irac-preview.png';
import './SearchMain.css';

const SLIDE_COUNT = 3;

const SLIDES = [
  {
    eyebrow: '01 · 판례 검색',
    headline: ['내 사건과 닮은', '판례를 찾아보세요.'],
    sub: ['상황이나 키워드를 입력하고,', '필터로 필요한 판례를 좁혀보세요.', '검색 결과에서 상세 분석으로 이어집니다.'],
    primaryLabel: '판례 검색 시작하기',
    primaryAction: 'navigateSearch',
    secondaryLabel: '다음 기능 보기',
    secondaryAction: 1,
    flow: ['검색어 입력', '필터 선택', '상세 분석'],
  },
  {
    eyebrow: '02 · 승소·패소 비교',
    headline: ['결과가 갈린 이유를', '나란히 비교하세요.'],
    sub: ['유사한 두 판례의 핵심 증거와', '적용 법리, 판단 근거를 비교하고', '내 사건에서 확인할 쟁점을 살펴보세요.'],
    primaryLabel: '판례 비교 시작하기',
    primaryAction: 'navigateCompare',
    secondaryLabel: '다음 기능 보기',
    secondaryAction: 2,
    flow: ['사건 상황 입력', '승소·패소 비교', '쟁점 확인'],
  },
  {
    eyebrow: '03 · IRAC 리포트',
    headline: ['쟁점부터 전략까지,', '한 흐름으로 읽으세요.'],
    sub: ['사실관계와 법적 쟁점을 정리하고,', '적용 법리와 판단 근거를 따라', '결론과 전략을 확인하세요.'],
    primaryLabel: '판례 검색 시작하기',
    primaryAction: 'navigateSearch',
    secondaryLabel: '처음으로 돌아가기',
    secondaryAction: 0,
    flow: ['판례 검색', '판례 비교', 'IRAC 리포트'],
  },
];

function CompareCard() {
  return (
    <div className="hm-photo-wrap">
      <img src={comparePreview} alt="승소·패소 판례 비교표 화면" className="hm-photo-img" />
    </div>
  );
}

function IracCard() {
  return (
    <div className="hm-photo-wrap">
      <img src={iracPreview} alt="IRAC 소송 전략 리포트 화면" className="hm-photo-img" />
    </div>
  );
}

export default function SearchMain() {
  const navigate = useNavigate();
  const location = useLocation();
  const [current, setCurrent] = useState(location.state?.initialSlide ?? 0);
  const [playKey, setPlayKey] = useState(0);
  const tabRefs = useRef([]);
  const indicatorRef = useRef(null);

  const positionIndicator = useCallback((i) => {
    const tab = tabRefs.current[i];
    const indicator = indicatorRef.current;
    if (!tab || !indicator) return;
    indicator.style.width = `${tab.offsetWidth}px`;
    indicator.style.transform = `translateX(${tab.offsetLeft}px)`;
  }, []);

  const goTo = useCallback((i) => {
    setCurrent(i);
    setPlayKey((k) => k + 1);
  }, []);

  const nextSlide = useCallback(() => goTo((current + 1) % SLIDE_COUNT), [current, goTo]);
  const prevSlide = useCallback(() => goTo((current + SLIDE_COUNT - 1) % SLIDE_COUNT), [current, goTo]);

  const runAction = (action) => {
    if (typeof action === 'number') { goTo(action); return; }
    if (action === 'navigateCompare') { navigate('/compare'); return; }
    if (action === 'navigateSearch') { navigate('/search'); }
  };

  useEffect(() => {
    positionIndicator(current);
  }, [current, positionIndicator]);

  useEffect(() => {
    const onResize = () => positionIndicator(current);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, [current, positionIndicator]);

  useEffect(() => {
    const onKeyDown = (e) => {
      if (e.key === 'ArrowRight') nextSlide();
      if (e.key === 'ArrowLeft') prevSlide();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [nextSlide, prevSlide]);


  return (
    <div className="main-page">
      <Navbar />

      <div className="hm-carousel">
        <button className="hm-edge-arrow left" onClick={prevSlide} aria-label="이전 섹션">←</button>
        <button className="hm-edge-arrow right" onClick={nextSlide} aria-label="다음 섹션">→</button>
        <div
          className="hm-track"
          style={{ transform: `translateX(-${current * (100 / SLIDE_COUNT)}%)` }}
        >
          {SLIDES.map((slide, i) => (
            <div className="hm-slide" key={i}>
              <div key={current === i ? `play-${playKey}` : 'idle'} style={{ width: '100%', height: '100%', display: 'flex', alignItems: 'center' }}>
                {i === 0 && (
                  <section className="hm-section">
                    <SlideLeft slide={slide} runAction={runAction} />
                    <div className="hm-reveal hm-d5">
                      <div className="hm-hero-block">
                        <div className="hm-photo-wrap">
                          <img src={searchResultPreview} alt="판례 검색 결과 화면" className="hm-photo-img" />
                        </div>
                      </div>
                    </div>
                  </section>
                )}
                {i === 1 && (
                  <section className="hm-section alt">
                    <div className="hm-inner">
                      <SlideLeft slide={slide} runAction={runAction} />
                      <div className="hm-reveal hm-d5">
                        <div className="hm-hero-block">
                          <CompareCard />
                        </div>
                      </div>
                    </div>
                  </section>
                )}
                {i === 2 && (
                  <section className="hm-section">
                    <SlideLeft slide={slide} runAction={runAction} />
                    <div className="hm-reveal hm-d5">
                      <div className="hm-hero-block">
                        <IracCard />
                      </div>
                    </div>
                  </section>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
      <nav className="hm-tabbar">
        <div className="hm-tab-nav">
          <div className="hm-tab-indicator" ref={indicatorRef} />
          {['01 판례 검색', '02 승소·패소 비교', '03 IRAC 리포트'].map((label, i) => (
            <button
              key={label}
              ref={(el) => { tabRefs.current[i] = el; }}
              className={`hm-tab ${current === i ? 'active' : ''}`}
              onClick={() => goTo(i)}
            >
              {label}
            </button>
          ))}
        </div>
      </nav>

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
function SlideLeft({ slide, runAction }) {
  return (
    <div className="hm-left-col">
      <p className="hm-eyebrow hm-reveal hm-d1">{slide.eyebrow}</p>
      <h1 className="hm-headline hm-reveal hm-d2">
        {slide.headline.map((line, idx) => (
          <span key={idx}>{line}{idx < slide.headline.length - 1 && <br />}</span>
        ))}
      </h1>
      <p className="hm-sub hm-reveal hm-d3">
        {slide.sub.map((line, idx) => (
          <span key={idx}>{line}{idx < slide.sub.length - 1 && <br />}</span>
        ))}
      </p>
      <div className="hm-cta-row hm-reveal hm-d4">
        <button className="hm-btn hm-btn-primary" onClick={() => runAction(slide.primaryAction)}>{slide.primaryLabel}</button>
        <button className="hm-btn hm-btn-secondary" onClick={() => runAction(slide.secondaryAction)}>{slide.secondaryLabel}</button>
      </div>
      {slide.flow && (
        <p className="hm-flow hm-reveal hm-d5">
          {slide.flow[0]} <b>→</b> {slide.flow[1]} <b>→</b> {slide.flow[2]}
        </p>
      )}
    </div>
  );
}
