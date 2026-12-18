import csv
import time

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.translation import get_language, gettext as _
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from datasets.models import Dataset
from datasets.services.normalize import normalize

from .models import Question
from .services.graph import run_graph
from .services.llm import LLMClient, LLMUnavailable

llm_client_class = LLMClient  # tests swap this


class MinuteThrottle(UserRateThrottle):
    scope = "q_minute"


class DayThrottle(UserRateThrottle):
    scope = "q_day"


def serialize(q):
    return {"id": str(q.id), "text": q.text, "status": q.status, "attempts": q.attempts,
            "sql": q.sql, "result": q.result or None, "chart": q.chart,
            "error_message": q.error_message or None}


class Questions(ListAPIView):
    def get_throttles(self):
        return [MinuteThrottle(), DayThrottle()] if self.request.method == "POST" else []

    def dataset(self):
        return get_object_or_404(Dataset, pk=self.kwargs["pk"], owner=self.request.user)

    def list(self, request, *args, **kwargs):
        page = self.paginate_queryset(self.dataset().questions.order_by("-created_at"))
        return self.get_paginated_response([serialize(q) for q in page])

    def post(self, request, pk):
        dataset = self.dataset()
        text = request.data.get("text") if hasattr(request.data, "get") else None
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            return Response({"detail": _("Write a question of up to 500 characters.")}, status=400)
        text = normalize(text.strip())
        language = "Persian" if get_language() == "fa" else "English"
        started = time.monotonic()
        try:
            state = run_graph(llm_client_class(), text, dataset.columns, dataset.db_path, language)
        except LLMUnavailable:
            return Response({"detail": _("The language model is not reachable. Check that it is running.")},
                            status=502)
        if state.get("refusal"):
            status, error = "refused", state["refusal"]
        elif state.get("result") and not state.get("error"):
            status, error = "success", ""
        else:
            status, error = "failed", _("I couldn’t build a working query. Try rephrasing the question.")
        q = Question.objects.create(
            dataset=dataset, text=text, sql=state.get("sql", ""), status=status,
            error_message=error, result=state.get("result") or {}, chart=state.get("chart"),
            attempts=state["attempts"], duration_ms=int((time.monotonic() - started) * 1000))
        return Response(serialize(q), status=201)


def neutralize(value):
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


class DownloadCSV(APIView):
    def get(self, request, pk):
        q = get_object_or_404(Question, pk=pk, dataset__owner=request.user, status="success")
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="datachat-result.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow([neutralize(c) for c in q.result["columns"]])
        writer.writerows([[neutralize(v) for v in row] for row in q.result["rows"]])
        return response
