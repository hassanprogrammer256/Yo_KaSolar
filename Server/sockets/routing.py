from django.urls import path,re_path
from .consumers import *



websocket_urlpatterns =[
    re_path(r'' , SolarDashboardConsumer.as_asgi(),name='solar-dashboard')
]