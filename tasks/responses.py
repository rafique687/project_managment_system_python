from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def success(data=None, message="Success.", status_code=status.HTTP_200_OK):
    return Response(
        {"success": True, "message": message, "data": data},
        status=status_code,
    )


def error(message, errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    body = {"success": False, "message": message}
    if errors is not None:
        body["errors"] = errors
    return Response(body, status=status_code)


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, exceptions.ValidationError):
        response.status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
        response.data = {
            "success": False,
            "message": "The given data was invalid.",
            "errors": response.data,
        }
    elif isinstance(exc, exceptions.PermissionDenied):
        response.data = {"success": False, "message": "Forbidden."}
    elif isinstance(exc, exceptions.NotAuthenticated):
        response.data = {"success": False, "message": "Unauthenticated."}
    else:
        response.data = {
            "success": False,
            "message": str(response.data.get("detail", "Request failed.")),
        }
    return response
