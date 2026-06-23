from django.contrib import admin
from .models import *

class CustomerAdmin(admin.ModelAdmin):
    model = Customer
    list_display = ["name","phone_number"]
    
class SolarAdmin(admin.ModelAdmin):
    model = Solar
    list_display=['solar_code','package','price','amount_paid','customer']  
    
class SolarPackageAdmin(admin.ModelAdmin):
    model = SolarPackage
    list_display=['name','minimum_amount','maximum_amount']  
    
class PaymentPackageAdmin(admin.ModelAdmin):
    model = PaymentPackage
    list_display=['name','amount']  
    
    
admin.site.register(Customer,CustomerAdmin)
admin.site.register(Solar,SolarAdmin)
admin.site.register(SolarPackage,SolarPackageAdmin)
admin.site.register(PaymentPackage,PaymentPackageAdmin)
