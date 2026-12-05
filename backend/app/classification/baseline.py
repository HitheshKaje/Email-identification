"""Context-aware keyword baseline classifier for recruitment emails."""

from dataclasses import dataclass
import re
from app.models.enums import EmailCategory

_NOISE_PHRASES: tuple[str, ...] = (
    "electricity bill",
    "water bill",
    "gas bill",
    "power bill",
    "utility bill",
    "ready for payment",
    "amount due",
    "credit card",
    "debit card",
    "e-statement",
    "bank statement",
    "payment successful",
    "payment received",
    "paid via upi",
    "transaction id",
    "tax invoice",
    "billing statement",
    "has shipped",
    "out for delivery",
    "track your shipment",
    "parcel status",
    "order confirmed",
    "order status",
    "food order",
    "flight booking",
    "boarding pass",
    "netbanking transaction",
    "verification code",
    "one-time password",
    "password reset",
    "security alert",
    "new sign-in",
    "verify your email",
    "confirm your email",
    "fitness streak",
    "step goals",
    "promo code",
    "discount offer",
    "holiday offer",
    "offer ends",
    "annual plan",
    "buy today",
    "ebook",
    "energy assessment report",
    "deployment succeeded",
    "deployment failed",
    "preview deployment",
    "build succeeded",
    "build failed",
    "third-party oauth",
    "pull request",
    "free tier",
    "weekly digest",
    "daily rundown",
    "appeared in",
    "searches this week",
    "linkedin premium",
    "online course",
    "download your certificate",
    "live webinar",
    "insurance claim",
    "education loan",
    "personal loan",
    "mutual fund",
    "merit scholarship",
    "scholarship application",
    "semester exam",
    "examination application",
    "weekly update",
    "recharge",
    "cashback",
    "unsubscribe",
)

_CATEGORY_PHRASES: dict[EmailCategory, tuple[tuple[str, float], ...]] = {
    EmailCategory.INTERVIEW: (
        ("shortlisted for", 2.2),
        ("interview invitation", 2.6),
        ("interview invite", 2.5),
        ("invited for an interview", 2.4),
        ("invited for an in-person interview", 2.5),
        ("invite you to an interview", 2.4),
        ("technical interview", 2.4),
        ("hr interview", 2.3),
        ("phone screen", 2.2),
        ("system design interview", 2.4),
        ("managerial round", 2.1),
        ("panel interview", 2.3),
        ("interview schedule", 2.2),
        ("interview slot", 2.2),
        ("interview at", 2.1),
        ("scheduled interview", 2.2),
        ("video interview", 2.1),
        ("rescheduled interview", 2.2),
        ("interview rounds", 2.2),
    ),
    EmailCategory.OFFER_LETTER: (
        ("offer letter", 2.8),
        ("official offer", 2.7),
        ("offer of employment", 2.8),
        ("employment offer", 2.6),
        ("pleased to offer you", 2.7),
        ("delighted to offer you", 2.7),
        ("extend a full-time", 2.3),
        ("pre-placement offer", 2.6),
        ("compensation package", 2.2),
        ("joining date", 1.9),
        ("salary breakdown", 2.1),
        ("employment agreement", 2.3),
        ("accept your offer", 2.3),
    ),
    EmailCategory.ASSESSMENT: (
        ("online assessment", 2.6),
        ("coding assessment", 2.7),
        ("coding test", 2.5),
        ("technical assessment", 2.6),
        ("hackerrank", 2.5),
        ("codility", 2.5),
        ("codesignal", 2.5),
        ("mettl", 2.4),
        ("hirevue", 2.4),
        ("shl", 2.0),
        ("assessment link", 2.5),
        ("coding challenge", 2.3),
        ("aptitude and coding", 2.5),
        ("online technical test", 2.4),
        ("coding round", 2.2),
        ("technical screening test", 2.4),
        ("take-home python", 2.2),
        ("take-home assignment", 2.2),
    ),
    EmailCategory.RECRUITMENT_DRIVE: (
        ("recruitment drive", 2.7),
        ("placement drive", 2.7),
        ("campus drive", 2.6),
        ("hiring drive", 2.6),
        ("walk-in recruitment", 2.6),
        ("pooled campus", 2.5),
        ("placement cell", 2.4),
        ("training and placement", 2.5),
        ("pre-placement talk", 2.6),
        ("placement notification", 2.5),
        ("off-campus hiring", 2.5),
        ("off-campus placement", 2.6),
        ("career fair", 2.2),
        ("hiring event", 2.1),
    ),
    EmailCategory.INTERNSHIP: (
        ("internship opportunity", 2.6),
        ("internship opportunities", 2.6),
        ("internship program", 2.5),
        ("summer internship", 2.6),
        ("winter internship", 2.6),
        ("paid internship", 2.5),
        ("intern role", 2.3),
        ("intern opening", 2.4),
        ("software engineering intern", 2.5),
        ("developer intern", 2.4),
        ("monthly stipend", 1.9),
        ("summer intern", 2.3),
        ("flutter mobile intern", 2.4),
    ),
    EmailCategory.REJECTION: (
        ("regret to inform", 2.8),
        ("not moving forward", 2.8),
        ("not to move forward", 2.8),
        ("cannot move forward", 2.7),
        ("not selected", 2.7),
        ("not shortlisted", 2.7),
        ("no longer under consideration", 2.8),
        ("position has now been filled", 2.6),
        ("position filled", 2.4),
        ("unable to offer you", 2.6),
        ("unable to extend an offer", 2.6),
        ("other candidates", 2.2),
        ("application was unsuccessful", 2.8),
        ("will not be advancing", 2.6),
        ("will not be proceeding", 2.7),
    ),
    EmailCategory.APPLICATION_UPDATE: (
        ("application received", 2.4),
        ("received your application", 2.4),
        ("thank you for applying", 2.2),
        ("submitting your application", 2.2),
        ("application status", 2.0),
        ("under review", 1.9),
        ("under evaluation", 1.9),
        ("moved to hiring manager", 2.5),
        ("application progress", 2.2),
        ("application submitted", 2.2),
        ("background verification", 2.2),
        ("candidate profile", 1.8),
        ("application reference", 2.1),
        ("hiring team reviews", 2.3),
        ("hiring committee", 2.3),
    ),
    EmailCategory.JOB: (
        ("we are hiring", 2.3),
        ("is hiring", 2.1),
        ("actively hiring", 2.4),
        ("job opportunity", 2.4),
        ("job opening", 2.4),
        ("engineer opening", 2.2),
        ("developer opening", 2.2),
        ("engineer role", 1.9),
        ("developer role", 1.9),
        ("job alert", 2.2),
        ("full-time opening", 2.4),
        ("full-time position", 2.3),
        ("full-time role", 2.2),
        ("submit your application", 1.9),
        ("apply for this role", 2.2),
        ("apply for the position", 2.3),
        ("apply for our", 1.9),
        ("job description", 2.1),
        ("matching your resume", 2.4),
        ("invite you to apply", 2.3),
        ("send your updated cv", 2.3),
    ),
}

_RECRUITING_SENDER_RE = re.compile(
    r"(careers|recruiting|recruitment|talent|jobs|hiring|placement|tpo|internships|offers|peopleops|onboarding|greenhouse\.io|lever\.co|ashbyhq\.com|myworkday(?:jobs)?\.com|icims\.com|smartrecruiters\.com|bamboohr\.com|naukri\.com|indeed\.com|internshala\.com|unstop\.com|wellfound\.com|instahyre\.com|hackerrank|codility|codesignal|mettl|hirevue|(?:^|[<\s.])(?:hr|jobs)@)",
    re.IGNORECASE,
)

_RECRUITMENT_CONTEXT_RE = re.compile(
    r"\b(job|jobs|career|careers|recruit(?:ing|er|ment)?|hiring|candidate|candidacy|resume|cv|interview(?:s|ing)?|intern(?:ship|ships)?|placement|offer\s+(?:letter|of\s+employment)|pre-placement|ppo|compensation|salary|ctc|stipend|onboarding|role|position|opening|fresher|shortlisted|walk-in|software\s+(?:engineer|developer)|backend\s+(?:engineer|developer)|frontend\s+(?:engineer|developer)|full[\s-]?stack|data\s+(?:analyst|scientist|engineer)|devops|product\s+manager|qa\s+automation|workday|greenhouse|lever|hackerrank|codility|codesignal|mettl|hirevue|tpo|naukri|internshala|unstop)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class BaselineResult:
    category: EmailCategory
    scores: dict[EmailCategory, float]
    best_job_score: float
    noise_hits: int
    has_recruiting_sender: bool
    has_recruitment_context: bool = False

    @property
    def is_non_job_noise(self) -> bool:
        if self.noise_hits > 0 and (
            not self.has_recruitment_context or self.best_job_score < 2.6
        ):
            return True
        return False


class KeywordContextBaseline:
    """Evaluates contextual multi-word phrases and enforces genuine recruitment context."""

    def evaluate(
        self, subject: str, body: str, sender: str = ""
    ) -> BaselineResult:
        subject_lower = (subject or "").lower()
        body_lower = (body or "").lower()
        sender_lower = (sender or "").lower()
        combined = f"{subject_lower}\n{body_lower}"
        full_context = f"{combined}\n{sender_lower}"

        noise_hits = sum(1 for phrase in _NOISE_PHRASES if phrase in combined)
        has_recruiting_sender = bool(_RECRUITING_SENDER_RE.search(sender or ""))
        has_recruitment_context = has_recruiting_sender or bool(
            _RECRUITMENT_CONTEXT_RE.search(full_context)
        )

        scores: dict[EmailCategory, float] = {
            cat: 0.0 for cat in EmailCategory.job_categories()
        }

        for category, phrases in _CATEGORY_PHRASES.items():
            total = 0.0
            for phrase, weight in phrases:
                if phrase in subject_lower:
                    total += weight * 1.35
                elif phrase in body_lower:
                    total += weight
            if total > 0 and has_recruiting_sender:
                total += 0.35
            scores[category] = total

        best_cat = max(scores, key=lambda c: scores[c])
        best_score = scores[best_cat]

        if (
            not has_recruitment_context
            or best_score < 1.8
            or (noise_hits > 0 and best_score < 2.6)
        ):
            predicted = EmailCategory.OTHER
        else:
            predicted = best_cat

        return BaselineResult(
            category=predicted,
            scores=scores,
            best_job_score=best_score,
            noise_hits=noise_hits,
            has_recruiting_sender=has_recruiting_sender,
            has_recruitment_context=has_recruitment_context,
        )
