from rest_framework.viewsets import ModelViewSet
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework import status
from .serializers import *
from .models import *
import logging, serial, json, os
from datetime import timedelta
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum

SERIAL_PORT = os.getenv('SERIAL_PORT', '/dev/ttyUSB0')
BAUD_RATE = int(os.getenv('BAUD_RATE', 9600))
logger = logging.getLogger(__name__)

class SolarViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = SolarSerializer
    queryset = Solar.objects.all()
    
    @action(methods=['get'], detail=False)
    def get_all_customers(self, request):
        try:
            customers = Customer.objects.all()
            serialized_data = CustomerSerializer(customers, many=True).data
            return Response({"success": True, "data": serialized_data}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"success": False, "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(methods=['get'], detail=False)
    def get_pending_solars(self, request):
        try:
            pending_solars = Solar.objects.filter(is_fully_paid=True)
            serialized_data = SolarSerializer(pending_solars, many=True).data
            return Response({"success": True, "results": {
                "count": pending_solars.count(),
                "data": serialized_data
            }}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"success": False, "error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(methods=['get'], detail=False)
    def get_total_sales(self, request):
        total_sales = Solar.objects.filter(is_fully_paid=True).aggregate(Sum('price'))['price__sum'] or 0
        return Response({"success": True, "amount": total_sales}, status=status.HTTP_200_OK)
    
    @action(methods=['get'], detail=False)
    def get_total_earnings(self, request):
        total_sales = Solar.objects.filter(amount_paid__gt=0).aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
        return Response({"success": True, "amount": total_sales}, status=status.HTTP_200_OK)
    
    @action(methods=['get'], detail=False)
    def get_pending_payments(self, request):
        pending_payments = Solar.objects.filter(is_fully_paid=False).aggregate(Sum('pending_balance'))['pending_balance__sum'] or 0
        return Response({"success": True, "amount": pending_payments}, status=status.HTTP_200_OK)
    
    @action(methods=['get'], detail=False)
    def get_expected_earnings(self, request):
        expected_earnings = Solar.objects.all().aggregate(Sum('price'))['price__sum'] or 0
        return Response({"success": True, "amount": expected_earnings}, status=status.HTTP_200_OK)

class ArduinoController:
    """Singleton controller for Arduino communication"""
    _instance = None
    _serial = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def connect(self):
        try:
            if self._serial is None or not self._serial.is_open:
                self._serial = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
                self._serial.flush()
                logger.info(f"Connected to Arduino on {SERIAL_PORT}")
            return True
        except Exception as e:
            logger.error(f"Arduino connection error: {e}")
            return False
    
    def send_command(self, device_id, command):
        """Send command to specific Arduino device"""
        if not self.connect():
            return False
        try:
            # Format: device_id:command
            message = f"{device_id}:{command}\n"
            self._serial.write(message.encode())
            logger.info(f"Sent command to {device_id}: {command}")
            return True
        except Exception as e:
            logger.error(f"Error sending command: {e}")
            return False
    
    def read_response(self):
        try:
            if self._serial and self._serial.is_open:
                response = self._serial.readline().decode().strip()
                logger.info(f"Arduino response: {response}")
                return response
            return None
        except Exception as e:
            logger.error(f"Error reading response: {e}")
            return None

arduino = ArduinoController()

@csrf_exempt
@require_http_methods(["POST"])
def authenticate_token(request):
    """
    Authenticate token from Arduino
    Expected: {"token": "1234", "device_id": "ARDUINO-001"}
    """
    try:
        data = json.loads(request.body)
        token = data.get('token', '').strip()
        device_id = data.get('device_id', '')
        
        if not token or not device_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Token and device_id required'
            }, status=400)
        
        # Find payment with this token
        try:
            payment = SolarPayment.objects.get(
                token=token,
                is_active=True
            )
        except SolarPayment.DoesNotExist:
            logger.warning(f"Invalid token attempt: {token}")
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid token',
            }, status=404)
        
        # Check if token is expired
        if payment.expiry_date and payment.expiry_date < timezone.now():
            return JsonResponse({
                'status': 'error',
                'message': 'Token has expired',
                'expired': True
            }, status=400)
        
        with transaction.atomic():
            # Find or create solar device
            solar, created = Solar.objects.get_or_create(
                solar_code=device_id,
                defaults={
                    'is_connected': True,
                    'last_seen_at': timezone.now()
                }
            )
            
            # Update solar with payment info
            solar.payment = payment
            solar.is_connected = True
            solar.last_seen_at = timezone.now()
            solar.save()
            
            # Mark payment as used
            payment.is_used = True
            payment.used_at = timezone.now()
            payment.solar = solar
            payment.save()
        
        # Calculate remaining time
        if payment.expiry_date:
            remaining_seconds = int((payment.expiry_date - timezone.now()).total_seconds())
        else:
            remaining_seconds = 300  # Default 5 minutes
        
        # Send ON command to Arduino
        arduino.send_command(device_id, 'ON')
        
        return JsonResponse({
            'status': 'success',
            'message': 'Authentication successful',
            'customer_name': payment.solar.customer.name if payment.solar.customer else 'N/A',
            'duration_seconds': remaining_seconds,
            'expires_at': payment.expiry_date.isoformat() if payment.expiry_date else None
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON'
        }, status=400)
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def check_payment_status(request):
    """
    Check if payment is still valid (heartbeat from Arduino)
    Expected: {"token": "1234", "device_id": "ARDUINO-001"}
    """
    try:
        data = json.loads(request.body)
        token = data.get('token', '').strip()
        device_id = data.get('device_id', '')
        
        if not token or not device_id:
            return JsonResponse({
                'status': 'error',
                'message': 'Token and device_id required'
            }, status=400)
        
        try:
            payment = SolarPayment.objects.get(
                token=token,
                is_active=True
            )
        except SolarPayment.DoesNotExist:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid token'
            }, status=404)
        
        # Check if payment is expired
        if payment.expiry_date and payment.expiry_date < timezone.now():
            payment.is_active = False
            payment.save()
            
            # Turn off LED
            arduino.send_command(device_id, 'OFF')
            
            return JsonResponse({
                'status': 'expired',
                'message': 'Payment expired',
                'device_state': 'OFF',
                'remaining_seconds': 0
            })
        
        # Update device heartbeat
        try:
            solar = Solar.objects.get(solar_code=device_id)
            solar.last_seen_at = timezone.now()
            solar.is_connected = True
            solar.save()
        except Solar.DoesNotExist:
            # Create device if it doesn't exist
            solar = Solar.objects.create(
                solar_code=device_id,
                is_connected=True,
                last_seen_at=timezone.now()
            )
        
        # Calculate remaining time
        if payment.expiry_date:
            remaining_seconds = int((payment.expiry_date - timezone.now()).total_seconds())
        else:
            remaining_seconds = 300  # Default 5 minutes
        
        return JsonResponse({
            'status': 'active',
            'message': 'Payment active',
            'device_state': 'ON',
            'remaining_seconds': remaining_seconds,
            'expires_at': payment.expiry_date.isoformat() if payment.expiry_date else None
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON'
        }, status=400)
    except Exception as e:
        logger.error(f"Status check error: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def arduino_command(request):
    """
    Direct command to Arduino
    Expected: {"device_id": "ARDUINO-001", "command": "ON/OFF"}
    """
    try:
        data = json.loads(request.body)
        device_id = data.get('device_id')
        command = data.get('command', '').upper()
        
        if not device_id or command not in ['ON', 'OFF']:
            return JsonResponse({
                'status': 'error',
                'message': 'device_id and command (ON/OFF) required'
            }, status=400)
        
        # Send to Arduino
        success = arduino.send_command(device_id, command)
        
        if success:
            # Update device status in database
            try:
                solar = Solar.objects.get(solar_code=device_id)
                solar.is_connected = command == 'ON'
                solar.save()
            except Solar.DoesNotExist:
                pass
            
            return JsonResponse({
                'status': 'success',
                'message': f'Command {command} sent',
                'device_id': device_id
            })
        else:
            return JsonResponse({
                'status': 'error',
                'message': 'Failed to send command to Arduino'
            }, status=503)
            
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON'
        }, status=400)
    except Exception as e:
        logger.error(f"Command error: {e}")
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@require_http_methods(["GET"])
def get_arduino_status(request, device_id):
    """Get status of a specific Arduino device"""
    try:
        solar = Solar.objects.get(solar_code=device_id)
        
        response = {
            'device_id': solar.solar_code,
            'is_connected': solar.is_connected,
            'last_heartbeat': solar.last_seen_at.isoformat() if solar.last_seen_at else None,
        }
        
        # Get payment information if exists
        try:
            payment = SolarPayment.objects.get(solar=solar, is_active=True)
            response.update({
                'token': payment.token,
                'customer_name': payment.solar.customer.name if payment.solar.customer else 'N/A',
                'is_active': payment.is_active,
                'is_used': payment.is_used,
                'remaining_seconds': payment.get_remaining_seconds() if hasattr(payment, 'get_remaining_seconds') else None,
                'expires_at': payment.expiry_date.isoformat() if payment.expiry_date else None
            })
        except SolarPayment.DoesNotExist:
            response.update({
                'has_payment': False
            })
        
        return JsonResponse(response)
        
    except Solar.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Device not found'
        }, status=404)

# REST Framework API endpoints for Arduino communication

@api_view(['POST'])
@permission_classes([AllowAny])
def verify_token(request):
    """
    Verify if a token is valid and not expired
    """
    token = request.data.get('token')
    solar_id = request.data.get('solar_id')
    
    if not token:
        return Response({"success": False, "error": "Token is required"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Find the payment with this token
        payment = SolarPayment.objects.get(token=token, is_active=True)
        
        # Check if token is expired
        if payment.expiry_date and payment.expiry_date < timezone.now():
            return Response({
                "success": False, 
                "error": "Token has expired",
                "expired": True
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Calculate remaining duration in seconds
        if payment.expiry_date:
            remaining = (payment.expiry_date - timezone.now()).total_seconds()
            duration = int(remaining)
        else:
            duration = 300  # Default 5 minutes
        
        # Update payment status
        payment.is_used = True
        payment.used_at = timezone.now()
        payment.save()
        
        # Associate with solar if provided
        if solar_id:
            try:
                solar = Solar.objects.get(solar_code=solar_id)
                solar.payment = payment
                solar.is_connected = True
                solar.save()
            except Solar.DoesNotExist:
                pass
        
        return Response({
            "success": True,
            "duration": duration,
            "expires_at": payment.expiry_date.isoformat() if payment.expiry_date else None,
            "message": "Token verified successfully"
        }, status=status.HTTP_200_OK)
        
    except SolarPayment.DoesNotExist:
        return Response({
            "success": False,
            "error": "Invalid token"
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([AllowAny])
def report_status(request):
    """
    Receive status reports from Arduino devices
    """
    solar_id = request.data.get('solar_id')
    status_value = request.data.get('status')
    token = request.data.get('token', '')
    seconds_remaining = request.data.get('seconds_remaining', 0)
    timestamp = request.data.get('timestamp')
    
    # Log the status update
    logger.info(f"Status Report - Solar: {solar_id}, Status: {status_value}, Token: {token}, Remaining: {seconds_remaining}s")
    
    try:
        # Update device status
        if solar_id:
            solar, created = Solar.objects.get_or_create(
                solar_code=solar_id,
                defaults={
                    'is_connected': status_value == 'active',
                    'last_seen_at': timezone.now()
                }
            )
            if not created:
                solar.is_connected = status_value == 'active'
                solar.last_seen_at = timezone.now()
                solar.save()
        
        # Handle token expiration if status is inactive
        if status_value == 'inactive' and token:
            try:
                payment = SolarPayment.objects.get(token=token, is_active=True)
                payment.is_active = False
                payment.save()
                logger.info(f"Payment {token} marked as inactive due to status report")
            except SolarPayment.DoesNotExist:
                pass
        
        return Response({
            "success": True,
            "message": "Status reported successfully"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error reporting status: {e}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def check_status(request):
    """
    Check if a solar unit should have power or not
    """
    solar_id = request.data.get('solar_id')
    token = request.data.get('token')
    
    if not solar_id:
        return Response({
            "success": False,
            "error": "solar_id is required"
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Check for active payment
        if token:
            try:
                payment = SolarPayment.objects.get(token=token, is_active=True)
                if payment.expiry_date and payment.expiry_date > timezone.now():
                    remaining = int((payment.expiry_date - timezone.now()).total_seconds())
                    return Response({
                        "success": True,
                        "power_enabled": True,
                        "remaining_seconds": remaining,
                        "expires_at": payment.expiry_date.isoformat()
                    })
            except SolarPayment.DoesNotExist:
                pass
        
        # Check if solar has any active payment
        try:
            solar = Solar.objects.get(solar_code=solar_id)
            if solar.payment and solar.payment.is_active:
                if solar.payment.expiry_date and solar.payment.expiry_date > timezone.now():
                    remaining = int((solar.payment.expiry_date - timezone.now()).total_seconds())
                    return Response({
                        "success": True,
                        "power_enabled": True,
                        "remaining_seconds": remaining,
                        "expires_at": solar.payment.expiry_date.isoformat()
                    })
        except Solar.DoesNotExist:
            pass
        
        return Response({
            "success": True,
            "power_enabled": False,
            "remaining_seconds": 0
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error checking status: {e}")
        return Response({
            "success": False,
            "error": str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)