"""Curated non-personal category labels from the Gashto_2 reference vocabulary."""
from django.db import migrations

TAXONOMY = {
    "کافه‌ها": ("کافه‌های دنج", "کافه‌های لاکچری", "کافه‌های روباز", "کافه‌های کتاب"),
    "رستوران‌ها": ("غذای ایرانی", "غذای ایتالیایی", "غذای دریایی", "فست‌فود", "غذای گیاهی"),
    "پارک‌ها و فضاهای سبز": ("پارک‌های شهری", "پارک‌های جنگلی", "پارک‌های تفریحی"),
    "مجموعه‌های تفریحی": ("بام و ویو", "شهربازی", "تفریحات آبی"),
    "موزه": ("موزه‌های تاریخی", "موزه‌های هنری", "موزه‌های علمی"),
    "مراکز خرید و تفریحات شبانه": ("مال‌های لوکس", "بازارهای سنتی", "مراکز خرید مدرن"),
    "اماکن تاریخی": ("کاخ‌ها", "خانه‌های تاریخی", "بناهای مذهبی"),
    "ورزش": ("باشگاه‌های بدنسازی", "زمین‌های ورزشی", "پیست‌های دوچرخه‌سواری"),
}


def add_vocabulary(apps, schema_editor):
    alias = schema_editor.connection.alias
    categories = apps.get_model("search", "Category").objects.using(alias)
    subcategories = apps.get_model("search", "Subcategory").objects.using(alias)
    for name, children in TAXONOMY.items():
        category = categories.filter(name=name).order_by("pk").first() or categories.create(name=name)
        for child in children:
            subcategories.get_or_create(category=category, name=child)


class Migration(migrations.Migration):
    dependencies = [("search", "0002_location_amenities_location_is_verified_and_more")]

    # Never delete shared category labels or business references during a schema rollback.
    operations = [migrations.RunPython(add_vocabulary, migrations.RunPython.noop)]
