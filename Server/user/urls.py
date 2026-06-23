from django.urls import path,include
from .views import *
from rest_framework.routers import DefaultRouter

router = DefaultRouter()

router.register(r'management',UserViewSet,basename='user-management')

urlpatterns =[
    path('',include(router.urls)),
    path("dashboard/", dashboard, name="admin-dashboard"),
    path("solars/", solar_list, name="admin-solar-list"),
    path("solars/payments/add/", add_payment, name="admin-add-payment"),
     path("customers/", customer_list, name="customer-list"),
    path("solars/add/", add_solar, name="solar-add"),
    path("solars/unassigned/", unassigned_solar_list, name="unassigned-solar-list"),
    path("solars/<uuid:solar_id>/assign/", assign_solar, name="solar-assign")
    
]