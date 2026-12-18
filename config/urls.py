from django.contrib.auth import views as auth
from django.urls import include, path

from accounts.views import register
from config import views
from datasets import api as datasets_api
from queries import api as queries_api

api = [
    path("datasets/", datasets_api.DatasetList.as_view()),
    path("datasets/<uuid:pk>/", datasets_api.DatasetDetail.as_view()),
    path("datasets/<uuid:pk>/questions/", queries_api.Questions.as_view()),
    path("questions/<uuid:pk>/csv/", queries_api.DownloadCSV.as_view()),
]

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("datasets/<uuid:pk>/", views.dataset_page, name="dataset"),
    path("questions/<uuid:pk>/print/", views.print_page, name="print"),
    path("register/", register, name="register"),
    path("login/", auth.LoginView.as_view(template_name="auth.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("account/password/", auth.PasswordChangeView.as_view(
        template_name="password_change.html", success_url="/account/password/done/"
    ), name="password_change"),
    path("account/password/done/", auth.PasswordChangeDoneView.as_view(
        template_name="password_change_done.html"
    ), name="password_change_done"),
    path("i18n/", include("django.conf.urls.i18n")),
    path("api/", include(api)),
]
