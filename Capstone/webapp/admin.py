from django.contrib import admin
from .models import FoodEstablishment, MenuItem, Feature, Day, Category, Amenity, InvitationCode

class FoodEstablishmentAdmin(admin.ModelAdmin):
    # Removed 'is_full' as it's not a field in the FoodEstablishment model
    list_display = ('name', 'address', 'status', 'price_range', 'category', 'image', 'direction', 'access_code')
    search_fields = ('name', 'address',)
    # Removed 'is_full' from list_filter
    list_filter = ('status', 'price_range', 'category',)

class MenuItemAdmin(admin.ModelAdmin):
    # Removed 'category' as it's not a field in the MenuItem model
    list_display = ('name', 'food_establishment', 'price', 'is_available', 'is_top_seller')
    search_fields = ('name',)
    # Removed 'category' from list_filter
    list_filter = ('is_available', 'is_top_seller',)

# NEW: Admin view for Invitation Codes
@admin.register(InvitationCode)
class InvitationCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'is_used', 'used_by', 'created_at')
    list_filter = ('is_used',)
    search_fields = ('code',)
    readonly_fields = ('used_by',) # Make used_by read-only in the admin

admin.site.register(FoodEstablishment, FoodEstablishmentAdmin)
admin.site.register(MenuItem, MenuItemAdmin)
admin.site.register(Feature)
admin.site.register(Day)
admin.site.register(Category)
admin.site.register(Amenity)
