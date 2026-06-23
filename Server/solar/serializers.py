from rest_framework import serializers
from .models import Customer, Solar, SolarPackage, PaymentPackage, Token


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "name", "phone_number",'nin']

class PaymentPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentPackage
        fields = ["id", "name", "amount"]

class SolarPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = SolarPackage
        fields = [
            "id",
            "name",
            "minimum_amount",
            "maximum_amount",
        ]

class SolarSerializer(serializers.ModelSerializer):
    solar_code = serializers.CharField(read_only=True)
    customer = CustomerSerializer(read_only=True)
    package = SolarPackageSerializer(read_only=True)

    class Meta:
        model = Solar
        fields = [
            "id",
            "solar_code",
            "price",
            "amount_paid",
            "pending_balance",
            "is_fully_paid",
            "is_connected",
            "last_seen_at",
            "token_expires_at",
            "customer",
            "package",
        ]

class TokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Token
        fields = [
            "id",
            "solar",
            "code",
            "expires_at",
            "has_expired",
            "created_at",
        ]
        read_only_fields = ["has_expired", "created_at"]

class SolarCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Solar
        fields = ["price", "amount_paid"]

    def validate(self, attrs):
        price = attrs.get("price", 0)
        amount_paid = attrs.get("amount_paid", 0)
        if price <= 0:
            raise serializers.ValidationError({"price": "Price must be greater than zero."})
        if amount_paid < 0 or amount_paid > price:
            raise serializers.ValidationError({"amount_paid": "Amount paid must be between zero and the price."})
        return attrs

    def create(self, validated_data):
        return Solar.objects.create(customer=None, **validated_data)

class SolarAssignSerializer(serializers.Serializer):
    customer_id = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        source="customer"
    )


# class SolarSerializer(serializers.ModelSerializer):
#     last_seen_at = serializers.DateTimeField(format='%Y-%m-%d %H:%M:%S', required=False, allow_null=True)
#     token_expires_at = serializers.SerializerMethodField()
    
#     class Meta:
#         model = Solar
#         fields = '__all__'
    
#     def get_token_expires_at(self, obj):
#         if hasattr(obj, 'token_expires_at') and obj.token_expires_at:
#             return obj.token_expires_at.isoformat()
#         return None