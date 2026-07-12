# backend/app/services/email_service.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional
from loguru import logger
from app.config import settings


class EmailService:
    def __init__(self):
        self.smtp_host = settings.MAIL_SERVER
        self.smtp_port = settings.MAIL_PORT
        self.smtp_user = settings.MAIL_USERNAME
        self.smtp_password = settings.MAIL_PASSWORD
        self.from_email = settings.MAIL_FROM
        self.from_name = settings.MAIL_FROM_NAME
        self.use_starttls = settings.MAIL_STARTTLS

    def _html_template(
        self,
        title: str,
        message: str,
        cta_url: Optional[str] = None,
        cta_text: str = "View Details",
    ) -> str:
        cta_block = ""
        if cta_url:
            cta_block = f"""
            <div style="text-align:center;margin-top:24px;">
                <a href="{cta_url}"
                   style="background:#4F46E5;color:#fff;padding:12px 28px;
                          border-radius:6px;text-decoration:none;font-weight:600;">
                    {cta_text}
                </a>
            </div>"""
        return f"""<!DOCTYPE html>
        <html>
        <body style="font-family:Arial,sans-serif;background:#f4f4f4;padding:20px;">
          <div style="max-width:600px;margin:auto;background:#fff;border-radius:10px;
                      padding:32px;box-shadow:0 2px 8px rgba(0,0,0,0.1);">
            <div style="text-align:center;margin-bottom:24px;">
              <h1 style="color:#4F46E5;font-size:24px;margin:0;">RecoverBD</h1>
              <p style="color:#6B7280;font-size:13px;margin:4px 0 0;">
                AI-Powered Lost &amp; Found Intelligence
              </p>
            </div>
            <h2 style="color:#111827;font-size:18px;">{title}</h2>
            <p style="color:#374151;line-height:1.6;">{message}</p>
            {cta_block}
            <hr style="border:none;border-top:1px solid #E5E7EB;margin:28px 0;">
            <p style="color:#9CA3AF;font-size:12px;text-align:center;">
              RecoverBD — Helping Bangladesh recover what matters.
            </p>
          </div>
        </body>
        </html>"""

    def send(
        self,
        to_email: str,
        to_name: str,
        subject: str,
        title: str,
        message: str,
        cta_url: Optional[str] = None,
        cta_text: str = "View Details",
    ) -> bool:
        # Skip silently if email not configured
        if not self.smtp_user or not self.smtp_password:
            logger.warning(f"Email not configured — skipping send to {to_email}")
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{self.from_name} <{self.from_email}>"
            msg["To"] = f"{to_name} <{to_email}>"
            msg.attach(
                MIMEText(
                    self._html_template(title, message, cta_url, cta_text),
                    "html",
                )
            )

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.ehlo()
                if self.use_starttls:
                    server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.from_email, to_email, msg.as_string())

            logger.info(f"Email sent → {to_email} | {subject}")
            return True

        except Exception as e:
            logger.error(f"Email failed → {to_email} | {e}")
            return False

    # ─── Typed helpers ─────────────────────────────────────────────────────────

    def send_match_found(
        self,
        to_email: str,
        to_name: str,
        item_name: str,
        confidence: float,
        item_url: str,
    ) -> bool:
        return self.send(
            to_email=to_email,
            to_name=to_name,
            subject="🎯 Match Found for Your Item – RecoverBD",
            title="Great News! A Potential Match Was Found",
            message=(
                f"Hi {to_name}, our AI engine found a potential match for "
                f"<strong>{item_name}</strong> with a confidence score of "
                f"<strong>{confidence:.1f}%</strong>. "
                f"Review the match and submit a claim if it's yours."
            ),
            cta_url=item_url,
            cta_text="View Match",
        )

    def send_claim_submitted(
        self,
        to_email: str,
        to_name: str,
        item_name: str,
        claim_url: str,
    ) -> bool:
        return self.send(
            to_email=to_email,
            to_name=to_name,
            subject="📋 Claim Submitted – RecoverBD",
            title="Your Claim Has Been Submitted",
            message=(
                f"Hi {to_name}, your claim for <strong>{item_name}</strong> "
                f"has been submitted successfully. Our team will review it shortly."
            ),
            cta_url=claim_url,
            cta_text="Track Claim",
        )

    def send_claim_approved(
        self,
        to_email: str,
        to_name: str,
        item_name: str,
        claim_url: str,
    ) -> bool:
        return self.send(
            to_email=to_email,
            to_name=to_name,
            subject="✅ Claim Approved – RecoverBD",
            title="Your Claim Has Been Approved!",
            message=(
                f"Hi {to_name}, your claim for <strong>{item_name}</strong> "
                f"has been approved. Please coordinate with the finder to retrieve your item."
            ),
            cta_url=claim_url,
            cta_text="View Claim",
        )

    def send_claim_rejected(
        self,
        to_email: str,
        to_name: str,
        item_name: str,
        reason: str,
    ) -> bool:
        return self.send(
            to_email=to_email,
            to_name=to_name,
            subject="❌ Claim Rejected – RecoverBD",
            title="Your Claim Was Not Approved",
            message=(
                f"Hi {to_name}, your claim for <strong>{item_name}</strong> "
                f"was rejected. Reason: <em>{reason}</em>. "
                f"You may resubmit with additional proof."
            ),
        )

    def send_founder_claim_alert(
        self,
        event: str,
        claimant_name: str,
        item_name: str,
        confidence: Optional[float] = None,
        reviewer_name: Optional[str] = None,
        reason: Optional[str] = None,
        review_url: Optional[str] = None,
    ) -> bool:
        """Notify the founder/admin whenever a claim is submitted or resolved.

        `event` is one of: "submitted", "approved", "rejected".
        Sends to the configured MAIL_FROM address (the founder inbox).
        """
        founder_email = self.from_email
        founder_name = self.from_name

        event_meta = {
            "submitted": (
                "📥 New Claim Submitted",
                "A New Claim Needs Attention",
                (
                    f"<strong>{claimant_name}</strong> just submitted a claim on "
                    f"<strong>{item_name}</strong>. Review it and decide whether to "
                    f"approve or reject the claim."
                ),
                "Review Claim",
            ),
            "approved": (
                "✅ Claim Approved",
                "A Claim Was Approved",
                (
                    f"The claim by <strong>{claimant_name}</strong> for "
                    f"<strong>{item_name}</strong> was approved"
                    + (f" by <strong>{reviewer_name}</strong>" if reviewer_name else "")
                    + "."
                ),
                "View Claim",
            ),
            "rejected": (
                "❌ Claim Rejected",
                "A Claim Was Rejected",
                (
                    f"The claim by <strong>{claimant_name}</strong> for "
                    f"<strong>{item_name}</strong> was rejected"
                    + (f" by <strong>{reviewer_name}</strong>" if reviewer_name else "")
                    + (f". Reason: <em>{reason}</em>" if reason else "")
                    + "."
                ),
                "View Claim",
            ),
        }

        subject, title, message, cta_text = event_meta.get(
            event, event_meta["submitted"]
        )

        if confidence is not None:
            message += (
                f"<br><br>AI match confidence: <strong>{confidence:.1f}%</strong>."
            )

        return self.send(
            to_email=founder_email,
            to_name=founder_name,
            subject=f"{subject} – RecoverBD",
            title=title,
            message=message,
            cta_url=review_url,
            cta_text=cta_text,
        )

    def send_org_verified(
        self,
        to_email: str,
        to_name: str,
        org_name: str,
    ) -> bool:
        return self.send(
            to_email=to_email,
            to_name=to_name,
            subject="✅ Organization Verified – RecoverBD",
            title="Your Organization Has Been Verified",
            message=(
                f"Hi {to_name}, <strong>{org_name}</strong> has been verified on RecoverBD. "
                f"You now have full access to all organization features."
            ),
        )

    def send_org_rejected(
        self,
        to_email: str,
        to_name: str,
        org_name: str,
        reason: str,
    ) -> bool:
        return self.send(
            to_email=to_email,
            to_name=to_name,
            subject="❌ Organization Rejected – RecoverBD",
            title="Organization Verification Failed",
            message=(
                f"Hi {to_name}, <strong>{org_name}</strong> was not verified. "
                f"Reason: <em>{reason}</em>. Please contact support for assistance."
            ),
        )


# Singleton — import this everywhere
email_service = EmailService()
