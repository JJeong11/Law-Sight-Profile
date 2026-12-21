import { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GlossaryChatbot from '../components/GlossaryChatbot';
import searchPreview from '../assets/search-preview.png';
import './Landing.css';

const PHOTO_DEMO_QUERY = '임대차계약';

function SearchPreviewCard() {
  const [typed, setTyped] = useState(() => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    return reduced ? PHOTO_DEMO_QUERY : '';
  });
  const skipAnimation = useRef(typed === PHOTO_DEMO_QUERY);

  useEffect(() => {
    if (skipAnimation.current) return undefined;
    const startTimer = setTimeout(() => {
      let i = 0;
      const tick = setInterval(() => {
        i += 1;
        setTyped(PHOTO_DEMO_QUERY.slice(0, i));
        if (i >= PHOTO_DEMO_QUERY.length) {
          clearInterval(tick);
        }
      }, 120);
    }, 700);
    return () => clearTimeout(startTimer);
  }, []);

  return (
    <div className="ld-hero-visual-frame">
      <img src={searchPreview} alt="판례 검색 화면" className="ld-hero-visual-img" />
      <div className="ld-photo-typing">
        <span>{typed}</span>
        <span className="ld-caret" />
      </div>
    </div>
  );
}

const FEATURES = [
  {
    num: '01',
    title: '비슷한 판례 찾기',
    desc: '키워드나 내 상황을 입력하면 비슷한 사건의 판례를 찾아드려요.',
    path: '/search',
  },
  {
    num: '02',
    title: '승소·패소 이유 비교하기',
    desc: '비슷한 사건에서 어떤 판결이 내려졌고, 그 이유는 무엇인지 비교해보세요.',
    path: '/compare',
  },
  {
    num: '03',
    title: '법적 쟁점 분석하기',
    desc: '판례의 핵심 쟁점과 법원의 판단 근거를 쉽게 정리해드려요.',
    path: '/irac',
  },
  {
    num: '04',
    title: '보관함',
    desc: '작성한 IRAC 분석 리포트를 저장하고, 필요할 때 다시 확인하세요.',
    path: '/storage',
  },
];

export default function Landing() {
  const navigate = useNavigate();

  return (
    <div className="ld-page">
      <Navbar />

      <div className="ld-main">
        <section className="ld-hero-split">
          <div className="ld-hero-left">
            <h1 className="ld-hero-headline ld-reveal ld-d1">
              전문가를 만나기 전에,<br />
              내 상황부터 이해하세요.
            </h1>
            <p className="ld-hero-sub ld-reveal ld-d2">
              나와 비슷한 사건의 판례를 찾아보고,<br />
              법원이 어떤 판단을 내렸는지 확인해보세요.
            </p>
            <div className="ld-hero-cta ld-reveal ld-d3">
              <button className="ld-btn ld-btn-primary" onClick={() => navigate('/search')}>판례 검색 시작하기</button>
              <button className="ld-btn ld-btn-secondary" onClick={() => navigate('/guide')}>사용법 살펴보기</button>
            </div>
            <p className="ld-hero-stats ld-reveal ld-d4">
              판례 <b>41,438건</b> · <b>공공데이터</b> 기반
            </p>
          </div>
          <div className="ld-hero-right ld-reveal ld-d4">
            <div className="ld-hero-visual-block">
              <SearchPreviewCard />
            </div>
          </div>
        </section>

        <div className="ld-divider" />

        <section className="ld-features">
          {FEATURES.map((f) => (
            <button key={f.num} type="button" className="ld-feature-card" onClick={() => navigate(f.path)}>
              <span className="ld-feature-num">{f.num}</span>
              <p className="ld-feature-title">{f.title}</p>
              <p className="ld-feature-desc">{f.desc}</p>
            </button>
          ))}
        </section>
      </div>

      <Footer />
      <GlossaryChatbot />
    </div>
  );
}
