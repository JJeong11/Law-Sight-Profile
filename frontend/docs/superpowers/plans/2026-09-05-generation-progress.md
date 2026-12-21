# 가짜 진행률 표시(GenerationProgress) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** CaseCompare(승소·패소 비교표)와 CaseIrac(IRAC 리포트) 생성 로딩 화면에, 경과 시간 기반으로 채워지는 가짜 progress bar + 단계별 문구 로테이션을 보여준다.

**Architecture:** `src/components/GenerationProgress.jsx`라는 공용 컴포넌트 하나를 새로 만들어 두 페이지의 기존 로딩 텍스트(`<p>...</p>`)를 대체한다. 컴포넌트는 `stages`(문구 4개 배열) prop만 받고, 내부적으로 `setInterval`로 경과시간을 재서 지수함수 곡선으로 92%까지 채우고 시간 임계값(0/5/15/30초)에 따라 문구를 전환한다. 백엔드 변경 없음.

**Tech Stack:** React 19 (함수형 컴포넌트 + hooks), 순수 CSS. 신규 의존성 없음.

## Global Constraints

- 적용 범위는 `CaseCompare.jsx`, `CaseIrac.jsx` 이 두 화면뿐 — 다른 로딩 화면(판례 상세/검색 결과/보관함)은 건드리지 않는다.
- 이 프로젝트에는 테스트 프레임워크가 전혀 없음(vitest/jest 미설치, 기존 테스트 파일 0개). 이번 작업에서도 자동화 테스트를 새로 도입하지 않는다 — 각 태스크는 `npm run dev`로 브라우저에서 수동 검증한다.
- 진행률 숫자(%)는 화면에 표시하지 않는다. 바의 시각적 움직임과 문구로만 진행감을 준다.
- 채움 곡선은 92%에서 캡: `percent = 92 * (1 - e^(-경과초/20))`.
- 단계 전환 임계값은 두 화면 공통으로 0초/5초/15초/30초.
- 색상은 기존 디자인 톤 준수: 채움 `#1a1a1a`, 트랙 `#e5e5e5`, 문구 `14px`/`#666666`.

---

### Task 1: GenerationProgress 컴포넌트 생성

**Files:**
- Create: `src/components/GenerationProgress.jsx`
- Create: `src/components/GenerationProgress.css`

**Interfaces:**
- Produces: `export default function GenerationProgress({ stages })` — `stages`는 길이 4인 `string[]`. Task 2, 3에서 이 컴포넌트를 `import GenerationProgress from '../components/GenerationProgress'`로 가져와 `<GenerationProgress stages={...} />` 형태로 사용한다.

- [ ] **Step 1: `GenerationProgress.jsx` 작성**

```jsx
import { useEffect, useState } from 'react';
import './GenerationProgress.css';

const STAGE_THRESHOLDS_SEC = [0, 5, 15, 30];
const MAX_PERCENT = 92;
const CURVE_TAU_SEC = 20;
const TICK_MS = 200;

export default function GenerationProgress({ stages }) {
  const [elapsedMs, setElapsedMs] = useState(0);

  useEffect(() => {
    const startedAt = Date.now();
    const intervalId = setInterval(() => {
      setElapsedMs(Date.now() - startedAt);
    }, TICK_MS);
    return () => clearInterval(intervalId);
  }, []);

  const elapsedSec = elapsedMs / 1000;
  const percent = MAX_PERCENT * (1 - Math.exp(-elapsedSec / CURVE_TAU_SEC));
  const stageIndex = STAGE_THRESHOLDS_SEC.filter((threshold) => elapsedSec >= threshold).length - 1;

  return (
    <div className="gen-progress">
      <div className="gen-progress-track">
        <div className="gen-progress-fill" style={{ width: `${percent}%` }} />
      </div>
      <p className="gen-progress-label">{stages[stageIndex]}</p>
    </div>
  );
}
```

- [ ] **Step 2: `GenerationProgress.css` 작성**

```css
.gen-progress {
  padding: 60px 0;
  text-align: center;
}

.gen-progress-track {
  width: 100%;
  max-width: 320px;
  height: 4px;
  margin: 0 auto;
  background-color: #e5e5e5;
  border-radius: 4px;
  overflow: hidden;
}

.gen-progress-fill {
  height: 100%;
  background-color: #1a1a1a;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.gen-progress-label {
  margin-top: 12px;
  font-size: 14px;
  color: #666666;
}
```

- [ ] **Step 3: 독립 동작 확인**

이 컴포넌트는 아직 어디서도 쓰이지 않으므로 이 단계에서는 문법 오류만 확인한다.

Run: `npm run lint`
Expected: `src/components/GenerationProgress.jsx`/`.css` 관련 에러 없음 (경고는 무관).

- [ ] **Step 4: Commit**

```bash
git add src/components/GenerationProgress.jsx src/components/GenerationProgress.css
git commit -m "feat: 가짜 진행률 표시 GenerationProgress 컴포넌트 추가"
```

---

### Task 2: CaseCompare.jsx에 연동

**Files:**
- Modify: `src/pages/CaseCompare.jsx:1-8` (import, 상수 추가)
- Modify: `src/pages/CaseCompare.jsx:99` (로딩 분기 교체)

**Interfaces:**
- Consumes: Task 1의 `GenerationProgress({ stages: string[] })`.

- [ ] **Step 1: import 및 상수 추가**

`src/pages/CaseCompare.jsx` 상단을 다음과 같이 바꾼다(기존 1~8번째 줄):

```jsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GenerationProgress from '../components/GenerationProgress';
import { getWinLossComparison } from '../api/caseApi';
import './CaseCompare.css';

const GUIDE_ITEMS = ['사건 발생 시점', '사건 경위', '상대방과의 관계', '금액/계약 등 주요 조건', '현재 분쟁 상황', '궁금한 점'];

const COMPARE_STAGES = [
  '사건 쟁점 분석 중...',
  '관련 판례 검색 중...',
  '승소·패소 판례 비교 중...',
  '비교표 구성 중...',
];
```

(기존 `INPUT_PLACEHOLDER`, `COMPARE_ROWS`, `formatDate` 등 이후 코드는 그대로 둔다.)

- [ ] **Step 2: 로딩 분기 교체**

기존:
```jsx
{status === 'loading' && <p className="compare-status">비교표를 생성하는 중입니다...</p>}
```

변경 후:
```jsx
{status === 'loading' && <GenerationProgress stages={COMPARE_STAGES} />}
```

- [ ] **Step 3: 브라우저 수동 검증**

Run: `npm run dev`

1. `/compare` 화면으로 이동, 사건 상황 입력 후 "비교표 생성" 클릭.
2. 로딩 중 바가 0에서부터 부드럽게 차오르는지 확인.
3. 5초, 15초, 30초 시점에 문구가 각각 "관련 판례 검색 중...", "승소·패소 판례 비교 중...", "비교표 구성 중..."로 바뀌는지 확인(콘솔에 에러 없어야 함).
4. 응답이 오면 바/문구가 사라지고 비교표 결과 화면으로 정상 전환되는지 확인.

Expected: 위 4가지 모두 정상 동작, 브라우저 콘솔에 에러 없음.

- [ ] **Step 4: Commit**

```bash
git add src/pages/CaseCompare.jsx
git commit -m "feat: 비교표 생성 화면에 가짜 진행률 표시 적용"
```

---

### Task 3: CaseIrac.jsx에 연동

**Files:**
- Modify: `src/pages/CaseIrac.jsx:1-7` (import, 상수 추가)
- Modify: `src/pages/CaseIrac.jsx:203-211` (로딩/idle 분기 교체)

**Interfaces:**
- Consumes: Task 1의 `GenerationProgress({ stages: string[] })`.

- [ ] **Step 1: import 및 상수 추가**

`src/pages/CaseIrac.jsx` 상단을 다음과 같이 바꾼다(기존 1~6번째 줄):

```jsx
import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import GenerationProgress from '../components/GenerationProgress';
import { getIracReport, saveIracReport } from '../api/caseApi';
import './CaseIrac.css';

const IRAC_STAGES = [
  '사실관계 파악 중...',
  '법적 쟁점 정리 중...',
  '관련 법리 적용 분석 중...',
  '결론 및 전략 도출 중...',
];
```

(이후 `buildSections` 함수 등은 그대로 둔다.)

- [ ] **Step 2: 로딩/idle 분기 교체**

기존:
```jsx
  if (status === 'loading' || status === 'idle') {
    return (
      <div className="irac-page">
        <Navbar />
        <p className="irac-status">불러오는 중입니다...</p>
        <Footer />
      </div>
    );
  }
```

변경 후:
```jsx
  if (status === 'loading' || status === 'idle') {
    return (
      <div className="irac-page">
        <Navbar />
        <GenerationProgress stages={IRAC_STAGES} />
        <Footer />
      </div>
    );
  }
```

- [ ] **Step 3: 브라우저 수동 검증**

Run: `npm run dev`

1. `/compare`에서 비교표 생성까지 마친 뒤 "IRAC 전략 리포트 생성" 클릭해 `/irac`으로 이동.
2. 로딩 중 바가 0에서부터 부드럽게 차오르는지 확인.
3. 5초, 15초, 30초 시점에 문구가 각각 "법적 쟁점 정리 중...", "관련 법리 적용 분석 중...", "결론 및 전략 도출 중..."로 바뀌는지 확인.
4. 응답이 오면 바/문구가 사라지고 IRAC 리포트 결과 화면으로 정상 전환되는지 확인.
5. `/irac`에 `location.state` 없이 직접 진입(가드 분기)했을 때는 영향 없는지 확인 — 이 경로는 `hasComparisonInputs`가 false라 로딩 분기 자체를 안 타므로 그대로여야 함.

Expected: 위 5가지 모두 정상 동작, 브라우저 콘솔에 에러 없음.

- [ ] **Step 4: Commit**

```bash
git add src/pages/CaseIrac.jsx
git commit -m "feat: IRAC 리포트 생성 화면에 가짜 진행률 표시 적용"
```
