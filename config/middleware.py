class IgnoreBrowserLanguageMiddleware:
    """First visit is always English; only the language cookie changes it."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.META.pop("HTTP_ACCEPT_LANGUAGE", None)
        return self.get_response(request)
