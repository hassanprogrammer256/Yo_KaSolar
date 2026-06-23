from django.urls import path
from .views import *


urlpatterns = [
path("signup/", SignupPageView.as_view(), name="signup"),
path("login/", LoginAPIView.as_view(), name="login"),

]
