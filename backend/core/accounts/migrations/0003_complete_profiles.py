from django.db import migrations


def complete_profiles(apps, schema_editor):
    User = apps.get_model("auth", "User")
    Profile = apps.get_model("accounts", "Profile")
    db = schema_editor.connection.alias
    missing = User.objects.using(db).exclude(pk__in=Profile.objects.using(db).values("user_id"))
    Profile.objects.using(db).bulk_create([Profile(user_id=pk) for pk in missing.values_list("pk", flat=True)])


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_ratebucket_browsersession_challenge_verifiedcontact")]
    operations = [migrations.RunPython(complete_profiles, migrations.RunPython.noop)]
