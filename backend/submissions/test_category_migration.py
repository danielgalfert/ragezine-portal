from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class CategoryMigrationTests(TransactionTestCase):
    migrate_from = ("submissions", "0020_alter_submission_volume")
    migrate_to = ("submissions", "0021_submission_categories_work_categories_and_more")

    def test_existing_types_become_single_categories(self):
        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_from])
        old_apps = executor.loader.project_state([self.migrate_from]).apps
        OldSubmission = old_apps.get_model("submissions", "Submission")
        OldWork = old_apps.get_model("submissions", "Work")
        submission = OldSubmission.objects.create(
            title="Old piece",
            submission_type="visual_art",
            artist_name="Artist",
            pronouns="they/them",
            short_bio="A short biography.",
            email="artist@example.com",
            country_origin="DK",
            countries_residence=["DK"],
        )
        work = OldWork.objects.create(
            submission=submission,
            position=1,
            title="Old piece",
            submission_type="visual_art",
        )

        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_to])
        new_apps = executor.loader.project_state([self.migrate_to]).apps
        self.assertEqual(new_apps.get_model("submissions", "Submission").objects.get(pk=submission.pk).categories, ["visual_art"])
        self.assertEqual(new_apps.get_model("submissions", "Work").objects.get(pk=work.pk).categories, ["visual_art"])
