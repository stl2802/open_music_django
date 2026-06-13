from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken


@api_view(["GET"])
@permission_classes([AllowAny])
def oauth_success(request):
    user = request.user

    if user.is_authenticated:
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "success": True,
                "message": "Успешная авторизация",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "is_artist": user.is_artist,
                },
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
            },
            status=status.HTTP_200_OK,
        )

    return Response({"success": False, "message": "Ошибка аутентификации"}, status=status.HTTP_401_UNAUTHORIZED)


@api_view(["GET"])
@permission_classes([AllowAny])
def oauth_error(request):
    return Response(
        {
            "success": False,
            "message": "Ошибка авторизации через социальную сеть",
            "error": request.GET.get("error", "Unknown error"),
        },
        status=status.HTTP_400_BAD_REQUEST,
    )
