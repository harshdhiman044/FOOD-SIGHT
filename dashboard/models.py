from django.db import models
from django.utils import timezone


class Establishment(models.Model):
    REGISTRATION_CHOICES = [
        ('Registered', 'Registered'),
        ('Pending', 'Pending'),
        ('Unregistered', 'Unregistered'),
    ]

    name = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    registration_status = models.CharField(max_length=50, choices=REGISTRATION_CHOICES)

    # Stored scores (updated after each analysis)
    priority_score = models.IntegerField(default=0)
    review_risk_score = models.IntegerField(default=0)
    inspection_risk_score = models.IntegerField(default=0)
    last_inspection_date = models.DateField(null=True, blank=True)

    @property
    def days_since_inspection(self):
        if self.last_inspection_date:
            return (timezone.now().date() - self.last_inspection_date).days
        return 999  # Never inspected — treat as very old

    def compute_priority_score(self):
        """
        Transparent weighted formula:
          Review Risk      × 0.40
          Inspection Risk  × 0.40
          Recency penalty  × 0.10  (capped at 100)
          Registration     × 0.10
        """
        # Recency: 0 = recent (≤30 days), 100 = overdue (≥365 days)
        days = self.days_since_inspection
        recency_score = min(100, int((days / 365) * 100))

        # Registration: 0 = registered, 50 = pending, 100 = unregistered
        reg_score = {'Registered': 0, 'Pending': 50, 'Unregistered': 100}.get(self.registration_status, 50)

        score = (
            self.review_risk_score * 0.40
            + self.inspection_risk_score * 0.40
            + recency_score * 0.10
            + reg_score * 0.10
        )
        return min(100, int(round(score)))

    def get_score_breakdown(self):
        """Returns dict of each component for display."""
        days = self.days_since_inspection
        recency_score = min(100, int((days / 365) * 100))
        reg_score = {'Registered': 0, 'Pending': 50, 'Unregistered': 100}.get(self.registration_status, 50)
        return {
            'review_component': round(self.review_risk_score * 0.40, 1),
            'inspection_component': round(self.inspection_risk_score * 0.40, 1),
            'recency_component': round(recency_score * 0.10, 1),
            'registration_component': round(reg_score * 0.10, 1),
            'recency_score': recency_score,
            'reg_score': reg_score,
            'days_since': days,
        }

    def get_risk_level(self):
        s = self.priority_score
        if s >= 81:
            return 'Critical'
        elif s >= 61:
            return 'High'
        elif s >= 31:
            return 'Medium'
        return 'Low'

    def __str__(self):
        return self.name


class Review(models.Model):
    SENTIMENT_CHOICES = [
        ('Positive', 'Positive'),
        ('Neutral', 'Neutral'),
        ('Negative', 'Negative'),
    ]

    establishment = models.ForeignKey(Establishment, on_delete=models.CASCADE, related_name='reviews')
    date = models.DateField()
    sentiment = models.CharField(max_length=20, choices=SENTIMENT_CHOICES)
    content = models.TextField()
    # Comma-separated detected complaint categories e.g. "Hygiene, Pests"
    complaints_detected = models.CharField(max_length=500, blank=True)

    def get_complaints_list(self):
        if self.complaints_detected:
            return [c.strip() for c in self.complaints_detected.split(',') if c.strip()]
        return []

    def __str__(self):
        return f"Review for {self.establishment.name} on {self.date}"


class InspectionReport(models.Model):
    establishment = models.ForeignKey(Establishment, on_delete=models.CASCADE, related_name='inspections')
    date = models.DateField()
    inspector_name = models.CharField(max_length=100)
    pdf_report = models.FileField(upload_to='inspection_reports/', null=True, blank=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Inspection for {self.establishment.name} on {self.date}"


class Violation(models.Model):
    SEVERITY_CHOICES = [
        ('Critical', 'Critical'),
        ('Major', 'Major'),
        ('Minor', 'Minor'),
    ]

    report = models.ForeignKey(InspectionReport, on_delete=models.CASCADE, related_name='violations')
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    description = models.TextField()

    def __str__(self):
        return f"{self.severity} – {self.description[:60]}"


# ── Future Customer / Citizen Reporting System (scaffold only) ─────────────────

class ReportedEstablishment(models.Model):
    """
    A location flagged by citizens as potentially unregistered or unsafe.
    Multiple CitizenReports can point to the same ReportedEstablishment.
    Inspector reviews and takes official action — never automatically labelled unsafe.
    """
    STATUS_CHOICES = [
        ('pending_review', 'Pending Review'),
        ('under_investigation', 'Under Investigation'),
        ('verified_registered', 'Verified – Registered'),
        ('verified_unregistered', 'Verified – Unregistered'),
        ('closed', 'Closed'),
    ]
    name = models.CharField(max_length=255, blank=True)
    address = models.CharField(max_length=500)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending_review')
    linked_establishment = models.ForeignKey(
        Establishment, null=True, blank=True, on_delete=models.SET_NULL,
        help_text="If matched to a registered establishment"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    inspector_notes = models.TextField(blank=True)

    def report_count(self):
        return self.citizen_reports.count()

    def __str__(self):
        return self.address


class CitizenReport(models.Model):
    """
    A single customer report about a suspected unregistered/unsafe establishment.
    """
    STATUS_CHOICES = [
        ('submitted', 'Submitted'),
        ('reviewed', 'Reviewed by Inspector'),
        ('actioned', 'Actioned'),
    ]
    reported_establishment = models.ForeignKey(
        ReportedEstablishment, on_delete=models.CASCADE, related_name='citizen_reports'
    )
    reporter = models.ForeignKey(
        'auth.User', null=True, blank=True, on_delete=models.SET_NULL,
        help_text="The customer who submitted the report"
    )
    description = models.TextField()
    photo = models.FileField(upload_to='citizen_reports/', null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='submitted')

    def __str__(self):
        return f"Report by {self.reporter} at {self.reported_establishment}"
