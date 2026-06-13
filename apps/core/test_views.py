from django.http import JsonResponse

from sentry_sdk import capture_exception, capture_message


def test_sentry(request):
    """
    Тестовый view для проверки GlitchTip
    URL: /test-sentry/
    """
    # Тест 1: Сообщение
    capture_message("Тест из Django view", level="info")

    # Тест 2: Ошибка
    try:
        result = 1 / 0
    except ZeroDivisionError as e:
        capture_exception(e)

    return JsonResponse(
        {"status": "success", "message": "Ошибки отправлены в GlitchTip. Проверьте https://app.glitchtip.com/"}
    )
