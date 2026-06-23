from django.contrib import admin
from django.urls import path,include
from .views import *
from rest_framework_simplejwt.views import TokenObtainPairView,TokenRefreshView


urlpatterns = [
    path('admin/', admin.site.urls),
    # Authentication endpoints
 path("api/auth/token/", TokenObtainPairView.as_view(), name="token"),
    path(
        "api/auth/token/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh",
    ),
#local
path("accounts/", include("accounts.urls")),
path("solar/", include("solar.urls")),

path("user/",include('user.urls'))
]



admin.site.site_title = "Yo|Ka-Solar"
admin.site.site_header = "Yo|Ka-Solar"