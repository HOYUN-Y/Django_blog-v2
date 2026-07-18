<p align="center">
  <img src="static/img/logo-navy.svg" alt="def hy() 로고" width="300">
</p>

<p align="center">
  <a href="https://devprofessional.xyz"><strong>🌐 라이브 사이트 — devprofessional.xyz</strong></a>
</p>

# 포트폴리오 블로그 (Django)

데이터 분석 · AI · 풀스택 개발을 소개하기 위한 **개인 포트폴리오 + 블로그 사이트**입니다.
이력서형 소개 페이지, 프로젝트·기술 글 아카이브, 자료실, 그리고 포트폴리오 내용을
근거로 답하는 RAG 챗봇을 하나의 Django 프로젝트로 직접 설계·구현했습니다.

> **이 저장소는 공개용(로컬 실행 전용) 코드입니다.**
> 실제 서비스는 별도 프라이빗 저장소에서 **Vercel + Neon(PostgreSQL) + Cloudinary**
> 스택으로 배포·운영 중이며([devprofessional.xyz](https://devprofessional.xyz)),
> 이 공개본은 그 코드에서 배포 인프라 의존성과 개인정보를 걷어내고
> **`python manage.py runserver`로 바로 돌아가도록** 정리한 버전입니다.
> (배포 구조 설명은 아래 [배포 구조](#배포-구조-실서비스-기준) 참고)

---

## 왜 만들었나

- **한 링크로 나를 설명한다** — 이력서, 프로젝트 상세, 기술 블로그, 열람용 자료(이력서·자격증
  PDF)를 각각 흩어두지 않고 한 사이트에 모아, 링크 하나로 공유할 수 있게 했습니다.
- **읽는 사람이 직접 물어볼 수 있다** — 페이지를 다 읽지 않아도, RAG 챗봇에게
  "주요 프로젝트가 뭐예요?", "어떤 기술을 쓰나요?"처럼 물으면 사이트 안의 실제 내용을
  근거로 답합니다. 근거가 없는 내용은 지어내지 않도록 프롬프트로 제약했습니다.
- **직접 다 만든다** — 프레임워크형 블로그 서비스에 얹는 대신, 모델·뷰·템플릿·검색·보안까지
  Django로 처음부터 구현해 풀스택 역량 자체를 결과물로 보여주는 것이 목표입니다.

---

## 페이지 구조

| 경로 | 페이지 | 설명 |
|------|--------|------|
| `/` | 홈 · 소개 | 프로필, 역량 레이더(육각형), 경력·활동 타임라인, 주요 프로젝트를 한 화면에 통합 |
| `/about/` | 소개 상세 | 프로필·바이오 상세 |
| `/posts/` | 블로그 목록 | 프로젝트(work)·기술 글(post)을 종류·카테고리·검색으로 필터 |
| `/posts/<slug>/` | 글 상세 | 마크다운 본문(다이어그램·코드블록·표·이미지), 공유 |
| `/portfolio/` | 이력서형 포트폴리오 | 학력·스킬·수상·자격·프로젝트·어학·연락처를 담은 원페이지. 고정 네이비 사이드바 |
| `/portfolio/projects/<slug>/` | 프로젝트 상세 | 프로젝트별 1페이지 상세 (블로그와 동일한 마크다운 에디터 재사용) |
| `/archive/` | 자료실 | 이력서·자격증·프로젝트 파일 열람 (자료별 개별 비밀번호, PDF 스트리밍) |
| `/chatbot/` | RAG 챗봇 | 포트폴리오 내용 기반 질의응답, 추천 질문 칩 |
| `/colophon/` | 사이트 소개 | 이 사이트가 어떻게 만들어졌는지(기술 스택·구조·RAG 흐름) 정리 |
| `/login/` · `/admin-dashboard/` | 관리자 | 로그인 후 포스트·프로필·역량·경력·챗봇 편집 허브 |

**다크모드 기본 · 모바일 전용 화면** — 다크/라이트 토글을 지원하고, 모바일 폭(≤640/760px)에서는
반응형으로 전용 컴포넌트(우측 드로어 내비, 몰입형 상세, 챗봇 팝업 바텀시트)로 전환합니다.
단일 URL·단일 템플릿으로 데스크톱 레이아웃도 그대로 보존합니다.

---

## Django 앱 구성

5개 앱으로 관심사를 분리했습니다.

```
config/     # 설정, URL 라우팅, WSGI
core/       # 홈·소개·연락처·로그인·관리자 대시보드
  └ signals.py   # 프로필·역량·경력 변경 시 RAG 문서 자동 동기화
posts/      # 블로그/프로젝트 포스트 (Category·Tag·Attachment)
  ├ signals.py   # 포스트 저장·삭제 시 RAG 문서 자동 동기화
  └ rag_text.py  # 검색 인덱싱 전 SVG/HTML/코드펜스 정제
archive/    # 자료실 (문서별 비밀번호 해시, PDF 세션검증 스트리밍)
chatbot/    # RAG 챗봇 (ChatDocument·Session·Log·Setting)
  └ management/commands/rebuild_rag.py  # RAG 문서 전체 재구축
portfolio/  # 이력서형 포트폴리오 페이지 (관리자 편집)
templates/  # HTML 템플릿
static/     # CSS·JS·이미지
```

---

## 기술 스택

| 구분 | 기술 |
|------|------|
| Backend | Django 6, Python 3.12 |
| Frontend | Vanilla JS, 커스텀 CSS, EasyMDE(마크다운 에디터) |
| DB | SQLite (이 공개본) / PostgreSQL (실서비스) |
| AI | OpenAI GPT-4o-mini, 키워드 기반 RAG, Django Signal 자동 동기화 |

---

## 로컬 실행

이 공개본은 별도 인프라 없이 로컬에서 바로 실행됩니다. DB는 SQLite, 미디어는 로컬 디스크(`media/`)를
사용하며, OpenAI 키가 없어도 챗봇 응답만 비활성화될 뿐 나머지 기능은 모두 동작합니다.

```bash
git clone https://github.com/HOYUN-Y/Django_blog-v2.git
cd Django_blog-v2

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # 그대로 둬도 로컬 실행 가능 (전부 옵션)

python manage.py migrate         # SQLite 생성 + 예시 포트폴리오 시드
python manage.py seed_dummy      # (선택) 블로그 더미 글·카테고리·태그 채우기
python manage.py runserver
```

브라우저에서 http://127.0.0.1:8000 접속.

관리자 페이지(포스트·프로필 편집)를 쓰려면 계정을 만드세요.

```bash
python manage.py createsuperuser
```

### 챗봇을 실제로 쓰려면

`.env`의 `OPENAI_API_KEY`에 OpenAI 키를 넣으면 RAG 챗봇이 활성화됩니다.
비워두면 챗봇 화면은 떠도 응답만 나오지 않습니다(다른 기능은 정상).

### 환경변수 (전부 옵션)

| 변수 | 설명 |
|------|------|
| `DEBUG` | 로컬 개발은 `True` 권장 (정적·미디어 서빙, 상세 에러 페이지). 기본 `False` |
| `SECRET_KEY` | 미지정 시 `DEBUG=True`에서 임시 개발용 키 자동 사용 |
| `OPENAI_API_KEY` | RAG 챗봇용. 비우면 챗봇 응답만 비활성화 |
| `CHATBOT_DAILY_CAP` | 챗봇 일일 OpenAI 호출 상한(전역, 기본 50 · 0이면 비활성) |

---

## RAG 챗봇 동작 방식

```
포스트 / 프로필 저장
      │  (Django Signal 자동 실행)
      ▼
ChatDocument 갱신 (검색용 지식 문서)
      │
      ▼
사용자 질문 → 키워드 검색 → 관련 문서 top-5 → GPT-4o-mini → 답변
```

- 글을 쓰거나 프로필을 수정하면 시그널이 검색용 문서(`ChatDocument`)를 자동 갱신하므로,
  지식 베이스를 손으로 관리할 필요가 없습니다.
- 검색은 **키워드 매칭 + 매칭 수 랭킹** 방식입니다(벡터 임베딩이 아님 — 현재 문서 규모에 충분).
- 시스템 프롬프트로 "제공된 문서에 없으면 모른다고 답하라"를 강제해 할루시네이션을 최소화합니다.

---

## 보안 · 봇 트래픽 대응

개인 사이트지만 공개 엔드포인트(챗봇·로그인·자료실)를 대상으로 한 자동화 트래픽을 가정하고 방어합니다.

- **챗봇 API** — CSRF 검증, Origin/Referer 허용목록, 허니팟 필드, 질문 길이 상한(300자),
  IP 기반 rate limit(5회/분·20회/시간), **비용 서킷 브레이커**(사이트 전체 일일 호출 상한 —
  IP를 바꿔가며 호출하는 분산 트래픽의 과금까지 방어, 초과 시 429)
- **로그인** — 브루트포스 rate limit(IP·아이디 기준), `next` 오픈 리다이렉트 방어, 로그아웃 POST 전용
- **자료실** — 문서 비밀번호 해시 저장(`make_password`), 접근 시도 rate limit, PDF 세션 검증 스트리밍
- **설정** — 프로덕션 `DEBUG=False` 기본, `SECRET_KEY` 미설정 시 기동 실패(fail-safe), HTTPS 하드닝(HSTS·Secure 쿠키·SSL 리다이렉트·nosniff)

보안 회귀 테스트:

```bash
python manage.py test chatbot core archive
```

---

## 배포 구조 (실서비스 기준)

이 공개본은 로컬 실행 전용이지만, **실제 서비스는 프라이빗 저장소에서 다음 구조로 배포·운영 중입니다**
([devprofessional.xyz](https://devprofessional.xyz) — 실제 운영 사이트).
코드는 비공개여도 운영 중인 사이트가 있으므로, 이 문서는 그 배포 방식을 기록으로 남깁니다.

```
GitHub push → Vercel 자동 빌드/배포
                    │
                    ├─ build.py → migrate (프로덕션 배포에서만)
                    ├─ Django 프리셋 → collectstatic → CDN(Whitenoise)
                    ▼
             Neon (PostgreSQL)      ← 데이터베이스
             Cloudinary             ← 미디어 파일(이미지·PDF)
```

- **Vercel** — GitHub 연동 자동 배포. 서버리스 환경이므로 rate-limit 카운터는 DatabaseCache에 저장.
- **Neon** — 서버리스 PostgreSQL. 로컬 SQLite와 동일 스키마.
- **Cloudinary** — 배포 환경은 파일시스템이 휘발성이므로 미디어(에디터 이미지·자료실 PDF)를 외부 스토리지에 저장.
  에디터 대용량 이미지는 브라우저→Cloudinary 직접 업로드(unsigned preset)로 Vercel 요청 본문 한도(~4.5MB)를 우회.
- 프리뷰 배포가 프로덕션 DB를 공유하므로, `build.py`는 `VERCEL_ENV`로 **프로덕션에서만** migrate하도록 게이트를 둡니다.

> 위 배포 전용 배선(Whitenoise·dj-database-url·psycopg2·Cloudinary)은 이 공개본에서 제거되었고,
> 데이터베이스는 SQLite, 미디어는 로컬 디스크로 고정되어 있습니다.

---

## 배경 — 이전 블로그에서 이어짐

이 프로젝트는 이전에 만든 첫 Django 블로그
**[Django-blog-public](https://github.com/HOYUN-Y/Django-blog-public)**
(운영: devprofessional.xyz)을 토대로, 구조를 다시 설계하고 포트폴리오·RAG 챗봇·모바일 전용 화면·
보안 계층을 더해 발전시킨 후속작입니다. 기본적인 Django 블로그 CRUD에서 출발해
"직접 만든 개인 브랜드 사이트"로 확장한 흐름을 함께 보면 이해가 쉽습니다.

---

<p align="center">
  <img src="static/img/logo-navy.svg" alt="def hy() 로고" width="150">
</p>

<p align="center">Made with Django · 개인 포트폴리오 프로젝트</p>
