from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.utils import timezone

from .models import Establishment, Review, InspectionReport, Violation
from .forms import InspectionUploadForm
from .analysis import (
    extract_text_from_pdf, analyze_text,
    compute_inspection_risk, analyze_review_complaints
)


# ── Auth Views ────────────────────────────────────────────────────────────────

def inspector_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard_home')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '').strip()
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect(request.GET.get('next', 'dashboard_home'))
        else:
            messages.error(request, 'Invalid credentials. Please try again.')
    return render(request, 'dashboard/login.html')


def inspector_logout(request):
    logout(request)
    return redirect('inspector_login')


# ── Dashboard ─────────────────────────────────────────────────────────────────

@login_required
def dashboard_home(request):
    establishments = Establishment.objects.all().order_by('-priority_score')

    # Search and Filters
    query = request.GET.get('q', '').strip()
    if query:
        establishments = establishments.filter(name__icontains=query)

    risk_filter = request.GET.get('risk', '')
    if risk_filter == 'Critical':
        establishments = establishments.filter(priority_score__gte=81)
    elif risk_filter == 'High':
        establishments = establishments.filter(priority_score__gte=61, priority_score__lt=81)
    elif risk_filter == 'Medium':
        establishments = establishments.filter(priority_score__gte=31, priority_score__lt=61)
    elif risk_filter == 'Low':
        establishments = establishments.filter(priority_score__lt=31)

    reg_filter = request.GET.get('registration', '')
    if reg_filter:
        establishments = establishments.filter(registration_status=reg_filter)

    all_est = Establishment.objects.all()
    total_count    = all_est.count()
    critical_count = all_est.filter(priority_score__gte=81).count()
    high_count     = all_est.filter(priority_score__gte=61, priority_score__lt=81).count()
    medium_count   = all_est.filter(priority_score__gte=31, priority_score__lt=61).count()
    low_count      = all_est.filter(priority_score__lt=31).count()

    # Inspections due = last inspection > 180 days ago or never inspected
    from datetime import timedelta
    cutoff = timezone.now().date() - timedelta(days=180)
    due_count = all_est.filter(
        Q(last_inspection_date__lt=cutoff) | Q(last_inspection_date__isnull=True)
    ).count()

    context = {
        'establishments': establishments,
        'total_count': total_count,
        'critical_count': critical_count,
        'high_count': high_count,
        'medium_count': medium_count,
        'low_count': low_count,
        'due_count': due_count,
        'query': query,
        'risk_filter': risk_filter,
        'reg_filter': reg_filter,
    }
    return render(request, 'dashboard/home.html', context)


# ── Establishment Detail ───────────────────────────────────────────────────────

@login_required
def establishment_detail(request, pk):
    establishment = get_object_or_404(Establishment, pk=pk)
    reviews = establishment.reviews.all().order_by('-date')
    inspections = establishment.inspections.prefetch_related('violations').order_by('-date')

    # Score breakdown
    breakdown = establishment.get_score_breakdown()

    # Evidence-based "Why this priority?" bullets
    reasons = []
    neg_reviews = reviews.filter(sentiment='Negative').count()
    if neg_reviews > 0:
        reasons.append(f"{neg_reviews} negative customer review{'s' if neg_reviews > 1 else ''} flagging safety or hygiene concerns.")

    # Detect all unique complaint categories across reviews
    all_complaint_cats = set()
    for r in reviews:
        for c in r.get_complaints_list():
            all_complaint_cats.add(c)
    if all_complaint_cats:
        reasons.append(f"Customer reviews mention: {', '.join(sorted(all_complaint_cats))}.")

    # Inspection violations summary
    critical_viols = Violation.objects.filter(report__establishment=establishment, severity='Critical').count()
    major_viols    = Violation.objects.filter(report__establishment=establishment, severity='Major').count()
    if critical_viols > 0:
        reasons.append(f"{critical_viols} Critical violation{'s' if critical_viols > 1 else ''} found in past inspection reports.")
    if major_viols > 0:
        reasons.append(f"{major_viols} Major violation{'s' if major_viols > 1 else ''} found in past inspection reports.")

    days = establishment.days_since_inspection
    if days >= 365:
        reasons.append(f"Last inspection was over {days} days ago — significantly overdue.")
    elif days >= 180:
        reasons.append(f"Last inspection was {days} days ago — approaching inspection threshold.")

    if establishment.registration_status == 'Unregistered':
        reasons.append("Establishment is not officially registered with the food safety authority.")
    elif establishment.registration_status == 'Pending':
        reasons.append("Registration is pending — compliance not yet verified.")

    if not reasons:
        reasons.append("No significant risk signals detected. Establishment appears to be maintaining acceptable standards.")

    # Analytics data for this establishment's charts
    sentiments = {
        'Positive': reviews.filter(sentiment='Positive').count(),
        'Neutral':  reviews.filter(sentiment='Neutral').count(),
        'Negative': reviews.filter(sentiment='Negative').count(),
    }

    # Complaint breakdown per category
    complaint_counts = {}
    for r in reviews:
        for c in r.get_complaints_list():
            complaint_counts[c] = complaint_counts.get(c, 0) + 1

    # Violation severity breakdown
    violation_counts = {
        'Critical': critical_viols,
        'Major':    major_viols,
        'Minor':    Violation.objects.filter(report__establishment=establishment, severity='Minor').count(),
    }

    context = {
        'establishment': establishment,
        'reviews': reviews,
        'inspections': inspections,
        'breakdown': breakdown,
        'reasons': reasons,
        'sentiments': sentiments,
        'complaint_counts': complaint_counts,
        'violation_counts': violation_counts,
    }
    return render(request, 'dashboard/detail.html', context)


# ── Upload Inspection Report ───────────────────────────────────────────────────

@login_required
def upload_inspection(request):
    detected_violations = None
    saved_report = None

    if request.method == 'POST':
        form = InspectionUploadForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save()
            saved_report = report

            # Extract + analyse PDF text
            if report.pdf_report:
                text = extract_text_from_pdf(report.pdf_report)
            else:
                text = report.notes  # Fall back to notes field if no PDF

            violations_data = analyze_text(text)
            detected_violations = violations_data

            # Save violations to DB
            for v in violations_data:
                Violation.objects.create(
                    report=report,
                    severity=v['severity'],
                    description=v['description']
                )

            # Recalculate inspection risk for the establishment
            est = report.establishment
            new_insp_risk = compute_inspection_risk(violations_data)

            # Blend with existing score (average if there are older reports)
            all_reports = est.inspections.all()
            if all_reports.count() > 1:
                # Weight new report more heavily (60/40)
                est.inspection_risk_score = int(round(new_insp_risk * 0.6 + est.inspection_risk_score * 0.4))
            else:
                est.inspection_risk_score = new_insp_risk

            est.last_inspection_date = report.date
            est.priority_score = est.compute_priority_score()
            est.save()

            if not violations_data:
                messages.success(request, f"Report uploaded for {est.name}. No violations detected in the document.")
            else:
                messages.warning(request, f"Report uploaded for {est.name}. {len(violations_data)} violation(s) detected. Priority score updated.")

            # Redirect to establishment detail on success
            return redirect('establishment_detail', pk=est.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # Pre-select establishment if passed as query param
        est_id = request.GET.get('establishment')
        initial = {'establishment': est_id} if est_id else {}
        form = InspectionUploadForm(initial=initial)

    context = {
        'form': form,
        'detected_violations': detected_violations,
        'saved_report': saved_report,
    }
    return render(request, 'dashboard/upload.html', context)


# ── About ─────────────────────────────────────────────────────────────────────

@login_required
def about(request):
    return render(request, 'dashboard/about.html')
