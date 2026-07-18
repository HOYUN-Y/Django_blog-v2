"""로컬 개발용 더미 데이터 시드.

사용법:
    python manage.py seed_dummy           # 없는 항목만 추가(멱등)
    python manage.py seed_dummy --fresh   # 더미 관련 데이터 비우고 새로 채움

주의: 로컬 개발 전용이다. 프로덕션(DEBUG=False)에서는 실행을 거부한다.
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.models import Experience, MarqueeKeyword, Profile, Skill
from posts.models import Category, Post, Tag


class Command(BaseCommand):
    help = "로컬 개발용 더미 데이터를 채운다."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fresh",
            action="store_true",
            help="기존 더미 데이터(포스트·카테고리·태그·프로필·역량·경력·키워드)를 비우고 새로 채운다.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "DEBUG=False 상태에서는 시드를 거부합니다. 로컬 개발 환경에서만 실행하세요."
            )

        if options["fresh"]:
            self.stdout.write("기존 더미 데이터를 삭제합니다…")
            Post.objects.all().delete()
            Tag.objects.all().delete()
            Category.objects.all().delete()
            Profile.objects.all().delete()
            Skill.objects.all().delete()
            Experience.objects.all().delete()
            MarqueeKeyword.objects.all().delete()

        self._seed_profile()
        self._seed_skills()
        self._seed_experience()
        self._seed_marquee()
        categories = self._seed_categories()
        tags = self._seed_tags()
        self._seed_posts(categories, tags)

        self.stdout.write(self.style.SUCCESS("\n✅ 더미 데이터 시드 완료!"))
        self.stdout.write(
            f"   카테고리 {Category.objects.count()} · 태그 {Tag.objects.count()} · "
            f"포스트 {Post.objects.count()} (포트폴리오 {Post.objects.filter(kind='work').count()} / "
            f"블로그 {Post.objects.filter(kind='post').count()})"
        )
        self.stdout.write(
            f"   프로필 {Profile.objects.count()} · 역량 {Skill.objects.count()} · "
            f"경력 {Experience.objects.count()} · 마퀴 {MarqueeKeyword.objects.count()}"
        )
        self.stdout.write(
            self.style.WARNING(
                "\n관리자 계정이 필요하면 직접 만드세요:  python manage.py createsuperuser"
            )
        )

    # ── Profile ─────────────────────────────────────────────
    def _seed_profile(self):
        Profile.objects.update_or_create(
            name="류호윤",
            defaults=dict(
                name_en="Hoyun Ryu",
                role="데이터 분석 · AI · 풀스택 개발",
                tagline="데이터로 문제를 정의하고, AI로 해결합니다.",
                summary="공공데이터와 LLM을 엮어 실제로 쓰이는 서비스를 만드는 것을 좋아합니다.",
                bio=(
                    "부동산·금융 도메인 데이터를 다루며 분석과 자동화를 병행해 왔습니다. "
                    "최근에는 RAG 기반 챗봇과 Text-to-SQL 파이프라인을 직접 설계·배포했습니다."
                ),
                email="hoyun0131@example.com",
                location="Seoul, Korea",
                github_url="https://github.com/HOYUN-Y",
                linkedin_url="https://linkedin.com/in/example",
            ),
        )

    # ── Skills ──────────────────────────────────────────────
    def _seed_skills(self):
        rows = [
            ("data", "데이터 분석", "Data Analysis", 88, "Pandas · SQL · 시각화", 1),
            ("ai", "인공지능", "AI / LLM", 82, "RAG · 프롬프트 · 파인튜닝", 2),
            ("dev", "개발", "Development", 78, "Django · Next.js · API", 3),
            ("realestate", "부동산", "Real Estate", 70, "청약 · 실거래 데이터", 4),
            ("finance", "금융", "Finance", 65, "정량 분석 · 리포팅", 5),
            ("marketing", "마케팅", "Marketing", 55, "그로스 · 퍼널 분석", 6),
        ]
        for key, label, label_en, value, note, order in rows:
            Skill.objects.update_or_create(
                key=key,
                defaults=dict(label=label, label_en=label_en, value=value, note=note, order=order),
            )

    # ── Experience ──────────────────────────────────────────
    def _seed_experience(self):
        rows = [
            ("education", "2018-2022", "OO대학교 경제학 학사", "데이터·계량경제 트랙 이수", 1),
            ("career", "2022-2024", "OO컴퍼니 데이터 분석가", "대시보드 구축 및 KPI 리포팅 자동화", 2),
            ("career", "2024-현재", "프리랜서 · 개인 프로젝트", "RAG 챗봇·청약 데이터 서비스 개발", 1),
            ("certification", "2023", "SQLD (SQL 개발자)", "한국데이터산업진흥원", 1),
            ("certification", "2023", "ADsP (데이터 분석 준전문가)", "한국데이터산업진흥원", 2),
            ("award", "2024", "OO 공모전 우수상", "공공데이터 활용 아이디어 부문", 1),
            ("activity", "2023-2024", "데이터 스터디 운영", "주간 논문·프로젝트 리뷰", 1),
        ]
        for exp_type, year, title, desc, order in rows:
            Experience.objects.update_or_create(
                exp_type=exp_type,
                year=year,
                title=title,
                defaults=dict(description=desc, order=order, is_active=True),
            )

    # ── Marquee ─────────────────────────────────────────────
    def _seed_marquee(self):
        rows = [
            ("PYTHON", False, 1),
            ("PANDAS", False, 2),
            ("RAG", True, 3),
            ("DJANGO", False, 4),
            ("SQL", False, 5),
            ("OPENAI", True, 6),
            ("NEXT.JS", False, 7),
            ("DATA", True, 8),
        ]
        for text, highlight, order in rows:
            MarqueeKeyword.objects.update_or_create(
                text=text,
                defaults=dict(is_highlight=highlight, order=order, is_active=True),
            )

    # ── Categories ──────────────────────────────────────────
    def _seed_categories(self):
        rows = [
            ("data", "Data", 1),
            ("ai", "AI", 2),
            ("dev", "Dev", 3),
            ("realestate", "Real Estate", 4),
            ("finance", "Finance", 5),
            ("trend", "Trend", 6),
        ]
        result = {}
        for key, label, order in rows:
            obj, _ = Category.objects.update_or_create(
                key=key, defaults=dict(label=label, order=order)
            )
            result[key] = obj
        return result

    # ── Tags ────────────────────────────────────────────────
    def _seed_tags(self):
        names = [
            "Python", "Django", "Pandas", "RAG", "OpenAI", "SQL",
            "Next.js", "데이터분석", "청약", "자동화", "시각화", "LLM",
        ]
        result = {}
        for n in names:
            obj, _ = Tag.objects.get_or_create(name=n)
            result[n] = obj
        return result

    # ── Posts ───────────────────────────────────────────────
    def _seed_posts(self, cats, tags):
        posts = [
            dict(
                title="청약 인사이트 대시보드",
                title_en="Subscription Insight Dashboard",
                kind="work", category="realestate", grad="pg-a",
                featured=True, read_time="프로젝트",
                tags=["Next.js", "청약", "OpenAI", "데이터분석"],
                github_url="https://github.com/HOYUN-Y",
                excerpt="공공API 청약 데이터를 실시간 수집·시각화하고 Text-to-SQL AI 챗봇으로 자연어 질의를 지원합니다.",
                content=(
                    "## 개요\n\n"
                    "전국 아파트 청약 데이터를 공공 API로 수집해 실시간 대시보드로 시각화한 프로젝트입니다.\n\n"
                    "## 핵심 기능\n\n"
                    "- 청약 경쟁률·분양가 추이 시각화\n"
                    "- **Text-to-SQL** 자연어 질의 (\"강남구 3억 이하 청약 알려줘\")\n"
                    "- 지역·평형별 필터링\n\n"
                    "## 기술 스택\n\n"
                    "`Next.js 14` · `Turso` · `OpenAI GPT-4o-mini`\n\n"
                    "> 데이터 수집부터 시각화, AI 질의까지 전 과정을 직접 설계했습니다."
                ),
            ),
            dict(
                title="Gmail 자동화 대시보드",
                title_en="Gmail Automation Dashboard",
                kind="work", category="dev", grad="pg-b",
                featured=True, read_time="프로젝트",
                tags=["자동화", "Next.js", "Python"],
                excerpt="메일을 자동 분류·중요도 스코어링하고 업무 파이프라인으로 연결하는 자동화 대시보드입니다.",
                content=(
                    "## 문제\n\n"
                    "매일 쏟아지는 메일을 수동으로 분류하는 데 시간이 많이 들었습니다.\n\n"
                    "## 해결\n\n"
                    "Gmail API로 메일을 가져와 규칙·LLM 기반으로 분류하고, "
                    "중요도를 점수화해 Google Sheets 업무 보드에 자동 반영합니다.\n\n"
                    "## 결과\n\n"
                    "- 메일 분류 시간 **80% 절감**\n"
                    "- 놓치는 중요 메일 0건"
                ),
            ),
            dict(
                title="AI 영상 자동 제작 파이프라인",
                title_en="AI Video Generation Pipeline",
                kind="work", category="ai", grad="pg-c",
                featured=True, read_time="프로젝트",
                tags=["LLM", "자동화", "OpenAI"],
                excerpt="웹검색부터 씬 설계, TTS, MP4 렌더링까지 전 과정을 AI로 자동화해 10분 만에 영상을 만듭니다.",
                content=(
                    "## 파이프라인\n\n"
                    "1. 웹검색으로 주제 리서치\n"
                    "2. 씬 설계 및 스크립트 생성\n"
                    "3. TTS 음성 합성\n"
                    "4. MP4 렌더링\n\n"
                    "전체 과정이 사람 개입 없이 **10분 내** 완료됩니다.\n\n"
                    "`Claude` · `ElevenLabs` · `GSAP`"
                ),
            ),
            dict(
                title="RAG 챗봇, 할루시네이션을 줄이는 방법",
                title_en="Reducing Hallucination in RAG Chatbots",
                kind="post", category="ai", grad="pg-d",
                featured=False, read_time="8 min",
                tags=["RAG", "LLM", "OpenAI"],
                excerpt="검색 기반 생성에서 근거 없는 답변을 줄이기 위해 실제로 적용한 프롬프트·검색 전략을 정리했습니다.",
                content=(
                    "## RAG의 함정\n\n"
                    "문서를 잘 검색해도, 모델이 문맥에 없는 내용을 지어내는 경우가 있습니다.\n\n"
                    "## 적용한 방법\n\n"
                    "1. **근거 강제 프롬프트** — \"제공된 문서에 없으면 모른다고 답하라\"\n"
                    "2. 검색 결과 상위 k개의 **출처를 응답에 표기**\n"
                    "3. 키워드 매칭 + 임계값으로 관련 없는 문서 컷\n\n"
                    "## 배운 점\n\n"
                    "검색 품질이 8할입니다. 모델을 바꾸기 전에 검색부터 손보세요."
                ),
            ),
            dict(
                title="Pandas로 부동산 실거래가 정제하기",
                title_en="Cleaning Real Estate Data with Pandas",
                kind="post", category="data", grad="pg-e",
                featured=False, read_time="6 min",
                tags=["Pandas", "Python", "데이터분석", "청약"],
                excerpt="지저분한 실거래가 원본을 분석 가능한 형태로 만드는 전처리 루틴을 단계별로 소개합니다.",
                content=(
                    "## 원본의 문제\n\n"
                    "- 면적이 '84.99㎡' 문자열로 섞임\n"
                    "- 거래일이 여러 포맷\n"
                    "- 결측·중복 다수\n\n"
                    "## 전처리 순서\n\n"
                    "```python\n"
                    "df['area'] = df['area'].str.extract(r'([0-9.]+)').astype(float)\n"
                    "df['date'] = pd.to_datetime(df['date'], errors='coerce')\n"
                    "df = df.drop_duplicates().dropna(subset=['price'])\n"
                    "```\n\n"
                    "정제 후 평당가·월별 추이 분석이 훨씬 수월해집니다."
                ),
            ),
            dict(
                title="Django 시그널로 검색 인덱스 자동 동기화하기",
                title_en="Auto-syncing Search Index with Django Signals",
                kind="post", category="dev", grad="pg-a",
                featured=False, read_time="7 min",
                tags=["Django", "Python", "자동화"],
                excerpt="포스트를 저장·삭제할 때마다 챗봇 지식 문서를 자동으로 갱신하는 시그널 패턴을 설명합니다.",
                content=(
                    "## 왜 시그널인가\n\n"
                    "글을 쓸 때마다 인덱스를 손으로 갱신하면 반드시 빠뜨립니다.\n\n"
                    "## post_save 훅\n\n"
                    "```python\n"
                    "@receiver(post_save, sender='posts.Post')\n"
                    "def sync(sender, instance, **kwargs):\n"
                    "    ChatDocument.objects.update_or_create(...)\n"
                    "```\n\n"
                    "비공개로 바꾸면 문서에서 제거, 삭제하면 함께 삭제되도록 처리했습니다.\n\n"
                    "> 부수효과는 시그널에, 핵심 로직은 뷰에. 경계를 지키는 게 중요합니다."
                ),
            ),
            dict(
                title="주간 데이터 트렌드 노트 — 2026년 상반기",
                title_en="Weekly Data Trend Notes H1 2026",
                kind="post", category="trend", grad="pg-b",
                featured=False, read_time="5 min",
                tags=["데이터분석", "시각화", "LLM"],
                excerpt="상반기 동안 눈에 띈 데이터·AI 트렌드를 짧게 메모합니다. 개인적인 관찰 위주입니다.",
                content=(
                    "## 눈에 띈 것들\n\n"
                    "- 작은 모델의 반격: 온디바이스 LLM이 실용 구간에 진입\n"
                    "- RAG가 기본기가 됨 — 이제 차별점은 데이터 품질\n"
                    "- 대시보드보다 **대화형 분석**을 원하는 수요 증가\n\n"
                    "## 다음 분기 관심사\n\n"
                    "에이전트가 실제 업무 파이프라인에 얼마나 안전하게 붙는지."
                ),
            ),
        ]

        now = timezone.now()
        for i, p in enumerate(posts):
            tag_names = p.pop("tags", [])
            cat_key = p.pop("category")
            obj, created = Post.objects.update_or_create(
                title=p["title"],
                defaults=dict(
                    **p,
                    category=cats.get(cat_key),
                    is_published=True,
                ),
            )
            obj.tags.set([tags[n] for n in tag_names if n in tags])
            # created_at은 auto_now_add라 저장 시 자동 설정되므로, 최신순 정렬이
            # 자연스럽도록 며칠씩 과거로 벌려 준다(update로 우회).
            Post.objects.filter(pk=obj.pk).update(created_at=now - timedelta(days=i * 3))
