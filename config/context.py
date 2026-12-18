from django.utils.translation import gettext as _


def sidebar(request):
    ctx = {"js_text": {
        "working": _("Working on it…"), "uploading": _("Uploading…"),
        "network": _("Could not reach the server. Try again."),
        "confirm": _("Delete this dataset and its history?"),
        "delete": _("Yes, delete"), "rows": _("rows"),
        "truncated": _("Only the first 500 rows are shown."),
        "empty": _("The query ran but returned no rows."),
        "refused": _("This data can’t answer that question."),
        "throttled": _("Too many questions. Wait a bit and try again."),
        "noHistory": _("No questions yet."),
    }}
    if request.user.is_authenticated:
        ctx["sidebar_datasets"] = request.user.datasets.order_by("-created_at")[:5]
    return ctx
