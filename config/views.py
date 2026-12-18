from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from datasets.models import Dataset
from datasets.services.importer import preview
from queries.models import Question


@login_required
def dashboard(request):
    datasets = request.user.datasets.order_by("-created_at")
    questions = Question.objects.filter(dataset__owner=request.user)
    total = questions.count()
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(13, -1, -1)]
    activity = {
        "labels": [d.strftime("%m/%d") for d in days],
        "values": [questions.filter(created_at__date=d).count() for d in days],
    }
    return render(request, "dashboard.html", {
        "datasets": datasets,
        "total_rows": datasets.aggregate(n=Sum("row_count"))["n"] or 0,
        "total_questions": total,
        "success_rate": round(100 * questions.filter(status="success").count() / total) if total else 0,
        "activity": activity,
    })


def sample_questions(columns):
    from django.utils.translation import gettext as _
    numbers = [c["name"] for c in columns if c["type"] in ("INTEGER", "REAL")]
    texts = [c["name"] for c in columns if c["type"] == "TEXT"]
    dates = [c["name"] for c in columns if c["type"] == "DATE"]
    out = [_("How many rows are there?")]
    if numbers and texts:
        out.append(_("What is the total %(num)s for each %(cat)s?") % {"num": numbers[0], "cat": texts[0]})
    if numbers and dates:
        out.append(_("Show the total %(num)s by %(date)s") % {"num": numbers[0], "date": dates[0]})
    elif numbers:
        out.append(_("What is the average %(num)s?") % {"num": numbers[0]})
    elif texts:
        out.append(_("How many rows are there for each %(cat)s?") % {"cat": texts[0]})
    if len(out) < 3:
        out.append(_("Show the first 10 rows"))
    return out[:3]


@login_required
def dataset_page(request, pk):
    dataset = get_object_or_404(Dataset, pk=pk, owner=request.user)
    columns, rows = preview(dataset.db_path)
    return render(request, "dataset.html", {
        "dataset": dataset, "columns": columns, "rows": rows,
        "samples": sample_questions(dataset.columns),
    })


@login_required
def print_page(request, pk):
    question = get_object_or_404(Question, pk=pk, dataset__owner=request.user, status="success")
    return render(request, "print.html", {
        "q": question, "report": {"result": question.result, "chart": question.chart},
    })
