from pathlib import Path

from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Dataset
from .services.importer import ImportFailed, import_csv, preview

MAX_DATASETS = 5


def serialize(d):
    return {"id": str(d.id), "name": d.name, "row_count": d.row_count,
            "column_count": d.column_count, "columns": d.columns, "created_at": d.created_at}


class DatasetList(APIView):
    def get(self, request):
        return Response([serialize(d) for d in request.user.datasets.order_by("-created_at")])

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": _("Choose a CSV file.")}, status=400)
        if request.user.datasets.count() >= MAX_DATASETS:
            return Response({"detail": _("You can keep up to 5 datasets. Delete one first.")}, status=400)
        try:
            info = import_csv(upload, request.user)
        except ImportFailed as exc:
            return Response({"detail": str(exc)}, status=exc.status)
        name = (request.data.get("name") or Path(upload.name).stem).strip()[:100]
        try:
            dataset = Dataset.objects.create(owner=request.user, name=name or "data", **info)
        except Exception:
            Path(info["db_path"]).unlink(missing_ok=True)
            raise
        return Response(serialize(dataset), status=201)


class DatasetDetail(APIView):
    def get_object(self, request, pk):
        return get_object_or_404(Dataset, pk=pk, owner=request.user)

    def get(self, request, pk):
        dataset = self.get_object(request, pk)
        columns, rows = preview(dataset.db_path)
        return Response({**serialize(dataset), "preview": {"columns": columns, "rows": rows}})

    def delete(self, request, pk):
        self.get_object(request, pk).delete()
        return Response(status=204)
