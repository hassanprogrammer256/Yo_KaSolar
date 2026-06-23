from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from .dashboard import build_dashboard_payload


class SolarDashboardConsumer(AsyncJsonWebsocketConsumer):
    group_name = "solar_dashboard"

    async def connect(self):
        # user = self.scope.get("user")

        # if not user or user.is_anonymous or not user.is_staff:
        #     print("User Not uthenticated")
        #     await self.close(code=4403)
        #     return

        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name,
        )
        await self.accept()

        payload = await database_sync_to_async(
            build_dashboard_payload
        )()

        await self.send_json({
            "type": "dashboard_snapshot",
            "payload": payload,
        })

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name,
        )

    async def dashboard_update(self, event):
        await self.send_json({
            "type": "dashboard_snapshot",
            "payload": event["payload"],
        })
