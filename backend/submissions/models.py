from django.db import models
from django.conf import settings
from uuid import uuid4


VOLUME_NUMBER = 4


def submission_document_upload_path(instance, filename):
    document_type = instance.document_type or SubmissionDocument.DocumentType.TEXT
    folder = (
        "visuals"
        if document_type == SubmissionDocument.DocumentType.VISUAL
        else "texts"
    )
    return f"submissions/{folder}/{instance.submission_id}/{uuid4().hex}-{filename}"


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Artist(models.Model):
    artist_name = models.CharField(max_length=255)
    pronouns = models.CharField(max_length=500)
    email = models.EmailField(db_index=True)
    short_bio = models.TextField()
    socials = models.CharField(max_length=500, blank=True)
    country_origin = models.TextField()
    countries_residence = settings.DATABASE_HANDLER.residence_field()
    message_to_editors = models.TextField(blank=True)
    submitted_before = models.BooleanField(null=True, blank=True)
    featured_before = models.BooleanField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.artist_name


class Submission(models.Model):
    class SubmissionType(models.TextChoices):
        ARCHIVAL_FOUND_MATERIAL = "archival_found_material", "Archival / found material"
        CERAMICS = "ceramics", "Ceramics"
        COLLAGE = "collage", "Collage"
        COMICS_GRAPHIC_NOVEL = "comics_graphic_novel", "Comics / graphic novel"
        CRAFT = "craft", "Craft"
        DIGITAL_ART = "digital_art", "Digital art"
        DRAWING = "drawing", "Drawing"
        EMBROIDERY = "embroidery", "Embroidery"
        FILM_VIDEO = "film_video", "Film / video"
        GRAPHIC_DESIGN = "graphic_design", "Graphic design"
        HYBRID_EXPERIMENTAL_WRITING = "hybrid_experimental_writing", "Hybrid / experimental writing"
        ILLUSTRATION = "illustration", "Illustration"
        INSTALLATION = "installation", "Installation"
        INTERVIEW = "interview", "Interview"
        JOURNALISM = "journalism", "Journalism"
        LETTER = "letter", "Letter"
        LONG_FORM_FICTION = "long_form_fiction", "Long-form fiction"
        MANIFESTO = "manifesto", "Manifesto"
        MEMOIR = "memoir", "Memoir"
        MIXED_MEDIA = "mixed_media", "Mixed media"
        MUSIC = "music", "Music"
        OPINION_OP_ED = "opinion_op_ed", "Opinion / op-ed"
        ORAL_HISTORY = "oral_history", "Oral history"
        PAINTING = "painting", "Painting"
        PERFORMANCE_ART = "performance_art", "Performance art"
        PERSONAL_ESSAY = "personal_essay", "Personal essay"
        PHOTOGRAPHY = "photography", "Photography"
        PODCAST_AUDIO_ESSAY = "podcast_audio_essay", "Podcast / audio essay"
        POETRY = "poetry", "Poetry"
        POSTER = "poster", "Poster"
        PRINTMAKING = "printmaking", "Printmaking"
        PROTEST_ART = "protest_art", "Protest art"
        RESEARCH_ACADEMIC_WORK = "research_academic_work", "Research / academic work"
        REVIEW_CRITICISM = "review_criticism", "Review / criticism"
        SATIRE_HUMOUR = "satire_humour", "Satire / humour"
        SCRIPT_SCREENPLAY = "script_screenplay", "Script / screenplay"
        SCULPTURE = "sculpture", "Sculpture"
        SHORT_FICTION = "short_fiction", "Short fiction"
        SOUND_ART = "sound_art", "Sound art"
        SPOKEN_WORD = "spoken_word", "Spoken word"
        TESTIMONY = "testimony", "Testimony"
        TEXTILE = "textile", "Textile"
        TRANSLATION = "translation", "Translation"
        TYPOGRAPHY = "typography", "Typography"
        # Keep old values so existing submissions retain their category labels.
        VISUAL_ART = "visual_art", "Visual art"
        SHORT_FORM_WRITING = "short_form_writing", "Short form writing"
        LONG_FORM_WRITING = "long_form_writing", "Long form writing"
        OTHER = "other", "Other"

    title = models.CharField(max_length=255)
    year = models.CharField(max_length=32, blank=True)
    description = models.TextField(blank=True)
    submission_type = models.CharField(
        max_length=32,
        choices=SubmissionType.choices,
    )
    categories = models.JSONField(default=list, blank=True)

    volume = models.IntegerField(default=VOLUME_NUMBER)
    artist = models.ForeignKey(
        Artist, on_delete=models.PROTECT, related_name="submissions", null=True, blank=True
    )

    artist_name = models.CharField(max_length=255)
    pronouns = models.CharField(max_length=500)
    short_bio = models.TextField()
    message_to_editors = models.TextField(blank=True)
    submitted_before = models.BooleanField(null=True, blank=True)
    featured_before = models.BooleanField(null=True, blank=True)

    socials = models.CharField(max_length=500, blank=True)
    email = models.EmailField()

    country_origin = models.TextField()
    countries_residence = settings.DATABASE_HANDLER.residence_field()

    language = models.CharField(max_length=700, default="English")
    published_elsewhere = models.BooleanField(null=True, blank=True)
    published_where = models.TextField(blank=True)
    anything_else = models.TextField(blank=True)
    batch_id = models.UUIDField(null=True, blank=True, db_index=True)
    batch_position = models.PositiveSmallIntegerField(null=True, blank=True)
    allow_translation = models.BooleanField(default=False)
    tags = models.ManyToManyField(Tag, blank=True, related_name="submissions")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("export_all_submissions", "Can export all submissions"),
        ]

    def __str__(self):
        return f"{self.artist_name} — {self.title}"


PUBLIC_CATEGORY_VALUES = tuple(
    value for value in Submission.SubmissionType.values
    if value not in {"visual_art", "short_form_writing", "long_form_writing", "other"}
)


class Work(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="works")
    position = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=255)
    year = models.CharField(max_length=32, blank=True)
    description = models.TextField(blank=True)
    submission_type = models.CharField(max_length=32, choices=Submission.SubmissionType.choices)
    categories = models.JSONField(default=list, blank=True)
    language = models.CharField(max_length=700, default="English")
    published_elsewhere = models.BooleanField(null=True, blank=True)
    published_where = models.TextField(blank=True)
    anything_else = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(fields=["submission", "position"], name="one_position_per_submission")
        ]

    def __str__(self):
        return self.title


class SubmissionDocumentQuerySet(models.QuerySet):
    def texts(self):
        return self.filter(document_type=SubmissionDocument.DocumentType.TEXT)

    def visuals(self):
        return self.filter(document_type=SubmissionDocument.DocumentType.VISUAL)


class SubmissionDocument(models.Model):
    class DocumentType(models.TextChoices):
        TEXT = "text", "Text"
        VISUAL = "visual", "Visual"

    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    work = models.ForeignKey(
        Work, on_delete=models.CASCADE, related_name="documents", null=True, blank=True
    )
    document_type = models.CharField(max_length=16, choices=DocumentType.choices)
    file = models.FileField(upload_to=submission_document_upload_path)
    original_filename = models.CharField(max_length=255, blank=True)
    content_type = models.CharField(max_length=255, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = SubmissionDocumentQuerySet.as_manager()

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(
                fields=["submission", "document_type"],
                name="submission__submiss_6825b9_idx",
            ),
        ]

    @classmethod
    def create_from_upload(cls, submission, uploaded_file, document_type, work=None):
        return cls.objects.create(
            submission=submission,
            work=work,
            document_type=document_type,
            file=uploaded_file,
            original_filename=uploaded_file.name or "",
            content_type=getattr(uploaded_file, "content_type", "") or "",
            size=getattr(uploaded_file, "size", 0) or 0,
        )

    def __str__(self):
        return (
            f"{self.get_document_type_display()} "
            f"for {self.submission_id}: {self.file.name}"
        )


class SubmissionLink(models.Model):
    class LinkType(models.TextChoices):
        TEXT = "text", "Text"
        VISUAL = "visual", "Visual"
        VIDEO = "video", "Video"
        OTHER = "other", "Third-party"

    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name="links",
    )
    work = models.ForeignKey(
        Work, on_delete=models.CASCADE, related_name="links", null=True, blank=True
    )
    link_type = models.CharField(max_length=16, choices=LinkType.choices)
    name = models.CharField(max_length=120, blank=True)
    url = models.URLField(max_length=2048)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.get_link_type_display()} link for {self.submission_id}: {self.url}"


class SubmissionComment(models.Model):
    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name="staff_comments",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="submission_comments",
    )
    author_name = models.CharField(max_length=150)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["submission", "created_at"], name="submission_comment_order_idx"),
        ]

    def __str__(self):
        return f"Comment on submission {self.submission_id} by {self.author_name}"


class SubmissionVote(models.Model):
    class Choice(models.TextChoices):
        YES = "yes", "Yes"
        NO = "no", "No"
        SEE_COMMENT = "see_comment", "See comment"

    submission = models.ForeignKey(
        Submission, on_delete=models.CASCADE, related_name="votes"
    )
    voter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="submission_votes",
    )
    choice = models.CharField(max_length=16, choices=Choice.choices)
    legacy_comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["voter__username", "voter_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["submission", "voter"],
                name="one_vote_per_submission_account",
            ),
            models.CheckConstraint(
                condition=models.Q(choice__in=["yes", "no", "see_comment"]),
                name="submission_vote_known_choice",
            ),
        ]

    def __str__(self):
        return f"{self.voter_id}: {self.choice} on submission {self.submission_id}"
