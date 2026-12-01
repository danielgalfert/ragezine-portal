from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils.html import escape


THANK_YOU = "Thank you so much for submitting your work to RAGE Zine Volume 4!"
RECEIVED = "We have received your submission(s) and we’re so grateful that you want to be part of our independent feminist zine."
REVIEW = (
    "Every piece we receive is read, looked at and considered with care by the RAGE Collective, "
    "our team of international volunteers. Last year we received more than 500 submissions "
    "from over 300 artists, writers and activists around the world, and we're expecting Vol. 4 "
    "to be even bigger."
)
DEADLINE = (
    "Submissions close on 1 February 2027, and you can expect to hear back from us by April 2027, "
    "once the deadline has passed and we’ve had a chance to consider all contributions."
)
SELECTION = (
    "If your work is selected, we'll contact you with details about which piece(s) we'd like to include, "
    "the editing process if relevant, and the next steps for publication in the print and digital issue."
)
LAUNCH = (
    "RAGE Zine Vol. 4 will launch in Copenhagen in June 2027. While you wait, please keep an eye on "
    "our Instagram @ragezine and our Substack, All the RAGE, for updates on our work."
)
AUTOMATED_NOTE = (
    "This is an automated message, so please don't reply to this email. If you need to update or "
    "withdraw your submission, or have any questions, contact us at submit@ragezine.com with your "
    "artist name and the submission reference."
)
SAVE_NOTE = "Please save this email as confirmation of your submission."


def _receipt_body(submission):
    sections = [
        "RAGE ZINE",
        f"Hi {submission.artist_name},",
        THANK_YOU,
        RECEIVED,
        "SUBMISSION REFERENCE",
        f"#{submission.pk}",
        "What happens next?",
        REVIEW,
        DEADLINE,
        SELECTION,
        LAUNCH,
        "All the love & rage,",
        "RAGE Zine",
        AUTOMATED_NOTE,
        SAVE_NOTE,
    ]
    return "\n\n".join(sections) + "\n"


def _receipt_html(submission):
    artist_name = escape(submission.artist_name)
    reference = escape(str(submission.pk))

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;padding:0;background:#fff7f4;color:#211b1a;font-family:Arial,Helvetica,sans-serif;">
  <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="background:#fff7f4;">
    <tr><td align="center" style="padding:32px 16px;">
      <table role="presentation" cellpadding="0" cellspacing="0" width="600" style="width:100%;max-width:600px;background:#ffffff;border:1px solid #ffd1c8;border-radius:12px;">
        <tr><td style="padding:22px 36px;background:#FF3B1F;border-radius:12px 12px 0 0;">
          <span style="color:#211b1a;font-size:16px;font-weight:800;letter-spacing:0.16em;">RAGE ZINE</span>
        </td></tr>
        <tr><td style="padding:36px;font-size:16px;line-height:1.7;">
          <p style="margin:0 0 18px;font-size:16px;line-height:1.6;">Hi {artist_name},</p>
          <p style="margin:0 0 16px;font-size:16px;line-height:1.7;"><strong>{escape(THANK_YOU)}</strong></p>
          <p style="margin:0 0 26px;font-size:16px;line-height:1.7;">{escape(RECEIVED)}</p>
          <table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="background:#fff0eb;border-left:4px solid #FF3B1F;">
            <tr><td style="padding:16px 20px;">
              <strong style="display:block;color:#211b1a;font-size:16px;line-height:1.5;">SUBMISSION REFERENCE</strong>
              <strong style="display:block;color:#211b1a;font-size:16px;line-height:1.5;">#{reference}</strong>
            </td></tr>
          </table>
          <p style="margin:28px 0 16px;font-size:16px;line-height:1.7;"><strong>What happens next?</strong></p>
          <p style="margin:0 0 16px;font-size:16px;line-height:1.7;">{escape(REVIEW)}</p>
          <p style="margin:0 0 16px;font-size:16px;line-height:1.7;">{escape(DEADLINE)}</p>
          <p style="margin:0 0 16px;font-size:16px;line-height:1.7;">{escape(SELECTION)}</p>
          <p style="margin:0 0 26px;font-size:16px;line-height:1.7;">{escape(LAUNCH)}</p>
          <p style="margin:0 0 16px;font-size:16px;line-height:1.7;">All the love &amp; rage,</p>
          <p style="margin:0;font-size:16px;line-height:1.7;"><strong>RAGE Zine</strong></p>
        </td></tr>
        <tr><td style="padding:22px 36px;border-top:1px solid #ffd1c8;color:#665d5a;font-size:13px;line-height:1.5;">
          <p style="margin:0 0 12px;">This is an automated message, so please don't reply to this email. If you need to update or withdraw your submission, or have any questions, contact us at <strong>submit@ragezine.com</strong> with your artist name and the submission reference.</p>
          <p style="margin:0;">{escape(SAVE_NOTE)}</p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


def send_submission_receipt(submission):
    from_email = settings.SUBMISSION_EMAIL_FROM.strip()
    if not submission.email or not from_email:
        return 0

    message = EmailMultiAlternatives(
        subject=settings.SUBMISSION_EMAIL_SUBJECT.strip().replace("Rage Zine", "RAGE Zine"),
        body=_receipt_body(submission),
        from_email=from_email,
        to=[submission.email],
    )
    message.attach_alternative(_receipt_html(submission), "text/html")
    return message.send(fail_silently=False)


def send_batch_receipt(submission, works):
    if not works:
        return 0
    return send_submission_receipt(submission)
