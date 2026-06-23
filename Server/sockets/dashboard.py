# dashboard.py
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Count, Sum
from django.utils import timezone
from solar.models import Customer, Solar
from solar.serializers import SolarSerializer
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import json


def broadcast_dashboard():
    async_to_sync(get_channel_layer().group_send)(
        "solar_dashboard",
        {"type": "dashboard_update", "payload": build_dashboard_payload()},
    )


def build_dashboard_payload():
    solars = Solar.objects.select_related("customer", "package")
    recent = solars.order_by("-last_seen_at", "-id")[:10]

    package_distribution = list(
        solars.values("package__name")
        .annotate(count=Count("id"))
        .order_by("package__name")
    )

    payload = {
        "totals": {
            "customers": Customer.objects.count(),
            "solars": solars.count(),
            "connected": solars.filter(is_connected=True).count(),
            "disconnected": solars.filter(is_connected=False).count(),
            "fully_paid": solars.filter(is_fully_paid=True).count(),
            "pending": solars.filter(is_fully_paid=False).count(),
            "total_sales": (
                solars.filter(is_fully_paid=True)
                .aggregate(total=Sum("price"))["total"]
                or 0
            ),
            "total_earnings": (
                solars.aggregate(total=Sum("amount_paid"))["total"]
                or 0
            ),
            "pending_payments": (
                solars.filter(is_fully_paid=False)
                .aggregate(total=Sum("pending_balance"))["total"]
                or 0
            ),
            "expected_earnings": (
                solars.aggregate(total=Sum("price"))["total"]
                or 0
            ),
        },
        "package_distribution": [
            {
                "package": item["package__name"] or "unassigned",
                "count": item["count"],
            }
            for item in package_distribution
        ],
        "recent_solars": SolarSerializer(recent, many=True).data,
        "generated_at": timezone.now().isoformat(),
    }
    
    # Ensure all datetime objects are serialized
    # This will recursively convert datetime objects to strings
    return json.loads(json.dumps(payload, cls=DjangoJSONEncoder))