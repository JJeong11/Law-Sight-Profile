# 가짜(시간 기반) 진행률 표시 — 설계 문서

## 배경

`승소·패소 비교표 생성`(CaseCompare)과 `IRAC 리포트 생성`(CaseIrac) 화면은 LLM 호출로 20~45초 이상 걸리지만, 현재는 로딩 중 텍스트 한 줄만 보여준다. 실제 진행률(%)은 프론트가 단일 blocking fetch로 응답을 기다리는 구조이고 백엔드에 SSE/스트리밍/job-status 엔드포인트가 없어 얻을 수 없다. 대신 경과 시간 기반으로 채워지는 가짜 progress bar + 단계별 문구 로테이션을 프론트에서만 구현하기로 함(실제 진행 상황과 무관해도 무방).

## 범위

- 적용 화면: `CaseCompare.jsx`(비교표 생성), `CaseIrac.jsx`(IRAC 리포트 생성) — 이 두 곳만. 판례 상세/검색 결과/보관함 등 다른 로딩 화면은 제외.
- 백엔드 변경 없음. 순수 프론트 타이머 기반.

## 컴포넌트

`src/components/GenerationProgress.jsx` (+ `GenerationProgress.css`) — 두 화면이 공용으로 사용하는 컴포넌트.

- Props: `stages: string[]` (문구 4개). 시간 임계값은 두 화면이 동일하게 쓰므로 컴포넌트 내부에 고정값으로 둔다: `[0, 5, 15, 30]`초.
- 내부 동작:
  - mount 시 `setInterval`(200ms)로 경과시간(ms)을 갱신, unmount 시 clear.
  - 채움 비율: `percent = 92 * (1 - e^(-경과초/20))`. 초반엔 빠르게 차오르다 92%에서 점근선처럼 멈춤(약 5초 지점 ~20%, 15초 ~48%, 30초 ~71%, 60초 ~87%, 이후 92%로 수렴). 실제 응답이 오면 로딩 분기 자체가 사라지며 컴포넌트가 언마운트되므로 100%로 스냅시키는 로직은 만들지 않는다.
  - 현재 단계 인덱스: 경과초가 임계값 배열의 각 값을 넘을 때마다 `stages` 배열의 다음 인덱스로 전환(0~5초=stage0, 5~15초=stage1, 15~30초=stage2, 30초 이후=stage3).
- 렌더:
  ```
  <div className="gen-progress">
    <div className="gen-progress-track">
      <div className="gen-progress-fill" style={{ width: `${percent}%` }} />
    </div>
    <p className="gen-progress-label">{stages[stageIndex]}</p>
  </div>
  ```
- 스타일: 얇은 바(높이 4px, 트랙 `#e5e5e5`, 채움 `#1a1a1a`, `border-radius` 적용, 최대 너비 320px, 가운데 정렬, `width` 트랜지션으로 매끄럽게). 문구는 기존 `.compare-status`/`.irac-status`와 동일한 타이포(14px, `#666666`), 바 아래 여백을 두고 중앙 정렬. 숫자 %는 표시하지 않는다.

## 단계별 문구

**CaseCompare** (`COMPARE_STAGES`):
1. 사건 쟁점 분석 중...
2. 관련 판례 검색 중...
3. 승소·패소 판례 비교 중...
4. 비교표 구성 중...

**CaseIrac** (`IRAC_STAGES`):
1. 사실관계 파악 중...
2. 법적 쟁점 정리 중...
3. 관련 법리 적용 분석 중...
4. 결론 및 전략 도출 중...

## 화면 연동

- `CaseCompare.jsx`: 파일 상단에 `COMPARE_STAGES` 상수 추가. `status === 'loading'` 분기의 `<p className="compare-status">비교표를 생성하는 중입니다...</p>`를 `<GenerationProgress stages={COMPARE_STAGES} />`로 교체.
- `CaseIrac.jsx`: 파일 상단에 `IRAC_STAGES` 상수 추가. `status === 'loading' || status === 'idle'` 분기의 `<p className="irac-status">불러오는 중입니다...</p>`를 `<GenerationProgress stages={IRAC_STAGES} />`로 교체.

## 예외 처리

- 92% 캡을 넘어서도 응답이 오지 않으면 마지막 단계 문구 + 92% 상태로 계속 대기. 정확성을 보장할 필요가 없다고 이미 합의됨.
- 에러 발생 시(`status === 'error'`)에는 기존처럼 로딩 분기가 사라지고 에러 메시지로 교체되므로 `GenerationProgress`가 자연히 언마운트되어 별도 처리가 필요 없다.

## 검증 계획

- 개발 서버에서 두 생성 플로우를 실제로 실행해 바가 부드럽게 차오르는지, 5초/15초/30초 지점에서 문구가 바뀌는지 확인.
- 완료(성공/에러) 시 로딩 분기가 사라지며 `setInterval`이 cleanup되어 누수 없이 정리되는지 확인.
