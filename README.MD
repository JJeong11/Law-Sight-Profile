# **⚖️ Law-Sight**
AI 법률 분석 서비스

자연어 사건을 판례와 비교해 핵심 쟁점과 
사용자 사건 중심의 유·불리 요소 분석

- 팀 구성 | 4명
- 담당 역할 | 백엔드 개발
- 원본 저장소 | [USW-Random-Chat/JavaSpring](https://github.com/USW-Random-Chat/JavaSpring)

### ⛏ 사용한 기술

![Python](https://img.shields.io/badge/Python-3.x-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_DB-6C4CE3)
![BM25](https://img.shields.io/badge/BM25-Search-5C6BC0)
![KoSBERT](https://img.shields.io/badge/KoSBERT-Embedding-8E44AD)
![GPT-4o](https://img.shields.io/badge/OpenAI-GPT--4o-412991)
![AWS EC2](https://img.shields.io/badge/AWS-EC2-FF9900)
![Nginx](https://img.shields.io/badge/Nginx-Web_Server-009639)
![Uvicorn](https://img.shields.io/badge/Uvicorn-ASGI_Server-4051B5)

## 배경과 목적

**높은 변호사 선임 비용과 어려운 판결문**

### 배경
- 반 사용자가 자신의 사건에 필요한 법률 정보를
이해하고 적용하기 어렵다는 문제에서 출발했습니다.
### 목적
- 전문적인 법률 정보를 낮은 비용으로 쉽고 빠르게 제공합니다.

## 🖼 실행 화면



## 주요 기능

- 판례 검색 — 자연어 검색, 판례 상세 조회 및 AI 요약
- 승소·패소 비교표 — 사건 상황 입력 후 쟁점별 인정·불인정 판례 비교
- 사용자 사건 분석 — 사실관계·쟁점·법리·유불리 요소·예상 판단 제공
- 법률용어 챗봇 — 쉬운 용어 설명과 대화 맥락을 반영한 후속 질문 지원
- 보관함 — 분석 결과 저장·조회·삭제 및 PDF 내보내기

## **📌 담당 역할** | AI 백엔드 개발
Python·FastAPI 기반 AI 백엔드 개발을 담당했습니다. 사용자가 입력한 사건을 분석해 핵심 법률 쟁점을 추출하고, 관련 판례를 검색·비교하여 사용자 사건의 유리한 점과 불리한 점을 제공하는 기능을 구현했습니다.

- **사건 요약 및 핵심 쟁점 추출**  
  - 사용자가 자연어로 입력한 사건을 LLM으로 분석
  - 사건의 전체 내용 2~3문장 요약, 분석에 필요한 핵심 법률 쟁점을 추출
  - 추출 결과를 사건 요약·쟁점명·쟁점 설명·중요도의 JSON 구조화

- **관련 판례 검색 및 인정·불인정 분류**  
  - 학교 이메일 인증 여부를 회원가입 흐름에 연결하고,
  인증된 사용자만 아이디 찾기 메일을 받을 수 있도록 구현했습니다.

  - **이메일 인증 기반 회원가입 흐름 설계**  
  이메일 인증 전에는 가입 정보를 임시로 보관하고, 인증을 완료한 뒤 정식 회원으로 등록하는 흐름을 설계했습니다.
  임시 회원 정보의 저장소로 Redis를 제안했습니다.

- **JWT 인증 오류 및 공통 응답 처리**  
  Access Token 만료, Refresh Token 만료·불일치 등 오류 상황을 구분하고,
  전역 예외 처리로 공통 오류 응답 형식을 적용했습니다.

- **Spring Boot 기반 데이터 접근 및 예외 처리**
  - **JPA 더티 체킹** — 학교 이메일 인증 완료 시 트랜잭션 내에서 회원의 인증 상태를 변경해,
    별도의 `save()` 호출 없이 DB에 반영했습니다.
  - **Spring AOP** — Repository 계층에서 발생하는 JPA 예외를 Spring의 `DataAccessException`으로 변환하고,
     전역 예외 처리에서 공통 오류 응답을 반환하도록 구현했습니다.

## 👍 INSIGHT 👍 
1. 실시간 기능은 성공 경로보다 상태 전이와 실패 조건을 먼저 설계해야 합니다.

2. JPA는 트랜잭션과 영속성 컨텍스트를 함께 이해해야 안정적으로 사용할 수 있다.









## **시스템 전체 흐름**  

본 시스템은 사용자 입력 -> FastAPI API호출 -> IRAC Service 연동 -> IRAC 3STAGE CHAIN -> Hybrid Retriever -> LLM -> 결과 반환 흐름으로 작동합니다

IRAC_Services에서 전체 분석 흐름을 orchestration하고 stage1~3 실행 순서를 관리합니다. 사실상 프로그램의 중심 로직입니다.

실제 'AI 분석'은 IRAC CHAIN 내부에서 일어납니다. llm_services 에서 OpenAI API호출하여 요약 비교 전략 생성 등 대부분의 기능을 담당합니다.

Hybrid Search(retrievers)에서 검색 기능을 담당하고 있습니다. BM25 키워드 검색, FAISS 벡터 검색으로 Hybrid Search 수행합니다.

embedding_services에서 텍스트에서 벡터 변환이 이뤄지며 FAISS에 입력될 실제 데이터를 생성합니다. RAG구조의 핵심 로직입니다.      

## **협업 관련**  

백엔드에 거의 대부분의 기능이 쏠려있습니다. 하지만 프론트엔드에 직접적으로 연결되는 부분, 데이터 전처리 파이프라인(scripts파일), 데이터베이스 접근 로직(repositories파일) 등은 막 수정하기 어렵습니다. 백엔드에서 무조건 담당해야 하는 핵심 부분은 IRAC Service, IRAC stage(1~3) HybridRetriever(하이브리드 검색 로직), LLM(GPT-4o 연동)입니다.

백엔드 핵심 부분에서 시스템 흐름이나 로직이 깨지면 시스템 전체가 동작하지 않습니다. 개발 과정에서 뭔가 실행이 안 된다거나, 혹은 결과값이 이상하게 출력된다면 보통 제 파트에서 문제가 발생했을 가능성이 큽니다.

프론트엔드 연결 부분은 API 스펙에 크게 의존합니다. 엔드포인트 변경 시 말씀해주시면 감사하겠습니다.

데이터 전처리 결과는 backend/data경로로 관리됩니다. 수정사항 있을 시 말씀해주시면 감사하겠습니다.

---

# 업데이트 (2026-06-22 기준)

### *본 코드는 실제 판례 데이터(3,503건)로 동작하는 MVP이며, 일부 항목은 아직 튜닝되지 않은 상태입니다.*

## **프레임 설계 현황**

FastAPI 기반 API 구조가 설계되어 있고, DB는 SQLite에서 PostgreSQL로 전환 완료되었습니다. Retriever는 BM25와 Chroma(벡터 검색)의 하이브리드 구조이며, Score 정규화는 아직 적용되지 않아 단순 가중합 계산입니다. 추후 정규화 과정을 추가할 예정입니다.

임베딩 모델은 KoBERT 계열이 아니라 가볍고 빠른 MiniLM(`sentence-transformers/all-MiniLM-L6-v2`)을 사용 중입니다. 추후 한국어 특화 모델로 교체 예정입니다.

벡터 검색 엔진은 FAISS에서 Chroma로 전환되었습니다. 일전 회의에서 설명드렸던 것처럼 MVP 모델에서는 Elasticsearch를 사용하지 않고 BM25 + Chroma 기반 하이브리드 검색을 진행하고 있습니다.

## **시스템 전체 흐름**

본 시스템은 사용자 입력 -> FastAPI API호출 -> IRAC Service 연동 -> IRAC 3STAGE CHAIN -> Hybrid Retriever -> LLM -> 결과 반환 흐름으로 작동합니다

IRAC_Services에서 전체 분석 흐름을 orchestration하고 stage1~3 실행 순서를 관리합니다. 사실상 프로그램의 중심 로직입니다.

실제 'AI 분석'은 IRAC CHAIN 내부에서 일어납니다. llm_services 에서 OpenAI API(GPT-4o)를 호출하여 요약 비교 전략 생성 등 대부분의 기능을 담당합니다.

Hybrid Search(retrievers)에서 검색 기능을 담당하고 있습니다. BM25 키워드 검색, Chroma 벡터 검색으로 Hybrid Search 수행합니다.

embedding_services에서 텍스트에서 벡터 변환이 이뤄지며 Chroma에 입력될 실제 데이터를 생성합니다. RAG구조의 핵심 로직입니다.

## **데이터 / 인프라 현황 (2026-06-22 기준)**

| 항목 | 값 |
|------|-----|
| 판례 수 (CASE_) | 3,503건 |
| 판결문 수 (JUDGMENT) | 3,503건 (1:1 정합, 중복 제거 완료) |
| DB 엔진 | PostgreSQL |
| 벡터/키워드 인덱스 | Chroma + BM25, 총 7,501 문서/청크 |
| admin_indexing 페이지 | 숨김 처리 (`_3_admin_indexing.py`) |

상세 변경 이력은 `LawSight_프로젝트_현황_20260614.md` 참고 (해당 문서는 2026-06-14 시점, 2,012건 기준으로 작성되어 일부 수치가 위 표보다 이전 값입니다).

## **협업 관련**

백엔드에 거의 대부분의 기능이 쏠려있습니다. 하지만 프론트엔드에 직접적으로 연결되는 부분, 데이터 전처리 파이프라인(scripts파일), 데이터베이스 접근 로직(repositories파일) 등은 막 수정하기 어렵습니다. 백엔드에서 무조건 담당해야 하는 핵심 부분은 IRAC Service, IRAC stage(1~3) HybridRetriever(하이브리드 검색 로직), LLM(GPT-4o 연동)입니다.

백엔드 핵심 부분에서 시스템 흐름이나 로직이 깨지면 시스템 전체가 동작하지 않습니다. 개발 과정에서 뭔가 실행이 안 된다거나, 혹은 결과값이 이상하게 출력된다면 보통 제 파트에서 문제가 발생했을 가능성이 큽니다.

프론트엔드 연결 부분은 API 스펙에 크게 의존합니다. 엔드포인트 변경 시 말씀해주시면 감사하겠습니다.

데이터 전처리 결과는 backend/data경로로 관리됩니다. 수정사항 있을 시 말씀해주시면 감사하겠습니다.
