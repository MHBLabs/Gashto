from django.http import JsonResponse
from django.db.models.deletion import ProtectedError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


def gateway(get_response):
    def handle(request):
        if request.META.get("HTTP_X_REAL_IP"):
            request.META["REMOTE_ADDR"] = request.META["HTTP_X_REAL_IP"]
        return get_response(request)
    return handle


class Pages(PageNumberPagination):
    page_size_query_param = "page_size"
    max_page_size = 100


class Limits:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/api/") and any(
                item.isdecimal() and (len(item) > 19 or int(item) > 2**63 - 1)
                for item in request.path.split("/")):
            return JsonResponse({"detail": "شناسه معتبر نیست."}, status=400)
        length = request.META.get("CONTENT_LENGTH") or "0"
        if not length.isdecimal() or len(length) > 10 or int(length) > 26 * 1024 * 1024:
            return JsonResponse({"detail": "حجم درخواست مجاز نیست."}, status=413)
        response = self.get_response(request)
        if request.path.startswith("/api/"):
            response["Cache-Control"] = "private, no-store"
            response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


def errors(exc, context):
    from rest_framework.views import exception_handler
    if isinstance(exc, ProtectedError):
        return Response({"detail": "این مورد وابستگی فعال دارد."}, status=409)
    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, list):
        response.data = {"detail": response.data}
    return response
