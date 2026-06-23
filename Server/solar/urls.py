from django.urls import path,include
from rest_framework.routers import DefaultRouter
from sockets.device_views import report_device_status
from .views import *

router = DefaultRouter()

router.register(r'',SolarViewSet,basename='solar')


urlpatterns = [
path('',include(router.urls)),
path("status/",report_device_status,name="report-device-status"),
path('authenticate-token/', authenticate_token, name='authenticate'),
path('check-status/',check_payment_status, name='check_status'),
path('arduino-command/',arduino_command, name='arduino_command'),
path('arduino-status/<str:device_id>/',get_arduino_status, name='arduino_status')
]

