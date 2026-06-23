from rest_framework.serializers import ModelSerializer,CharField,ValidationError
from django.contrib.auth import get_user_model


User = get_user_model()


class SignUpSerializer(ModelSerializer):
    password1 = CharField(write_only=True)
    password2 = CharField(write_only=True)
    first_name = CharField(write_only=True)
    last_name = CharField(write_only=True)

    class Meta:
        model = User
        fields = ['first_name','last_name', "email","password1", "password2"]

    def validate(self, data):
        if data["password1"] != data["password2"]:
            raise ValidationError("Passwords do not match.")
        if not data['first_name'] and not data['last_name']:
            raise ValidationError("Atleast 1 Name is required.")
        return data

    def create(self, validated_data):
        password = validated_data.pop("password1")
        validated_data.pop("password2")

        user = User.objects.create_user(
            username=f'{validated_data["first_name"]} - {validated_data["last_name"]}',
            email=validated_data.get("email"),
            first_name=validated_data.get("first_name"),
            last_name=validated_data.get("last_name"),
            password=password
        )

        return user
        
class UserSerializer(ModelSerializer):
    class Meta:
        model = User
        fields = ['first_name','last_name', "email"]
        