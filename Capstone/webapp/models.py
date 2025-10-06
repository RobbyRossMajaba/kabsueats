# your_app_name/models.py
from django.db import models
import uuid
from django.utils import timezone
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
import random
from django.db.models import Sum
import string

# ================================
# Helper Functions
# ================================
def generate_uuid():
    """Generates a unique UUID string."""
    return str(uuid.uuid4())

def generate_access_code():
    """Generates a random 6-character uppercase alphanumeric code."""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

# ================================
# Categorization and Feature Models
# ================================
class Category(models.Model):
    """Represents a category for food establishments."""
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Feature(models.Model):
    """Represents a special feature of a food establishment (e.g., 'Live Music')."""
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Day(models.Model):
    """Represents a day of the week for business hours."""
    name = models.CharField(max_length=20)

    def __str__(self):
        return self.name

class Amenity(models.Model):
    """Represents an amenity of a food establishment (e.g., 'Wi-Fi', 'Parking')."""
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

# ================================
# Main Models
# ================================
class FoodEstablishment(models.Model):
    """Main model representing a food establishment."""
    # Basic Information
    name = models.CharField(max_length=255)
    address = models.TextField()
    slogan = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=50, default='Open')
    image = models.ImageField(upload_to='establishments/', null=True, blank=True)
    access_code = models.CharField(max_length=30, unique=True)

    # Categorization and Features
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    features = models.ManyToManyField(Feature, blank=True)
    amenities = models.ManyToManyField(Amenity, blank=True)

    # Operational Details
    price_range = models.CharField(max_length=50, blank=True, null=True)
    open_days = models.ManyToManyField(Day, blank=True)

    # Contact and Location
    contact_number = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    direction = models.TextField(blank=True, null=True)
    payment_methods = models.CharField(max_length=255, blank=True, null=True)

    # New Field for Admin Control
    is_disabled = models.BooleanField(default=False)
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class InvitationCode(models.Model):
    """
    Model for invitation codes used by new food establishments to register.
    The code is automatically generated upon saving if not provided.
    """
    code = models.CharField(max_length=12, unique=True, blank=True)
    is_used = models.BooleanField(default=False)
    # Use OneToOneField to ensure one code is used by only one establishment
    used_by = models.OneToOneField('FoodEstablishment', on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        # Generate a code only if it's not already set
        if not self.code:
            self.code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=12))
        super().save(*args, **kwargs)


class MenuItem(models.Model):
    """Represents a single item on a food establishment's menu."""
    food_establishment = models.ForeignKey(FoodEstablishment, related_name='menu_items', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=6, decimal_places=2)
    image = models.ImageField(upload_to='menu_images/', null=True, blank=True)
    is_available = models.BooleanField(default=True)
    is_top_seller = models.BooleanField(default=False)
    top_seller_marked_at = models.DateTimeField(null=True, blank=True, default=None)

    def __str__(self):
        return self.name


class Review(models.Model):
    """Represents a user's review and rating for a food establishment."""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    establishment = models.ForeignKey(FoodEstablishment, related_name='reviews', on_delete=models.CASCADE)
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comment = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='review_images/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'establishment')
        ordering = ['-created_at']

    def __str__(self):
        return f"Review for {self.establishment.name} by {self.user.username}"


class UserProfile(models.Model):
    """Extends the built-in Django User model with a profile picture."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='userprofile')
    profile_picture = models.ImageField(upload_to='profile_pictures/', null=True, blank=True)

    def __str__(self):
        return f'{self.user.username}\'s Profile'


# ================================
# Signals
# ================================
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Signal receiver to create a UserProfile when a new User is created."""
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Signal receiver to save the UserProfile whenever the User is saved."""
    try:
        instance.userprofile.save()
    except UserProfile.DoesNotExist:
        # Create a new profile if it doesn't exist for some reason
        UserProfile.objects.create(user=instance)


# ================================
# Deprecated/Redundant Models (as noted in original code)
# ================================
class PaymentMethod(models.Model):
    """Represents a payment method.
    NOTE: The PaymentMethod model is now deprecated. Payment methods are now stored as a CharField in FoodEstablishment.
    """
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class FoodEstablishmentCode(models.Model):
    """
    Represents a login code for a food establishment.
    NOTE: This is likely redundant since FoodEstablishment already has an 'access_code'.
    """
    food_establishment = models.OneToOneField(FoodEstablishment, on_delete=models.CASCADE)
    code = models.CharField(max_length=6, unique=True)

    def __str__(self):
        return f"{self.food_establishment.name} - {self.code}"

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = generate_access_code()
        super().save(*args, **kwargs)



# ===============================
# Shopping Cart & Order Models
# ===============================

class Cart(models.Model):
    """
    Kumakatawan sa isang shopping cart.
    Kailangan ng user at establishment para malaman kung kanino at saan nag-oorder.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    establishment = models.ForeignKey('FoodEstablishment', on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True) # Para malaman kung cart pa o naging Order na
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.user.username} at {self.establishment.name} (Active: {self.is_active})"

class CartItem(models.Model):
    """Isang item sa loob ng Cart."""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE)
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.IntegerField(default=1)

    def total_price(self):
        """Kalkulahin ang subtotal para sa item na ito."""
        return self.menu_item.price * self.quantity

    def __str__(self):
        return f"{self.quantity}x {self.menu_item.name} in Cart {self.cart.id}"

# Order and Payment Models
class Order(models.Model):
    """Naglalaman ng detalye ng isang order."""
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
        ('PREPARING', 'Preparing'), # Bagong status
        ('READY', 'Ready for Pick-up/Delivery'), # Bagong status
        ('COMPLETED', 'Completed'), # Bagong status
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    # INAYOS: Tamang model reference na ang ginamit ('FoodEstablishment')
    establishment = models.ForeignKey('FoodEstablishment', on_delete=models.CASCADE)
    # Status: PENDING, PAID, CANCELLED, etc.
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='PENDING')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    paymongo_checkout_id = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def update_total(self):
        # Calculates total price of all items in the cart
        total = self.orderitem_set.aggregate(
            # Tiyakin na price_at_order ang ginagamit
            sum_total=Sum('price_at_order', field='price_at_order * quantity') 
        )['sum_total'] or 0.00
        
        self.total_amount = total
        self.save(update_fields=['total_amount', 'updated_at'])

    def __str__(self):
        return f"Order #{self.id} - {self.establishment.name} ({self.status})"

class OrderItem(models.Model):
    """Isang item sa loob ng isang Order."""
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    menu_item = models.ForeignKey(MenuItem, on_delete=models.CASCADE)
    quantity = models.IntegerField()
    # Tiyakin na ang price_at_order ay DecimalField
    price_at_order = models.DecimalField(max_digits=10, decimal_places=2) 
    
    @property
    def total_price(self):
        """Kino-compute ang subtotal ng OrderItem (Presyo * Quantity)."""
        # Tiyakin na gumagamit tayo ng Decimal() para sa computation
        from decimal import Decimal
        return Decimal(self.price_at_order) * self.quantity
        
    def __str__(self):
        return f"{self.quantity} x {self.menu_item.name} in Order #{self.order.id}"