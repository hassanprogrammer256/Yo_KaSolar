from rest_framework.generics import CreateAPIView
from django.contrib.auth import get_user_model
from .serializers import SignUpSerializer
from django.contrib.auth import authenticate,login
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny


User = get_user_model()


class SignupPageView(CreateAPIView):
    queryset = User.objects.all()
    serializer_class = SignUpSerializer
    

class LoginAPIView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        user = authenticate(request, email=email, password=password)

        if user is not None:
            return Response({
                "message": "Login successful",
                "email": user.email,
                "is_authenticated": user.is_authenticated,
            }, status=status.HTTP_200_OK)

        return Response({
            "error": "Invalid email or password"
        }, status=status.HTTP_400_BAD_REQUEST)