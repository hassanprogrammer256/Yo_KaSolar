import os
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .dashboard import build_dashboard_payload
from solar.models import Solar, Token


def valid_device_key(request):
    expected = os.getenv("SOLAR_DEVICE_API_KEY")
    supplied = request.headers.get("X-DEVICE-KEY")
    return bool(expected and supplied and supplied == expected)


@api_view(["POST"])
@permission_classes([AllowAny])
def report_device_status(request):
    if not valid_device_key(request):
        return Response(
            {"detail": "Invalid device API key."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    solar_id = request.data.get("solar_id")
    token_code = request.data.get("token_code")
    expires_value = request.data.get("token_expires_at")
    is_connected = request.data.get("is_connected", True)

    try:
        solar = Solar.objects.get(pk=solar_id)
    except Solar.DoesNotExist:
        return Response(
            {"detail": "Solar device was not found."},
            status=status.HTTP_404_NOT_FOUND,
        )

    expires_at = parse_datetime(expires_value) if expires_value else None

    if expires_value and expires_at is None:
        return Response(
            {"detail": "token_expires_at must be ISO-8601 datetime."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    solar.is_connected = bool(is_connected)
    solar.last_seen_at = timezone.now()

    if expires_at:
        solar.token_expires_at = expires_at

    solar.save(update_fields=[
        "is_connected",
        "last_seen_at",
        "token_expires_at",
        "pending_balance",
        "is_fully_paid",
        "package",
    ])

    if token_code and expires_at:
        Token.objects.update_or_create(
            code=token_code,
            defaults={
                "solar": solar,
                "expires_at": expires_at,
            },
        )

    channel_layer = get_channel_layer()
    async_to_sync(channel_layer.group_send)(
        "solar_dashboard",
        {
            "type": "dashboard_update",
            "payload": build_dashboard_payload(),
        },
    )

    return Response({
        "success": True,
        "solar_id": str(solar.id),
        "is_connected": solar.is_connected,
        "last_seen_at": solar.last_seen_at,
        "token_expires_at": solar.token_expires_at,
    })
