from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core import mail
from django.test import TestCase
from django.test import override_settings
from django.conf import settings
from openpyxl import load_workbook
from rest_framework import status
from rest_framework.test import APIClient
from io import BytesIO
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from types import SimpleNamespace
from unittest.mock import patch

from submissions.api.downloads import _build_complete_download_zip
from submissions.api.email import send_submission_receipt
from submissions.models import Submission, SubmissionComment, SubmissionDocument, SubmissionLink, SubmissionVote, Tag
from submissions.repositories import SubmissionDocumentRepository, SubmissionRepository


def pdf_bytes(length=32):
    signature = b"%PDF-1.4\n"
    return signature + b"x" * (length - len(signature))


def tiff_bytes(length=32):
    signature = b"II*\x00"
    return signature + b"x" * (length - len(signature))


class AuthenticationEndpointsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="editor",
            password="S3cretPass123",
            is_staff=True,
        )

    def test_login_session_and_logout_flow(self):
        login_response = self.client.post(
            "/api/auth/login/",
            {"username": "editor", "password": "S3cretPass123"},
            format="json",
        )

        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        self.assertEqual(login_response.data["user"]["username"], self.user.username)

        session_response = self.client.get("/api/auth/session/")
        self.assertEqual(session_response.status_code, status.HTTP_200_OK)
        self.assertTrue(session_response.data["authenticated"])

        logout_response = self.client.post("/api/auth/logout/")
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)

        session_after_logout = self.client.get("/api/auth/session/")
        self.assertEqual(session_after_logout.status_code, status.HTTP_200_OK)
        self.assertFalse(session_after_logout.data["authenticated"])

    def test_login_rejects_invalid_credentials(self):
        response = self.client.post(
            "/api/auth/login/",
            {"username": "editor", "password": "wrong"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["message"], "Invalid username or password.")


class SubmissionValidationTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def base_payload(self):
        return {
            "title": "A Valid Title",
            "submission_type": "poetry",
            "artist_name": "Artist Name",
            "pronouns": "they/them",
            "short_bio": "A short but valid bio for the submission.",
            "country_origin": "DK",
            "countries_residence": ["DK"],
            "language": "English",
            "allow_translation": True,
            "text_files": SimpleUploadedFile("poem.pdf", pdf_bytes(), content_type="application/pdf"),
        }

    def test_accepts_several_countries_of_origin(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["country_origin"] = ["DK", "DE", "DK"]

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post(
                "/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.219",
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Submission.objects.get(pk=response.data["id"]).country_origin, "DK,DE")
        self.assertEqual(response.data["country_origin"], ["DK", "DE"])
        self.assertEqual(response.data["country_origin_names"], ["Denmark", "Germany"])

    def test_rejects_invalid_country_of_origin(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["country_origin"] = ["DK", "ZZ"]

        response = self.client.post(
            "/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.220",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("country_origin", response.data)
        self.assertFalse(Submission.objects.exists())

    def test_accepts_multiple_and_custom_pronoun_tags(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["pronouns"] = "she/her, they/them, fae/faer, SHE/HER"

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post(
                "/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.215",
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Submission.objects.get(pk=response.data["id"]).pronouns,
            "she/her, they/them, fae/faer",
        )

    def test_rejects_empty_or_oversized_pronoun_tags(self):
        for index, value in enumerate(("she/her, , they/them", "a" * 41, ", ".join(f"tag{number}" for number in range(11)))):
            with self.subTest(value=value):
                payload = self.base_payload()
                payload["email"] = "artist@example.com"
                payload["pronouns"] = value
                response = self.client.post(
                    "/api/submissions/", payload, format="multipart",
                    REMOTE_ADDR=f"198.51.100.{216 + index}",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("pronouns", response.data)

    def test_link_only_submission_stores_several_links_for_staff(self):
        payload = self.base_payload()
        payload.pop("text_files")
        payload["email"] = "artist@example.com"
        payload["text_links"] = [
            "https://docs.google.com/document/d/first/edit",
            "https://example.com/poem.pdf",
        ]
        payload["visual_links"] = ["https://example.com/artwork"]
        payload["video_links"] = ["https://example.com/film"]

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post("/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.210")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission = Submission.objects.get(pk=response.data["id"])
        self.assertFalse(submission.documents.exists())
        self.assertEqual(submission.links.count(), 4)
        self.assertEqual(
            list(submission.links.values_list("link_type", "url")),
            [
                (SubmissionLink.LinkType.TEXT, "https://docs.google.com/document/d/first/edit"),
                (SubmissionLink.LinkType.TEXT, "https://example.com/poem.pdf"),
                (SubmissionLink.LinkType.VISUAL, "https://example.com/artwork"),
                (SubmissionLink.LinkType.VIDEO, "https://example.com/film"),
            ],
        )
        self.assertEqual(self.client.get(f"/api/submissions/{submission.pk}/").status_code, 403)
        staff = get_user_model().objects.create_user(username="reviewer", password="password", is_staff=True)
        self.client.force_authenticate(staff)
        detail = self.client.get(f"/api/submissions/{submission.pk}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["links"]), 4)

    def test_files_and_links_can_be_submitted_together(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["video_links"] = "https://example.com/video"

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post("/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.211")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission = Submission.objects.get(pk=response.data["id"])
        self.assertEqual(submission.documents.count(), 1)
        self.assertEqual(submission.links.count(), 1)
        self.assertEqual(submission.links.get().link_type, SubmissionLink.LinkType.VIDEO)

    def test_combined_attachment_limit_and_required_attachment(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["text_links"] = [f"https://example.com/work/{index}" for index in range(10)]
        response = self.client.post(
            "/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.212",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("text_links", response.data)

        payload.pop("text_files")
        payload.pop("text_links")
        response = self.client.post(
            "/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.213",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Submission.objects.exists())

    def test_visual_and_video_links_can_exceed_recommended_count(self):
        payload = self.base_payload()
        payload.pop("text_files")
        payload["email"] = "artist@example.com"
        payload["visual_links"] = [f"https://example.com/art/{index}" for index in range(3)]
        payload["video_links"] = [f"https://example.com/video/{index}" for index in range(3)]

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post(
                "/api/submissions/", payload, format="multipart", REMOTE_ADDR="198.51.100.214",
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Submission.objects.get(pk=response.data["id"]).links.count(), 6)

    def test_rejects_unsafe_submission_links_without_saving(self):
        for index, url in enumerate((
            "http://example.com/file",
            "javascript:alert(1)",
            "https://localhost/file",
            "https://127.0.0.1/file",
            "https://user:pass@example.com/file",
        )):
            with self.subTest(url=url):
                payload = self.base_payload()
                payload.pop("text_files")
                payload["email"] = "artist@example.com"
                payload["text_links"] = url
                response = self.client.post(
                    "/api/submissions/", payload, format="multipart",
                    REMOTE_ADDR=f"192.0.2.{index + 10}",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertIn("text_links", response.data)
        self.assertFalse(Submission.objects.exists())

    def test_submission_requires_email(self):
        response = self.client.post("/api/submissions/", self.base_payload(), format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_submission_rejects_invalid_email(self):
        payload = self.base_payload()
        payload["email"] = "not-an-email"

        response = self.client.post("/api/submissions/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)

    def test_non_english_submission_without_translation_checkbox(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["language"] = "Danish"
        payload.pop("allow_translation")

        response = self.client.post("/api/submissions/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission = Submission.objects.get(pk=response.data["id"])
        self.assertFalse(submission.allow_translation)

    def test_submission_uploads_are_stored_as_documents(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["visuals"] = SimpleUploadedFile(
            "image.tiff",
            tiff_bytes(),
            content_type="image/tiff",
        )

        response = self.client.post("/api/submissions/", payload, format="multipart")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        submission = Submission.objects.get(pk=response.data["id"])
        documents = submission.documents.order_by("document_type", "original_filename")

        self.assertEqual(documents.count(), 2)
        self.assertEqual(
            [document.document_type for document in documents],
            [
                SubmissionDocument.DocumentType.TEXT,
                SubmissionDocument.DocumentType.VISUAL,
            ],
        )
        self.assertEqual(len(response.data["documents"]), 2)
        self.assertTrue(all("file" not in item for item in response.data["documents"]))
        self.assertTrue(all("/api/downloads/documents/" in item["download_url"] for item in response.data["documents"]))

        staff_user = get_user_model().objects.create_user(
            username="document-editor", password="S3cretPass123", is_staff=True
        )
        self.client.force_authenticate(staff_user)
        text_document = documents.get(document_type=SubmissionDocument.DocumentType.TEXT)
        download_response = self.client.get(f"/api/downloads/documents/{text_document.pk}/")
        self.assertEqual(download_response.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(download_response.streaming_content), pdf_bytes())
        self.assertTrue(download_response.closed)
        self.assertEqual(self.client.get(f"/media/{text_document.file.name}").status_code, 404)

    def test_video_is_stored_as_visual_document(self):
        payload = self.base_payload()
        payload["email"] = "artist@example.com"
        payload["visuals"] = SimpleUploadedFile(
            "clip.mp4", b"\x00\x00\x00\x18ftypisomvideo bytes", content_type="video/mp4"
        )

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post(
                "/api/submissions/", payload, format="multipart", REMOTE_ADDR="192.0.2.53"
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        video = SubmissionDocument.objects.get(original_filename="clip.mp4")
        self.assertEqual(video.document_type, SubmissionDocument.DocumentType.VISUAL)
        self.assertEqual(video.size, len(b"\x00\x00\x00\x18ftypisomvideo bytes"))

        staff_user = get_user_model().objects.create_user(
            username="video-editor", password="S3cretPass123", is_staff=True
        )
        self.client.force_authenticate(staff_user)
        download = self.client.get(f"/api/downloads/documents/{video.pk}/")
        self.assertEqual(download.status_code, status.HTTP_200_OK)
        self.assertEqual(b"".join(download.streaming_content), b"\x00\x00\x00\x18ftypisomvideo bytes")
        self.assertTrue(download.closed)


class SubmissionSizeLimitTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def base_payload(self):
        return {
            "title": "A Valid Title",
            "submission_type": "poetry",
            "artist_name": "Artist Name",
            "pronouns": "they/them",
            "short_bio": "A short but valid bio for the submission.",
            "country_origin": "DK",
            "countries_residence": ["DK"],
            "language": "English",
            "allow_translation": True,
            "email": "artist@example.com",
        }

    @override_settings(
        SUBMISSION_MAX_FILE_BYTES=1024 * 1024,
        SUBMISSION_MAX_TOTAL_FILES_BYTES=2 * 1024 * 1024,
    )
    def test_rejects_file_over_individual_limit_without_saving_submission(self):
        payload = self.base_payload()
        payload["text_files"] = SimpleUploadedFile("large.pdf", pdf_bytes(1024 * 1024 + 1))

        response = self.client.post(
            "/api/submissions/", payload, format="multipart", REMOTE_ADDR="192.0.2.50"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("text_files", response.data)
        self.assertFalse(Submission.objects.exists())

    @override_settings(
        SUBMISSION_MAX_FILE_BYTES=1024 * 1024,
        SUBMISSION_MAX_TOTAL_FILES_BYTES=1024 * 1024,
    )
    def test_rejects_files_over_combined_limit_without_saving_submission(self):
        payload = self.base_payload()
        payload["text_files"] = SimpleUploadedFile("poem.pdf", pdf_bytes(600_000))
        payload["visuals"] = SimpleUploadedFile("image.tiff", tiff_bytes(600_000))

        response = self.client.post(
            "/api/submissions/", payload, format="multipart", REMOTE_ADDR="192.0.2.51"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)
        self.assertFalse(Submission.objects.exists())

    @override_settings(
        SUBMISSION_MAX_FILE_BYTES=1024 * 1024,
        SUBMISSION_MAX_TOTAL_FILES_BYTES=2 * 1024 * 1024,
    )
    def test_accepts_files_at_both_limits(self):
        payload = self.base_payload()
        payload["text_files"] = SimpleUploadedFile("poem.pdf", pdf_bytes(1024 * 1024))
        payload["visuals"] = SimpleUploadedFile("image.tiff", tiff_bytes(1024 * 1024))

        with patch("submissions.api.submission_views.send_submission_receipt"):
            response = self.client.post(
                "/api/submissions/", payload, format="multipart", REMOTE_ADDR="192.0.2.52"
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(SubmissionDocument.objects.count(), 2)


class SubmissionRepositoryTests(TestCase):
    def test_repositories_create_submission_and_documents(self):
        submission_repository = SubmissionRepository()
        document_repository = SubmissionDocumentRepository()

        submission = submission_repository.create(
            {
                "title": "Repository Piece",
                "description": "Detailed description for repository testing.",
                "submission_type": Submission.SubmissionType.POETRY,
                "artist_name": "Repository Artist",
                "pronouns": "they/them",
                "short_bio": "A short but valid bio for repository testing.",
                "email": "repo@example.com",
                "country_origin": "DK",
                "countries_residence": ["DK"],
                "language": "English",
                "allow_translation": True,
            }
        )
        document_repository.create_text_document(
            submission=submission,
            uploaded_file=SimpleUploadedFile(
                "repo-piece.pdf",
                b"repo content",
                content_type="application/pdf",
            ),
        )

        loaded = submission_repository.get_with_documents(submission.id)

        self.assertEqual(loaded.title, "Repository Piece")
        self.assertEqual(loaded.documents.count(), 1)
        self.assertEqual(
            loaded.documents.first().document_type,
            SubmissionDocument.DocumentType.TEXT,
        )

    def test_same_named_uploads_get_distinct_storage_keys(self):
        submission = Submission.objects.create(
            title="Same Name",
            submission_type=Submission.SubmissionType.POETRY,
            artist_name="Artist",
            pronouns="they/them",
            short_bio="Bio",
            email="artist@example.com",
            country_origin="DK",
            countries_residence=["DK"],
        )
        repository = SubmissionDocumentRepository()
        first = repository.create_text_document(
            submission, SimpleUploadedFile("poem.pdf", b"first")
        )
        second = repository.create_text_document(
            submission, SimpleUploadedFile("poem.pdf", b"second")
        )

        self.assertNotEqual(first.file.name, second.file.name)
        self.assertTrue(first.file.name.startswith(f"submissions/texts/{submission.pk}/"))
        self.assertEqual(first.original_filename, "poem.pdf")
        self.assertEqual(second.original_filename, "poem.pdf")


class SubmissionDeletionTests(TestCase):
    def setUp(self):
        media_dir = TemporaryDirectory()
        self.addCleanup(media_dir.cleanup)
        storage_override = override_settings(
            STORAGES={
                **settings.STORAGES,
                "default": {
                    "BACKEND": "django.core.files.storage.FileSystemStorage",
                    "OPTIONS": {"location": media_dir.name},
                },
            }
        )
        storage_override.enable()
        self.addCleanup(storage_override.disable)
        self.client = APIClient()
        self.client.force_authenticate(
            get_user_model().objects.create_user(
                username="delete-editor", password="S3cretPass123", is_staff=True
            )
        )

    def create_submission(self):
        return Submission.objects.create(
            title="Delete Piece",
            submission_type=Submission.SubmissionType.POETRY,
            artist_name="Artist",
            pronouns="they/them",
            short_bio="Bio",
            email="artist@example.com",
            country_origin="DK",
            countries_residence=["DK"],
        )

    def test_delete_removes_submission_and_its_file(self):
        submission = self.create_submission()
        document = SubmissionDocument.create_from_upload(
            submission,
            SimpleUploadedFile("poem.pdf", b"poem"),
            SubmissionDocument.DocumentType.TEXT,
        )
        storage = document.file.storage
        name = document.file.name

        response = self.client.delete(f"/api/submissions/{submission.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Submission.objects.filter(pk=submission.pk).exists())
        self.assertFalse(storage.exists(name))

    def test_delete_preserves_file_referenced_by_another_submission(self):
        first = self.create_submission()
        document = SubmissionDocument.create_from_upload(
            first,
            SimpleUploadedFile("shared.pdf", b"shared"),
            SubmissionDocument.DocumentType.TEXT,
        )
        second = self.create_submission()
        SubmissionDocument.objects.create(
            submission=second,
            document_type=SubmissionDocument.DocumentType.TEXT,
            file=document.file.name,
            original_filename="shared.pdf",
        )
        storage = document.file.storage
        name = document.file.name

        response = self.client.delete(f"/api/submissions/{first.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertTrue(storage.exists(name))


class SubmissionCommentRemovalTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.author = get_user_model().objects.create_user(
            username="comment-author", password="S3cretPass123", is_staff=True
        )
        self.other_editor = get_user_model().objects.create_user(
            username="other-editor", password="S3cretPass123", is_staff=True
        )
        self.submission = Submission.objects.create(
            title="Review Piece",
            submission_type=Submission.SubmissionType.POETRY,
            artist_name="Artist",
            pronouns="they/them",
            short_bio="Bio",
            email="artist@example.com",
            country_origin="DK",
            countries_residence=["DK"],
        )

    def test_author_can_remove_own_comment(self):
        self.client.force_authenticate(self.author)
        created = self.client.post(
            f"/api/submissions/{self.submission.pk}/comments/",
            {"body": "My review note"},
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["author_id"], self.author.pk)

        removed = self.client.delete(
            f"/api/submissions/{self.submission.pk}/comments/{created.data['id']}/"
        )

        self.assertEqual(removed.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(SubmissionComment.objects.filter(pk=created.data["id"]).exists())

    def test_other_editor_cannot_remove_comment(self):
        comment = SubmissionComment.objects.create(
            submission=self.submission,
            author=self.author,
            author_name=self.author.get_username(),
            body="My review note",
        )
        self.client.force_authenticate(self.other_editor)

        removed = self.client.delete(
            f"/api/submissions/{self.submission.pk}/comments/{comment.pk}/"
        )

        self.assertEqual(removed.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(SubmissionComment.objects.filter(pk=comment.pk).exists())


class SubmissionDownloadsTests(TestCase):
    def setUp(self):
        media_dir = TemporaryDirectory()
        self.addCleanup(media_dir.cleanup)
        storage_override = override_settings(
            STORAGES={
                **settings.STORAGES,
                "default": {
                    "BACKEND": "django.core.files.storage.FileSystemStorage",
                    "OPTIONS": {"location": media_dir.name},
                },
            }
        )
        storage_override.enable()
        self.addCleanup(storage_override.disable)
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="admin",
            password="S3cretPass123",
            is_staff=True,
        )
        self.client.force_authenticate(self.user)

    def test_uncategorized_sheet_contains_legacy_submission(self):
        submission = Submission.objects.create(
            title="Legacy piece",
            description="A description for this legacy piece.",
            submission_type="",
            artist_name="Legacy Artist",
            pronouns="they/them",
            short_bio="A short bio for the artist.",
            email="legacy@example.com",
            country_origin="DK",
            countries_residence=["DK"],
        )
        response = self.client.get("/api/downloads/excel/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        workbook = load_workbook(filename=BytesIO(response.content))
        self.assertEqual(workbook["Uncategorized"]["A2"].value, submission.id)

    def test_complete_download_groups_submissions_and_files(self):
        submission = Submission.objects.create(
            title="Archive Piece",
            year="2026",
            description="Detailed description for export output.",
            submission_type=Submission.SubmissionType.POETRY,
            artist_name="Artist One",
            pronouns="they/them",
            short_bio="A short but valid bio for export testing.",
            socials="@artist",
            email="artist@example.com",
            country_origin="DK,DE",
            countries_residence=["DK"],
            language="English",
            allow_translation=True,
        )
        SubmissionDocument.create_from_upload(
            submission=submission,
            uploaded_file=SimpleUploadedFile("legacy.txt", b"legacy file"),
            document_type=SubmissionDocument.DocumentType.TEXT,
        )
        SubmissionDocument.create_from_upload(
            submission=submission,
            uploaded_file=SimpleUploadedFile("poem.pdf", b"poem content", content_type="application/pdf"),
            document_type=SubmissionDocument.DocumentType.TEXT,
        )
        SubmissionDocument.create_from_upload(
            submission=submission,
            uploaded_file=SimpleUploadedFile("image.tiff", b"image content", content_type="image/tiff"),
            document_type=SubmissionDocument.DocumentType.VISUAL,
        )
        SubmissionLink.objects.create(
            submission=submission,
            link_type=SubmissionLink.LinkType.TEXT,
            url="https://docs.google.com/document/d/first/edit",
        )

        response = self.client.get("/api/downloads/complete/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/zip")

        with ZipFile(BytesIO(b"".join(response.streaming_content))) as archive:
            names = archive.namelist()
            workbook_name = "rage_submissions_volume4.xlsx"
            self.assertIn(workbook_name, names)
            self.assertIn("submissions/", names)
            root = f"submissions/Artist_One-{submission.pk}"
            self.assertIn(f"{root}/submission_details.txt", names)
            self.assertIn(f"{root}/piece-1/piece_details.txt", names)
            self.assertIn(f"{root}/piece-1/legacy.txt", names)
            self.assertIn(f"{root}/piece-1/poem.pdf", names)
            self.assertIn(f"{root}/piece-1/image.tiff", names)

            details = archive.read(f"{root}/submission_details.txt").decode("utf-8")
            self.assertIn("1. Archive Piece (Poetry)", details)
            self.assertIn("Email: artist@example.com", details)
            self.assertIn("Country of Origin: Denmark, Germany", details)
            piece_details = archive.read(f"{root}/piece-1/piece_details.txt").decode("utf-8")
            self.assertIn("Title: Archive Piece", piece_details)
            self.assertIn("- legacy.txt", piece_details)
            self.assertIn("- poem.pdf", piece_details)
            self.assertIn("- image.tiff", piece_details)
            self.assertIn("- Text: https://docs.google.com/document/d/first/edit", piece_details)
            workbook = load_workbook(BytesIO(archive.read(workbook_name)))
            self.assertEqual(workbook["Submissions"]["A2"].value, submission.pk)
            self.assertEqual(workbook["Poetry"]["E2"].value, "Archive Piece")
        self.assertTrue(response.closed)

    def test_complete_download_separates_submissions_with_same_artist_name(self):
        submissions = []
        for content in (b"first", b"second"):
            submission = Submission.objects.create(
                title="Same Name",
                submission_type=Submission.SubmissionType.POETRY,
                artist_name="Artist One",
                pronouns="they/them",
                short_bio="Bio",
                email="artist@example.com",
                country_origin="DK",
                countries_residence=["DK"],
            )
            SubmissionDocument.create_from_upload(
                submission,
                SimpleUploadedFile("poem.pdf", content),
                SubmissionDocument.DocumentType.TEXT,
            )
            submissions.append(submission)

        with _build_complete_download_zip() as complete_zip, ZipFile(complete_zip) as archive:
            for submission, content in zip(submissions, (b"first", b"second")):
                self.assertEqual(
                    archive.read(f"submissions/Artist_One-{submission.pk}/piece-1/poem.pdf"),
                    content,
                )

    def test_excel_download_contains_review_sheet_and_submission_row(self):
        submission = Submission.objects.create(
            title="Spreadsheet Piece",
            year="2026",
            description="Detailed description for spreadsheet output.",
            submission_type=Submission.SubmissionType.LONG_FORM_WRITING,
            artist_name="Artist Two",
            pronouns="she/her",
            short_bio="A short but valid bio for spreadsheet export.",
            socials="@artist-two",
            email="artist.two@example.com",
            country_origin="DK,DE",
            countries_residence=["DE"],
            language="English",
            allow_translation=False,
        )
        submission.tags.add(Tag.objects.create(name="for review"), Tag.objects.create(name="selected"))
        other_reviewer = get_user_model().objects.create_user(
            username="other-reviewer", password="S3cretPass123", is_staff=True
        )
        SubmissionVote.objects.create(
            submission=submission, voter=self.user, choice=SubmissionVote.Choice.YES
        )
        SubmissionVote.objects.create(
            submission=submission,
            voter=other_reviewer,
            choice=SubmissionVote.Choice.SEE_COMMENT,
        )
        SubmissionLink.objects.create(
            submission=submission,
            link_type=SubmissionLink.LinkType.TEXT,
            url="https://docs.google.com/document/d/second/edit",
        )

        response = self.client.get("/api/downloads/excel/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertIn('filename="rage_submissions_volume4.xlsx"', response["Content-Disposition"])

        workbook = load_workbook(filename=BytesIO(response.content))
        self.assertIn("Submissions", workbook.sheetnames)
        self.assertIn("Poetry", workbook.sheetnames)
        self.assertIn("Long form writing", workbook.sheetnames)
        self.assertNotIn("TBD", workbook.sheetnames)
        self.assertNotIn("Uncategorized", workbook.sheetnames)
        self.assertIn("Votes", workbook.sheetnames)
        self.assertIn("Comments", workbook.sheetnames)
        self.assertIn("Files", workbook.sheetnames)
        self.assertIn("Links", workbook.sheetnames)
        self.assertEqual(workbook["Links"]["F2"].value, "https://docs.google.com/document/d/second/edit")

        sheet = workbook["Long form writing"]
        header_row = [cell.value for cell in sheet[1]]
        submission_row = [cell.value for cell in sheet[2]]
        expected_headers = [
            "Submission ID",
            "Piece Number",
            "Piece ID",
            "Artist Name",
            "Title",
            "Type",
            "Categories",
            "Description",
            "Year",
            "Language",
            "Published Elsewhere",
            "Published Where",
            "Anything Else",
            "File Count",
            "Link Count",
        ]

        self.assertEqual(header_row, expected_headers)
        row = dict(zip(header_row, submission_row))
        self.assertEqual(row["Submission ID"], submission.pk)
        self.assertEqual(row["Piece Number"], 1)
        self.assertEqual(row["Title"], "Spreadsheet Piece")
        self.assertEqual(row["Year"], "2026")
        self.assertEqual(row["Type"], "Long form writing")
        self.assertEqual(row["Categories"], "Long form writing")
        self.assertEqual(row["Artist Name"], "Artist Two")
        self.assertEqual((row["File Count"], row["Link Count"]), (0, 1))

        overview = workbook["Submissions"]
        overview_headers = [cell.value for cell in overview[1]]
        self.assertNotIn("Volume", overview_headers)
        overview_row = dict(zip(overview_headers, [cell.value for cell in overview[2]]))
        self.assertEqual(overview_row["Submission ID"], submission.pk)
        self.assertEqual(overview_row["Artist Name"], "Artist Two")
        self.assertEqual(overview_row["Email"], "artist.two@example.com")
        self.assertEqual(overview_row["Countries of Origin"], "Denmark, Germany")
        self.assertEqual(overview_row["Countries of Residence"], "Germany")
        self.assertEqual(overview_row["Piece Count"], 1)
        self.assertEqual(overview_row["Piece Titles"], "Spreadsheet Piece")
        self.assertEqual(overview_row["Tags"], "for review, selected")
        self.assertEqual([overview_row[key] for key in ("Yes Votes", "No Votes", "See Comment Votes", "Total Votes")], [1, 0, 1, 2])

        votes_sheet = workbook["Votes"]
        self.assertEqual(
            [cell.value for cell in votes_sheet[1]],
            [
                "Submission ID", "Artist Name", "Piece Titles",
                "Voter", "Vote", "Last Changed",
            ],
        )
        vote_rows = list(votes_sheet.iter_rows(min_row=2, values_only=True))
        self.assertEqual(
            {(row[0], row[3], row[4]) for row in vote_rows},
            {
                (submission.pk, "admin", "Yes"),
                (submission.pk, "other-reviewer", "See comment"),
            },
        )
        self.assertTrue(all(row[5] for row in vote_rows))


class SubmissionEmailTests(TestCase):
    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        SUBMISSION_EMAIL_FROM="submissions@ragezine.com",
        SUBMISSION_EMAIL_SUBJECT="Thank you for submitting to Rage Zine",
    )
    def test_send_submission_receipt_only_to_artist_without_attachments(self):
        submission = Submission.objects.create(
            title="Mail Piece",
            year="2026",
            description="Detailed description for email output.",
            submission_type=Submission.SubmissionType.POETRY,
            artist_name="Artist Mail",
            pronouns="they/them",
            short_bio="A short but valid bio for email testing.",
            socials="@artistmail",
            email="artist.mail@example.com",
            country_origin="DK",
            countries_residence=["DE"],
            language="English",
            allow_translation=True,
        )
        SubmissionDocument.create_from_upload(
            submission=submission,
            uploaded_file=SimpleUploadedFile("mail-piece.pdf", b"primary text"),
            document_type=SubmissionDocument.DocumentType.TEXT,
        )
        SubmissionDocument.create_from_upload(
            submission=submission,
            uploaded_file=SimpleUploadedFile("mail-extra.pdf", b"extra text"),
            document_type=SubmissionDocument.DocumentType.TEXT,
        )
        SubmissionDocument.create_from_upload(
            submission=submission,
            uploaded_file=SimpleUploadedFile("mail-visual.png", b"visual bytes"),
            document_type=SubmissionDocument.DocumentType.VISUAL,
        )

        sent = send_submission_receipt(submission)

        self.assertEqual(sent, 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].from_email, settings.SUBMISSION_EMAIL_FROM)
        self.assertEqual(mail.outbox[0].subject, "Thank you for submitting to RAGE Zine")
        self.assertTrue(mail.outbox[0].body.startswith("RAGE ZINE\n\nHi Artist Mail,"))
        self.assertIn("Thank you so much for submitting your work to RAGE Zine Volume 4!", mail.outbox[0].body)
        self.assertIn("Hi Artist Mail,", mail.outbox[0].body)
        self.assertIn("We have received your submission(s)", mail.outbox[0].body)
        self.assertIn(f"SUBMISSION REFERENCE\n\n#{submission.pk}", mail.outbox[0].body)
        self.assertIn("What happens next?", mail.outbox[0].body)
        self.assertIn("Submissions close on 1 February 2027", mail.outbox[0].body)
        self.assertIn("RAGE Zine Vol. 4 will launch in Copenhagen in June 2027.", mail.outbox[0].body)
        self.assertIn("All the love & rage,\n\nRAGE Zine", mail.outbox[0].body)
        self.assertIn("submit@ragezine.com", mail.outbox[0].body)
        self.assertTrue(mail.outbox[0].body.rstrip().endswith("Please save this email as confirmation of your submission."))
        self.assertEqual(mail.outbox[0].to, ["artist.mail@example.com"])
        self.assertNotIn("Detailed description", mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].attachments, [])
        self.assertNotIn("mail-piece.pdf", mail.outbox[0].body)
        self.assertNotIn("/downloads/", mail.outbox[0].body)
        self.assertEqual(len(mail.outbox[0].alternatives), 1)
        html, content_type = mail.outbox[0].alternatives[0]
        self.assertEqual(content_type, "text/html")
        self.assertIn("Thank you so much for submitting your work to RAGE Zine Volume 4!", html)
        self.assertIn(f"#{submission.pk}", html)
        self.assertIn("What happens next?</strong>", html)
        self.assertIn("font-size:16px;line-height:1.7;\"><strong>What happens next?", html)
        self.assertIn("#FF3B1F", html)
        self.assertIn("Please save this email as confirmation of your submission.", html)
        self.assertIn("Artist Mail", html)
        self.assertNotIn("Mail Piece", html)
        self.assertNotIn("Mail Piece", mail.outbox[0].body)
        self.assertNotIn("mail-piece.pdf", html)
        self.assertNotIn("/downloads/", html)

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        SUBMISSION_EMAIL_FROM="submissions@ragezine.com",
    )
    def test_receipt_html_escapes_submitted_text(self):
        submission = SimpleNamespace(
            pk=7,
            artist_name="<b>Artist</b>",
            title="<script>Piece</script>",
            email="artist@example.com",
        )

        send_submission_receipt(submission)

        html = mail.outbox[0].alternatives[0][0]
        self.assertNotIn("<script>", html)
        self.assertNotIn("<b>Artist</b>", html)
        self.assertNotIn("Piece", html)
        self.assertIn("&lt;b&gt;Artist&lt;/b&gt;", html)
