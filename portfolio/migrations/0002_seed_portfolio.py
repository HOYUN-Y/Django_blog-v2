from django.db import migrations


EDUCATION = [
    dict(period="2016 — 2025", org="연세대학교 원주캠퍼스", degree="학사",
         detail="경영학 & 컴퓨터공학 이중전공 · 강원도 원주시",
         badge="", order=0),
    dict(period="2013 — 2016", org="수지고등학교", degree="",
         detail="경기도 용인시", badge="", order=1),
]

SKILL_BARS = [
    dict(group="데이터 · 분석", name="데이터 분석 · 시각화", value=88, order=0),
    dict(group="데이터 · 분석", name="Pandas · Numpy", value=78, order=1),
    dict(group="데이터 · 분석", name="Scikit-Learn", value=72, order=2),
    dict(group="데이터 · 분석", name="JMP Software", value=74, order=3),
]

SKILL_TAGS = [
    dict(group="개발 · 도구", name="Python", order=0),
    dict(group="개발 · 도구", name="Django", order=1),
    dict(group="개발 · 도구", name="React", order=2),
    dict(group="개발 · 도구", name="Figma", order=3),
    dict(group="비즈니스 · 문서", name="재무", order=4),
    dict(group="비즈니스 · 문서", name="PowerPoint", order=5),
    dict(group="비즈니스 · 문서", name="Excel", order=6),
    dict(group="비즈니스 · 문서", name="Word", order=7),
]

AWARDS = [
    dict(icon="🏆", title="CDS 대학생 빅데이터 전문가 교육과정 — 최우수상",
         subtitle="한국표준협회 · JMP 기반 실무 데이터 분석, 인공지능 모델링"
                  "(로지스틱회귀·DNN·GLM·의사결정트리), 결과 해석",
         date="2023.07", order=0),
    dict(icon="🥉", title="제4회 CDS 빅데이터 경진대회 — 장려상",
         subtitle="CDS빅데이터 대학연합 · JMP 활용 분석 대회",
         date="2023.11", order=1),
    dict(icon="📜", title="Microsoft Office Specialist Master 2010",
         subtitle="Microsoft · 자격증", date="2018.05", order=2),
]

PROJECTS = [
    dict(context="캡스톤디자인 · A", title="서울시 주택 가치 평가",
         description="약 70만 건 아파트 데이터로 가격 예측 모델을 개발. "
                     "XGBoost·LightGBM 비교 후 RMSE·학습 시간 기준 LightGBM을 최적 모델로 선정.",
         tags="Python, LightGBM", order=0),
    dict(context="현대 파생상품 시장 · A", title="주식 트레이딩 프로그램",
         description="키움 API와 Python PyQt를 활용해 Windows 기반 주식 트레이딩 프로그램을 1인 개발.",
         tags="PyQt, 키움 API", order=1),
    dict(context="데이터베이스 · B+", title="CRUD 웹 페이지",
         description="MariaDB(RDBMS)와 JSP로 데이터 저장·수정·삭제가 가능한 웹을 1인 구현.",
         tags="MariaDB, JSP", order=2),
    dict(context="창업실무 · A", title="차량 창문 디스플레이 광고",
         description="PSST 방식 사업계획서 작성·피치, UI 중심 프로토타입을 개발·시연.",
         tags="", order=3),
]


def seed(apps, schema_editor):
    Settings = apps.get_model("portfolio", "PortfolioSettings")
    Education = apps.get_model("portfolio", "PortfolioEducation")
    SkillBar = apps.get_model("portfolio", "PortfolioSkillBar")
    SkillTag = apps.get_model("portfolio", "PortfolioSkillTag")
    Award = apps.get_model("portfolio", "PortfolioAward")
    Project = apps.get_model("portfolio", "PortfolioProject")

    Settings.objects.get_or_create(pk=1, defaults=dict(
        is_public=True,
        year_label="2026",
        headline_typing="경영과 기술을 잇는",
        intro="경영학과 컴퓨터공학을 함께 전공하며, 기술과 비즈니스를 융합적으로 "
              "이해하는 역량을 갖추고자 노력해왔습니다. 데이터를 통해 고객과 시장을 "
              "해석하고, 문제 해결과 전략 수립에 기여하는 사람으로 성장하고 있습니다.",
        hero_tags="경영학 × 컴퓨터공학, 데이터 분석, 서비스 기획",
        contact_headline="함께 이야기해요",
        contact_sub="데이터로 비즈니스 문제를 푸는 사람, 류호윤입니다.",
        born="",
        blog_url="",
    ))

    # 이미 시드된 경우 중복 생성 방지
    if not Education.objects.exists():
        Education.objects.bulk_create([Education(**d) for d in EDUCATION])
    if not SkillBar.objects.exists():
        SkillBar.objects.bulk_create([SkillBar(**d) for d in SKILL_BARS])
    if not SkillTag.objects.exists():
        SkillTag.objects.bulk_create([SkillTag(**d) for d in SKILL_TAGS])
    if not Award.objects.exists():
        Award.objects.bulk_create([Award(**d) for d in AWARDS])
    if not Project.objects.exists():
        Project.objects.bulk_create([Project(**d) for d in PROJECTS])


def unseed(apps, schema_editor):
    # 데이터만 되돌린다 (설정은 유지)
    for name in ["PortfolioEducation", "PortfolioSkillBar", "PortfolioSkillTag",
                 "PortfolioAward", "PortfolioProject"]:
        apps.get_model("portfolio", name).objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("portfolio", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed, unseed),
    ]
