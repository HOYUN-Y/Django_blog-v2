from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    """rate limit이 DatabaseCache에 의존하므로 django_cache 테이블이 없으면
    로그인·챗봇·자료실이 500으로 죽는다. migrate만으로 갖춰지도록 여기서 생성한다.
    createcachetable은 이미 있으면 건너뛰므로 재실행해도 안전하다."""
    call_command(
        "createcachetable",
        database=schema_editor.connection.alias,
        verbosity=0,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0004_marqueekeyword"),
    ]

    operations = [
        migrations.RunPython(create_cache_table, migrations.RunPython.noop),
    ]
