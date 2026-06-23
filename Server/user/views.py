from rest_framework.viewsets import ModelViewSet
from django.contrib.auth import get_user_model
from accounts.serializers import *
from solar.serializers import *
from accounts.models import *
from solar.models import *
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db.models import  Sum
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from sockets.dashboard import build_dashboard_payload
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
import json,logging
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt

User = get_user_model()
logger = logging.getLogger(__name__)

class UserViewSet(ModelViewSet):
    model = User
    serializer_class = UserSerializer
    queryset= User.objects.all()
    
    
    
    @action(methods=['get'],detail=False)
    def get_all_customers(self,request):
        try:
            customers = Customer.objects.all()
            serialized_data = CustomerSerializer(customers,many=True).data
            return Response({"success":True, "data": serialized_data},status=status.HTTP_200_OK)
        except Customer.DoesNotExist():
            return Response({"success": False , "error": "An Error Occurred"},status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    @action(methods=['get'],detail=False)
    def get_pending_solars(self,request):
        try:
            pending_solars = Solar.objects.filter(is_fully_paid=True)
            serialized_data = SolarSerializer(pending_solars,many=True).data
            
            return Response({"success": True , "results": {
                "count": pending_solars.count(),
                "data": serialized_data
                }},status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
             return Response({"success": False , "error": str(e) or "An Error Occurred"},status=status.HTTP_500_INTERNAL_SERVER_ERROR)
         
      # this API for fully successful sales ie the whole payment for the solar is done   
    @action(methods=['get'], detail=False) 
    def get_total_sales(self,request):
         total_sales = Solar.objects.filter(is_fully_paid=True).aggregate(Sum('price'))['price__sum'] or 0
         return Response({"success": True , "amount":total_sales},status=status.HTTP_200_OK)
     
     #but this one z for all the money earned regardless the solar was fully purchased or not, i.e any money recieved
    @action(methods=['get'], detail=False)
    def get_total_earnings(self,request):
        total_sales = Solar.objects.filter(amount_paid__gt=0).aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
        return Response({"success": True , "amount":total_sales},status=status.HTTP_200_OK)
     
    @action(methods=['get'], detail=False)
    def get_pending_payments(self,request):
         pending_payments = Solar.objects.filter(is_fully_paid=False).aggregate(Sum('pending_balance'))['pending_balance__sum'] or 0
         return Response({"success": True , "amount":pending_payments},status=status.HTTP_200_OK) 
     
    @action(methods=['get'], detail=False)
    def get_expected_earnings(self,request):
         expecte_earnings = Solar.objects.all().aggregate(Sum('price'))['price__sum'] or 0
         return Response({"success": True , "amount":expecte_earnings},status=status.HTTP_200_OK)       

def broadcast_dashboard():
    async_to_sync(get_channel_layer().group_send)(
        "solar_dashboard",
        {"type": "dashboard_update", "payload": build_dashboard_payload()},
    )
  
@api_view(["GET"])
def dashboard(request):
    return Response(build_dashboard_payload())


@api_view(["GET"])
def solar_list(request):
    solars = Solar.objects.select_related(
        "customer",
        "package",
    ).order_by("-last_seen_at", "-id")

    return Response({
        "count": solars.count(),
        "results": SolarSerializer(solars, many=True).data,
    })

@api_view(["GET"])
def customer_list(request):
    customers = Customer.objects.all().order_by("name")
    return Response({"count": customers.count(), "results": CustomerSerializer(customers, many=True).data})

@api_view(["GET"])
def unassigned_solar_list(request):
    solars = Solar.objects.filter(customer__isnull=True).select_related("package").order_by("-id")
    return Response({"count": solars.count(), "results": SolarSerializer(solars, many=True).data})

@api_view(["POST"])
def add_solar(request):
    serializer = SolarCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    with transaction.atomic():
        solar = serializer.save()
    broadcast_dashboard()
    return Response({"message": "Solar unit added successfully.", "solar": SolarSerializer(solar).data}, status=status.HTTP_201_CREATED)

@api_view(["POST"])
def assign_solar(request, solar_id):
    customer_data = request.data.get('customer')
    
    if not customer_data:
        return Response({"detail": "Customer data is required."}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        with transaction.atomic():
            solar = Solar.objects.select_for_update().get(pk=solar_id)
            
            if solar.customer_id is not None:
                return Response({"detail": "This solar is already assigned to a customer."}, status=status.HTTP_409_CONFLICT)
            
            # Check if customer exists by phone number AND NIN
            customer_exists = Customer.objects.filter(
                phone_number=customer_data['phone_number'],
                nin=customer_data['nin']
            ).exists()
            
            if customer_exists:
                # Customer exists - get the existing one
                assigned_customer = Customer.objects.get(
                    phone_number=customer_data['phone_number'],
                    nin=customer_data['nin']
                )
            else:
                # Customer doesn't exist - create new one
                assigned_customer = Customer.objects.create(
                    name=customer_data['name'],
                    phone_number=customer_data['phone_number'],
                    nin=customer_data['nin']
                )
            
            solar.customer = assigned_customer
            solar.save(update_fields=["customer"])
            
    except Solar.DoesNotExist:
        return Response({"detail": "Solar unit was not found."}, status=status.HTTP_404_NOT_FOUND)
    except Customer.DoesNotExist:
        return Response({"detail": "Customer not found."}, status=status.HTTP_404_NOT_FOUND)
    except KeyError as e:
        return Response({"detail": f"Missing required field: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({"detail": f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    solar.refresh_from_db()
    broadcast_dashboard()
    return Response({
        "message": f"Solar {solar.solar_code} was assigned to {solar.customer.name}.",
        "solar": SolarSerializer(solar).data
    })

@csrf_exempt
@require_http_methods(["POST"])
def add_payment(request):
    """
    Register a new solar payment
    Expected: {
        "solar_id": "uuid",
        "amount_paid": 10000,
        "payment_package": "daily|weekly|monthly"
    }
    """
    try:
        data = json.loads(request.body)
        solar_id = data.get('solar_id')
        amount_paid = data.get('amount_paid', 0)
        payment_package_name = data.get('payment_package', '').lower()
        
        if not solar_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Solar ID is required'
            }, status=400)
        
        if amount_paid <= 0:
            return JsonResponse({
                'status': 'error',
                'message': 'Amount paid must be greater than zero'
            }, status=400)
        
        try:
            solar = Solar.objects.get(id=solar_id)
        except Solar.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Solar unit not found'
            }, status=404)
        
        # Validate payment package
        try:
            payment_package = PaymentPackage.objects.get(name=payment_package_name)
        except PaymentPackage.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid payment package'
            }, status=400)
        
        # Check if this package is allowed for this solar
        if solar.package:
            allowed_packages = solar.package.payment_packages.values_list('name', flat=True)
            if payment_package_name not in allowed_packages:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Payment package {payment_package_name} is not allowed for this solar'
                }, status=400)
        
        with transaction.atomic():
            # Generate token
            import secrets
            token = secrets.token_hex(5).upper()
            
            # Create payment record
            payment = SolarPayment.objects.create(
                solar=solar,
                token=token,
                payment_package=payment_package_name,
                is_expired=False
            )
            
            # Update solar payment amounts
            solar.amount_paid += amount_paid
            solar.pending_balance = max(solar.price - solar.amount_paid, 0)
            solar.is_fully_paid = solar.pending_balance == 0
            solar.save()
            
            # Determine if there's excess payment
            excess_amount = max(0, amount_paid - payment_package.amount)
            pending_after_payment = solar.pending_balance
            
            return JsonResponse({
                'status': 'success',
                'message': 'Payment registered successfully',
                'data': {
                    'solar_code': solar.solar_code,
                    'amount_paid': amount_paid,
                    'package': payment_package_name,
                    'package_amount': payment_package.amount,
                    'excess_amount': excess_amount,
                    'previous_balance': solar.amount_paid - amount_paid,
                    'new_balance': solar.pending_balance,
                    'is_fully_paid': solar.is_fully_paid,
                    'token': token,
                    'expires_on': payment.expires_on.isoformat(),
                    'days_remaining': payment.days_remaining
                }
            }, status=201)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON'
        }, status=400)
    except Exception as e:
        logger.error(f"Payment error: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)
