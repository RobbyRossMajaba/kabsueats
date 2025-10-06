# Standard Library Imports
import json
import re
from math import radians, sin, cos, sqrt, atan2
from urllib.parse import urlencode
from decimal import Decimal

# Third-Party Imports
import requests

# Django Core and Contrib Imports
from django.contrib.auth import get_user_model, authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count, Sum, Q
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.core.cache import cache
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.views.decorators.http import require_POST, require_http_methods
from django.views.decorators.csrf import csrf_exempt, csrf_protect

# Django HTTP Imports
from django.http import (
    JsonResponse,
    HttpResponseForbidden,
    HttpResponseBadRequest,
    Http404
)

# Local Application Imports (Models)
from .models import (
    FoodEstablishment, MenuItem, Review, Order, OrderItem,
    Category, InvitationCode, UserProfile
)

# Local Application Imports (Forms)
from .forms import (
    UserProfileUpdateForm, AccessCodeForm,
    FoodEstablishmentForm, FoodEstablishmentUpdateForm,
    MenuItemForm, InvitationCodeForm, ReviewForm
)

def about_page(request):        
    return render(request, 'webapplication/about.html')
#===================================================================================================================
# ===================================================CLIENT=========================================================
#===================================================================================================================
def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the distance between two points on the Earth using the Haversine formula.
    """
    R = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c

def user_login_register(request):
    User = get_user_model()
    show_done_modal = 'reset_done' in request.GET or 'reset_complete' in request.GET
    active_tab = 'login'

    if request.method == "POST":
        if "login_submit" in request.POST:
            username = request.POST.get("username")
            password = request.POST.get("password")

            try:
                user_obj = User.objects.get(email=username)
                username_for_auth = user_obj.username
            except User.DoesNotExist:
                username_for_auth = username

            user = authenticate(request, username=username_for_auth, password=password)
            if user is not None:
                login(request, user)
                subject = "Login Successful"
                message = f"Hello {user.username},\n\nThis is to confirm that your account has been successfully logged in."
                send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email], fail_silently=False)

                messages.success(request, "Successfully logged in!")
                return redirect("kabsueats_home")
            else:
                messages.error(request, "Invalid Gmail or Password.")
                active_tab = 'login'

        elif "register_submit" in request.POST:
            username = request.POST.get("username")
            password = request.POST.get("password")
            confirm_password = request.POST.get("confirm_password")

            if password != confirm_password:
                messages.error(request, "Passwords do not match.")
                active_tab = 'register'

            elif len(password) < 8 or not re.search(r'[A-Z]', password) or not re.search(r'\d', password):
                messages.error(request, "Password must be at least 8 characters long and include at least one uppercase letter and one number.")
                active_tab = 'register'

            elif User.objects.filter(email=username).exists():
                messages.error(request, "This Gmail is already registered.")
                active_tab = 'register'

            else:
                # Gumawa ng bagong user account
                user = User.objects.create_user(username=username, email=username, password=password)

                # Send registration confirmation email
                subject = "Account Registration Confirmed"
                message = f"Hello {user.username},\n\nWelcome to our service! Your account has been successfully registered."
                send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email], fail_silently=False)

                # PAGBABAGO: Hindi na automatic magla-log in. Sa halip, ire-redirect ang user sa login page.
                messages.success(request, "Account created successfully! You can now log in.")
                return redirect("user_login_register")
        
        # New code for guest login
        elif "guest_login" in request.POST:
            messages.info(request, "Logged in as Guest.")
            return redirect("kabsueats_home")

    return render(request, "webapplication/login.html", {'show_done_modal': show_done_modal, 'active_tab': active_tab})

@login_required
def user_logout(request):
    """
    Logs out the currently logged-in user and redirects them to the kabsueats landing page.
    """
    logout(request)
    messages.success(request, "Successfully logged out.")
    return redirect(reverse_lazy('kabsueats_home'))

def google_login(request):
    params = {
        'response_type': 'code',
        'client_id': settings.GOOGLE_CLIENT_ID,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'scope': 'openid email profile',
        'access_type': 'offline'
    }
    google_auth_url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(params)
    return redirect(google_auth_url)

def google_callback(request):
    User = get_user_model()
    code = request.GET.get('code')
    if not code:
        messages.error(request, 'Google authentication failed. Please try again.')
        return redirect('user_login_register')

    token_url = 'https://oauth2.googleapis.com/token'
    token_params = {
        'code': code,
        'client_id': settings.GOOGLE_CLIENT_ID,
        'client_secret': settings.GOOGLE_CLIENT_SECRET,
        'redirect_uri': settings.GOOGLE_REDIRECT_URI,
        'grant_type': 'authorization_code'
    }
    try:
        token_response = requests.post(token_url, data=token_params)
        token_response.raise_for_status()
        token_data = token_response.json()
        access_token = token_data.get('access_token')

        if not access_token:
            messages.error(request, 'Failed to get Google access token.')
            return redirect('user_login_register')

        user_info_url = 'https://www.googleapis.com/oauth2/v2/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        user_info_response = requests.get(user_info_url, headers=headers)
        user_info_response.raise_for_status()
        user_info = user_info_response.json()
    except (requests.exceptions.RequestException, json.JSONDecodeError) as e:
        messages.error(request, f'An error occurred during Google authentication: {e}')
        return redirect('user_login_register')

    email = user_info.get('email')

    try:
        user = User.objects.filter(email=email).first()
        if user:
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)

            subject = "Login Successful via Google"
            message = f"Hello {user.username},\n\nThis is to confirm that your account was logged in using your Google account."
            send_mail(subject, message, settings.EMAIL_HOST_USER, [user.email], fail_silently=False)

            messages.success(request, 'Login successful!')
            return redirect('kabsueats_home')
        else:
            username = email.split('@')[0]
            base_username = username
            counter = 1
            while User.objects.filter(username=username).exists():
                username = f"{base_username}_{counter}"
                counter += 1

            user = User.objects.create_user(username=username, email=email)
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)

            messages.success(request, 'Account created with Google! You are now logged in.')
            return redirect('kabsueats_home')
    except Exception as e:
        messages.error(request, f'An error occurred while retrieving user data: {e}')
        return redirect('user_login_register')

def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        User = get_user_model()
        try:
            user = User.objects.get(email=email)
            subject = "Password Reset Requested"
            email_template_name = "webapplication/password_reset_email.html"
            context = {
                'email': user.email,
                'domain': request.get_host(),
                'site_name': 'Kabsueats',
                'uid': urlsafe_base64_encode(force_bytes(user.pk)),
                'token': default_token_generator.make_token(user),
                'protocol': 'https' if request.is_secure() else 'http',
            }
            email_content = render_to_string(email_template_name, context)

            send_mail(
                subject,
                email_content,
                settings.EMAIL_HOST_USER,
                [email],
                fail_silently=False
            )

            messages.info(request, "If an account with that email exists, we've sent instructions to reset your password.")
            return redirect('password_reset_done_redirect')

        except User.DoesNotExist:
            messages.error(request, "An account with that email does not exist.")
            return redirect('user_login_register')

    return redirect('user_login_register')

def password_reset_done_redirect(request):
    messages.info(request, "We've emailed you instructions for setting your password, if an account exists with the email you entered. You should receive them shortly.")
    return redirect(reverse('user_login_register') + '?reset_done=true')

def password_reset_complete_redirect(request):
    messages.success(request, "Your password has been reset. You may now log in with your new password.")
    return redirect(reverse('user_login_register') + '?reset_complete=true')

def kabsueats_main_view(request):
    """
    Central view for displaying all food establishments with various filters.
    This view handles category, status, search, and alphabetical filtering.
    """
    category_name = request.GET.get('category', '')
    search_query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    alpha_filter = request.GET.get('alpha', '')

    food_establishments_queryset = FoodEstablishment.objects.all()
    current_category = None

    if category_name:
        try:
            current_category = Category.objects.get(name__iexact=category_name)
            food_establishments_queryset = food_establishments_queryset.filter(category=current_category)
        except Category.DoesNotExist:
            current_category = None
            messages.error(request, f"Category '{category_name}' not found.")

    if search_query:
        food_establishments_queryset = food_establishments_queryset.filter(
            Q(name__icontains=search_query) |
            Q(amenities__name__icontains=search_query)
        ).distinct()

    if status_filter == 'Open':
        food_establishments_queryset = food_establishments_queryset.filter(status='Open')
    elif status_filter == 'Closed':
        food_establishments_queryset = food_establishments_queryset.filter(status='Closed')

    if alpha_filter:
        food_establishments_queryset = food_establishments_queryset.filter(name__istartswith=alpha_filter)

    ref_lat = 14.4607
    ref_lon = 120.9822

    food_establishments_with_data = []
    for est in food_establishments_queryset:
        if est.latitude is not None and est.longitude is not None:
            distance_km = haversine(ref_lat, ref_lon, est.latitude, est.longitude)
            est.distance_meters = distance_km * 70
            est.distance = distance_km
        else:
            est.distance_meters = 0
            est.distance = 0

        rating_data = est.reviews.aggregate(Avg('rating'), Count('id'))
        est.average_rating = rating_data['rating__avg'] if rating_data['rating__avg'] is not None else 0
        est.review_count = rating_data['id__count']

        food_establishments_with_data.append(est)

    food_establishments_sorted = sorted(food_establishments_with_data, key=lambda x: x.distance)

    context = {
        'food_establishments': food_establishments_sorted,
        'category': {'name': current_category.name} if current_category else None,
        'status_filter': status_filter,
        'alpha_filter': alpha_filter,
        'q': search_query,
    }
    return render(request, 'webapplication/kabsueats.html', context)

@login_required(login_url='user_login_register')
def search_food_establishments(request):
    query = request.GET.get('q', '')
    if query:
        food_establishments = FoodEstablishment.objects.filter(name__icontains=query)
    else:
        food_establishments = FoodEstablishment.objects.all()

    return render(request, 'webapplication/kabsueats.html', {
        'food_establishments': food_establishments,
        'q': query
    })

@login_required
@require_http_methods(["POST"])
def update_profile(request):
    """
    Handles the POST request for updating the user's profile (picture and username).
    It returns a JSON response for the AJAX call.
    """
    try:
        # Kunin ang UserProfile instance, o gumawa kung wala pa (highly recommended)
        profile, created = UserProfile.objects.get_or_create(user=request.user)
    except Exception as e:
        return JsonResponse({'success': False, 'errors': 'Failed to retrieve/create user profile.'}, status=400)

    # I-instantiate ang form gamit ang POST data at FILES (para sa image)
    form = UserProfileUpdateForm(request.POST, request.FILES, instance=profile)

    if form.is_valid():
        try:
            profile = form.save()
            
            # Kunin ang URL ng bagong profile picture
            profile_pic_url = profile.profile_picture.url if profile.profile_picture else '/static/images/placeholder_profile.png'
            
            # I-return ang success JSON response
            return JsonResponse({
                'success': True,
                'message': 'Profile updated successfully!',
                'username': profile.user.username,
                'profile_picture_url': profile_pic_url
            })
        except Exception as e:
            # Error sa pag-save sa database
            return JsonResponse({'success': False, 'errors': f'Database error: {str(e)}'}, status=500)
    else:
        # I-extract ang errors para i-display
        errors = '; '.join([f"{k}: {v[0]}" for k, v in form.errors.items()])
        return JsonResponse({'success': False, 'errors': errors}, status=400)

def category_establishments_view(request, category_name):
    try:
        category = Category.objects.get(name__iexact=category_name)
    except Category.DoesNotExist:
        raise Http404("Category does not exist")

    food_establishments = category.foodestablishment_set.all().annotate(
        review_count=Count('review'),
        average_rating=Avg('review__rating')
    ).order_by('?') # Default sort

    status_filter = request.GET.get('status', '')
    alpha_filter = request.GET.get('alpha', '')
    distance_sort = request.GET.get('distance', '')
    rating_sort = request.GET.get('rating', '')
    query = request.GET.get('q', '')

    if status_filter:
        food_establishments = food_establishments.filter(status=status_filter)

    if alpha_filter:
        food_establishments = food_establishments.filter(name__startswith=alpha_filter)

    if query:
        food_establishments = food_establishments.filter(name__icontains=query)

    if distance_sort == 'nearest':
        food_establishments = food_establishments.order_by('distance')
    elif distance_sort == 'farthest':
        food_establishments = food_establishments.order_by('-distance')

    if rating_sort == 'highest':
        food_establishments = food_establishments.order_by('-average_rating')
    elif rating_sort == 'lowest':
        food_establishments = food_establishments.order_by('average_rating')
    context = {
        'category': category,
        'food_establishments': food_establishments,
        'status_filter': status_filter,
        'alpha_filter': alpha_filter,
        'q': query,
    }
    return render(request, 'home.html', context)

@require_POST
@login_required
@require_http_methods(['POST'])
def submit_review(request, establishment_id):
    establishment = get_object_or_404(FoodEstablishment, pk=establishment_id)

    if not request.user.is_authenticated:
        messages.error(request, "Please log in to submit a review.")
        return redirect('food_establishment_details', establishment_id=establishment_id)

    existing_review = Review.objects.filter(user=request.user, establishment=establishment).first()
    if existing_review:
        messages.error(request,
                       "You have already submitted a review for this establishment. You can edit your existing review instead.")
        return redirect('food_establishment_details', establishment_id=establishment_id)

    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.establishment = establishment
            review.save()
            cache.delete(f'establishment_{establishment_id}_reviews')

            messages.success(request, "Your review has been submitted successfully!")
            return redirect('food_establishment_details', establishment_id=establishment_id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Error in {field}: {error}")
            return redirect('food_establishment_details', establishment_id=establishment_id)

    return redirect('food_establishment_details', establishment_id=establishment_id)

@login_required
def edit_review(request, establishment_id, review_id):
    """
    Endpoint for editing a user's review for a given establishment.
    """
    establishment = get_object_or_404(FoodEstablishment, id=establishment_id)
    review = get_object_or_404(Review, id=review_id, establishment=establishment)

    if review.user != request.user:
        return HttpResponseForbidden("You are not authorized to edit this review.")

    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES, instance=review)
        if form.is_valid():
            form.save()
            from django.core.cache import cache
            cache.delete(f'establishment_{establishment_id}_reviews')

            messages.success(request, 'Review updated successfully!')
            return redirect('food_establishment_details', establishment_id=establishment_id)
        else:
            all_reviews = Review.objects.filter(establishment=establishment).order_by('-created_at')
            user_review = review
            other_reviews = all_reviews.exclude(id=review.id)
            context = {
                'establishment': establishment,
                'menu_items': MenuItem.objects.filter(food_establishment=establishment),
                'average_rating': all_reviews.aggregate(Avg('rating'))['rating__avg'],
                'review_form': form,
                'user_review': user_review,
                'other_reviews': other_reviews,
            }
            messages.error(request, 'There was an error updating your review. Please check the form.')
            return render(request, 'webapplication/food_establishment_details.html', context)
    return redirect('food_establishment_details', establishment_id=establishment_id)

@login_required
@require_POST
def delete_review(request, establishment_id, review_id):
    review = get_object_or_404(Review, pk=review_id)

    if review.user != request.user:
        return HttpResponseForbidden("You are not authorized to delete this review.")
    establishment_id = review.establishment.id
    review.delete()

    cache.delete(f'establishment_{establishment_id}_reviews')
    messages.success(request, 'Review deleted successfully!')
    return redirect('food_establishment_details', establishment_id=establishment_id)

def food_establishment_details(request, establishment_id):
    """
    Show establishment details, menu items, and reviews.
    """
    
    # 1. Kunin ang establishment, kasama ang Average Rating at Review Count
    establishment = get_object_or_404(
        FoodEstablishment.objects.annotate(
            average_rating=Avg('reviews__rating'),
            review_count=Count('reviews')
        ),
        id=establishment_id
    )
    
    # 2. Kunin ang lahat ng reviews
    all_reviews = Review.objects.filter(establishment=establishment).order_by('-created_at')

    user_review = None
    other_reviews = all_reviews
    
    # 3. Ihiwalay ang review ng user
    if request.user.is_authenticated:
        user_review = all_reviews.filter(user=request.user).first()
        if user_review:
            other_reviews = all_reviews.exclude(id=user_review.id)
            
    # Review form setup
    review_form = ReviewForm(instance=user_review) if user_review else ReviewForm()

    # --- Menu Item Filters (Hindi ginalaw) ---
    menu_items = MenuItem.objects.filter(food_establishment=establishment)
    search_query = request.GET.get('search')
    filter_first_letter = request.GET.get('filter_first_letter')
    sort_price = request.GET.get('sort_price')
    filter_availability = request.GET.get('filter_availability')
    filter_top_seller = request.GET.get('filter_top_seller')

    if search_query:
        menu_items = menu_items.filter(name__icontains=search_query)
    # ... (iba pang filters)
    if filter_first_letter:
        menu_items = menu_items.filter(name__istartswith=filter_first_letter)

    if filter_availability == 'available':
        menu_items = menu_items.filter(is_available=True)
    elif filter_availability == 'sold_out':
        menu_items = menu_items.filter(is_available=False)

    if filter_top_seller == 'yes':
        menu_items = menu_items.filter(is_top_seller=True)

    if sort_price == 'asc':
        menu_items = menu_items.order_by('price')
    elif sort_price == 'desc':
        menu_items = menu_items.order_by('-price')
    else:
        menu_items = menu_items.order_by('-is_top_seller', 'name')
    # ----------------------------------------

    # 4. Final Context para sa Template
    context = {
        'establishment': establishment,         
        'menu_items': menu_items,
        'latitude': establishment.latitude,
        'longitude': establishment.longitude,
        'average_rating': establishment.average_rating if establishment.average_rating is not None else 0, 
        'review_form': review_form,
        'user_review': user_review,             
        'reviews': other_reviews,               
        'is_guest': not request.user.is_authenticated,
    }
    return render(request, 'webapplication/food_establishment_details.html', context)

@require_POST
@login_required
@require_http_methods(['POST'])
def submit_review(request, establishment_id):
    establishment = get_object_or_404(FoodEstablishment, pk=establishment_id)

    if not request.user.is_authenticated:
        messages.error(request, "Please log in to submit a review.")
        return redirect('food_establishment_details', establishment_id=establishment_id)

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.establishment = establishment
            review.save()
            messages.success(request, "Your review has been submitted successfully!")
            return redirect('food_establishment_details', establishment_id=establishment_id)
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Error in {field}: {error}")
            return redirect('food_establishment_details', establishment_id=establishment_id)
    return redirect('food_establishment_details', establishment_id=establishment_id)

@login_required
def edit_review(request, establishment_id, review_id):
    """
    Endpoint for editing a user's review for a given establishment.
    This matches the frontend's URL structure: /food_establishment/<establishment_id>/edit_review/<review_id>/
    """
    establishment = get_object_or_404(FoodEstablishment, id=establishment_id)
    review = get_object_or_404(Review, id=review_id, establishment=establishment)

    if review.user != request.user:
        return HttpResponseForbidden("You are not authorized to edit this review.")

    if request.method == 'POST':
        form = ReviewForm(request.POST, request.FILES, instance=review)
        if form.is_valid():
            form.save()
            messages.success(request, 'Review updated successfully!')
            return redirect('food_establishment_details', establishment_id=establishment_id)
        else:
            all_reviews = Review.objects.filter(establishment=establishment).order_by('-created_at')
            user_review = review
            other_reviews = all_reviews.exclude(id=review.id)
            context = {
                'establishment': establishment,
                'menu_items': MenuItem.objects.filter(food_establishment=establishment),
                'average_rating': all_reviews.aggregate(Avg('rating'))['rating__avg'],
                'review_form': form,
                'user_review': user_review,
                'other_reviews': other_reviews,
            }
            messages.error(request, 'There was an error updating your review. Please check the form.')
            return render(request, 'webapplication/food_establishment_details.html', context)
    return redirect('food_establishment_details', establishment_id=establishment_id)

@login_required(login_url='user_login_register')
def view_directions(request, establishment_id):
    establishment = get_object_or_404(FoodEstablishment, id=establishment_id)
    latitude = establishment.latitude
    longitude = establishment.longitude
    name = establishment.name

    if latitude is None or longitude is None:
        return render(request, 'webapplication/view_directions.html', {'error': 'Location not set for this establishment.'})

    context = {
        'establishment': establishment,
        'latitude': latitude,
        'longitude': longitude,
    }
    return render(request, 'webapplication/view_directions.html', context)

@login_required(login_url='user_login_register')
def toggle_item_availability(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(MenuItem, id=item_id)
        establishment_id_in_session = request.session.get('food_establishment_id')

        if not establishment_id_in_session or item.food_establishment.id != int(establishment_id_in_session):
            messages.error(request, "You are not authorized to perform this action.")
            return redirect(reverse_lazy('food_establishment_dashboard'))

        item.is_available = not item.is_available
        item.save()

        if item.is_available:
            messages.success(request, f"'{item.name}' is now available.")
        else:
            messages.warning(request, f"'{item.name}' is now out of stock.")

        return redirect(reverse_lazy('food_establishment_dashboard'))

    messages.error(request, "Invalid request method.")
    return redirect(reverse_lazy('food_establishment_dashboard'))

#===================================================================================================================
# ===================================================END CLIENT=====================================================
#===================================================================================================================

#===================================================================================================================
# =================================================== OWNER ========================================================
#===================================================================================================================

def validate_invitation_code(request):
    """
    Handles the submission of an invitation code.
    If the code is valid, it redirects to the registration form.
    """
    if request.method == 'POST':
        form = InvitationCodeForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            try:
                # Find an unused invitation code
                invitation_code = InvitationCode.objects.get(code=code, is_used=False)
                # Store the invitation code ID in the session
                request.session['invitation_code_id'] = invitation_code.id
                messages.success(request, "Code validated successfully. You can now register your business.")
                return redirect('food_establishment_registration')
            except InvitationCode.DoesNotExist:
                messages.error(request, "Invalid or already used invitation code.")
    else:
        form = InvitationCodeForm()
    return render(request, 'webapplication/validate_invitation_code.html', {'form': form})

def food_establishment_registration(request):
    invitation_code_id = request.session.get('invitation_code_id')

    if not invitation_code_id:
        messages.error(request, 'You need a valid invitation code to register a new establishment.')
        return redirect('validate_invitation_code')

    try:
        invitation_code = InvitationCode.objects.get(id=invitation_code_id, is_used=False)
    except InvitationCode.DoesNotExist:
        messages.error(request, 'The invitation code is already used or invalid. Please try another one.')
        if 'invitation_code_id' in request.session:
            del request.session['invitation_code_id']
        return redirect('validate_invitation_code')

    if request.method == 'POST':
        form = FoodEstablishmentForm(request.POST, request.FILES)
        if form.is_valid():
            food_establishment = form.save()  
            invitation_code.used_by = food_establishment
            invitation_code.is_used = True
            invitation_code.save()

            if 'invitation_code_id' in request.session:
                del request.session['invitation_code_id']

            messages.success(request, f'Food Establishment created successfully! Your access code is: {food_establishment.access_code}. You can now log in with it.')
            return redirect('food_establishment_login')
        else:
            messages.error(request, 'Error creating Food Establishment. Please check the form.')
    else:
        form = FoodEstablishmentForm()

    return render(request, 'webapplication/businessowner.html', {'food_form': form})

@csrf_protect
def food_establishment_login(request):
    """
    Handles the login process for a food establishment owner using the access code.
    """
    if request.method == 'POST':
        code = request.POST.get('code')
        if not code:
            messages.error(request, "Please enter your code.")
            return render(request, 'webapplication/food_establishment_login.html')

        try:
            establishment = FoodEstablishment.objects.get(access_code=code)
            request.session['food_establishment_id'] = establishment.id
            messages.success(request, f"Login successful! Welcome to your dashboard, {establishment.name}.")
            return redirect('food_establishment_dashboard')

        except FoodEstablishment.DoesNotExist:
            messages.error(request, "Invalid code. Please check your code.")
            return render(request, 'webapplication/food_establishment_login.html')

    return render(request, 'webapplication/food_establishment_login.html')

def food_establishment_dashboard(request):
    """
    Renders the food establishment dashboard with real-time reviews.
    """
    # 1. Authentication Check
    establishment_id = request.session.get('food_establishment_id')
    if not establishment_id:
        messages.error(request, 'You must be logged in to view this page.')
        return redirect('food_establishment_login')

    # 2. Fetch Establishment Details
    establishment = get_object_or_404(FoodEstablishment, id=establishment_id)

    # 3. Initial Setup
    is_suspended = establishment.status == 'Disabled'
    status_form = None
    menu_item_form = None

    # 4. Handle POST Requests (Form Submissions)
    if request.method == 'POST':
        if 'update_status' in request.POST:
            # Update Establishment Details
            status_form = FoodEstablishmentUpdateForm(request.POST, request.FILES, instance=establishment)
            if status_form.is_valid():
                status_form.save()
                establishment.refresh_from_db()
                messages.success(request, "Store details updated successfully!")
            else:
                messages.error(request, "Please correct the errors below for store details.")
        elif 'add_menu_item' in request.POST:
            # Add New Menu Item
            menu_item_form = MenuItemForm(request.POST, request.FILES)
            if menu_item_form.is_valid():
                menu_item = menu_item_form.save(commit=False)
                menu_item.food_establishment = establishment
                menu_item.save()
                messages.success(request, f"'{menu_item.name}' added to your menu!")
            else:
                messages.error(request, "Please correct the errors for the new menu item.")
        else:
            messages.error(request, "Unknown form submission.")

    # 5. Initialize Forms for GET/Error display
    if status_form is None:
        status_form = FoodEstablishmentUpdateForm(instance=establishment)
    
    if menu_item_form is None:
        menu_item_form = MenuItemForm()

    # 6. Fetch Menu Items
    menu_items = MenuItem.objects.filter(food_establishment=establishment).order_by(
        '-is_top_seller',
        '-top_seller_marked_at',
        'name'
    )
    
    # 7. Fetch Reviews
    dashboard_reviews = Review.objects.filter(establishment=establishment).select_related('user').order_by(
        '-created_at')

    # 8. Calculate Review Statistics
    total_reviews = dashboard_reviews.count()
    if total_reviews > 0:
        average_rating = dashboard_reviews.aggregate(Avg('rating'))['rating__avg']
        average_rating = round(average_rating, 1) if average_rating else 0
    else:
        average_rating = 0

    # 9. Prepare Context
    context = {
        'establishment': establishment,
        'status_form': status_form,
        'menu_items': menu_items,
        'menu_item_form': menu_item_form,
        'is_suspended': is_suspended,
        'dashboard_reviews': dashboard_reviews,
        'total_reviews': total_reviews,
        'average_rating': average_rating,
    }

    # 10. Render Response and Control Caching
    response = render(request, 'webapplication/food_establishment_dashboard.html', context)
    # I-disable ang caching para ma-ensure na laging latest data ang nakikita
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


    """
    View for owner to change their food establishment's access code.
    The user must be the owner of a FoodEstablishment.
    """
    try:
        establishment = FoodEstablishment.objects.get(owner=request.user)
    except FoodEstablishment.DoesNotExist:
        messages.error(request, "Access Denied. You do not own a registered Food Establishment.")
        return redirect('kabsueats_home') # O saan man ang default redirect mo

    if request.method == 'POST':
        form = AccessCodeForm(request.POST)
        if form.is_valid():
            new_code = form.cleaned_data['new_access_code'].upper()
            
            # Tiyakin na hindi ginagamit ng ibang store ang code
            if FoodEstablishment.objects.exclude(pk=establishment.pk).filter(access_code=new_code).exists():
                messages.error(request, "This access code is already in use by another store. Please choose a different one.")
                # Pass the form back with error
                return render(request, 'webapplication/owner_access_code_settings.html', {'form': form, 'establishment': establishment})
            
            # Update ang code
            establishment.access_code = new_code
            establishment.save()
            messages.success(request, f"Your new Access Code has been successfully updated to: {new_code}")
            return redirect('owner_access_code_settings') # Redirect back to refresh
        else:
             messages.error(request, "There was an error in the form submission. Please check the details.")
             # Fall through to render with errors

    else: # GET request
        # I-display ang current access code sa initial form
        form = AccessCodeForm(initial={'new_access_code': establishment.access_code})

    context = {
        'form': form,
        'establishment': establishment,
        'title': 'Access Code Settings',
    }
    
    return render(request, 'webapplication/owner_access_code_settings.html', context)

    """
    Owner's settings page to update the establishment's access code.
    """
    try:
        # Tiyakin na ang user ay may FoodEstablishment na naka-associate
        establishment = FoodEstablishment.objects.get(owner=request.user)
    except FoodEstablishment.DoesNotExist:
        messages.error(request, "Error: Walang Food Establishment na naka-link sa iyong account.")
        return redirect('food_establishment_dashboard') # O isang error page

    if request.method == 'POST':
        form = AccessCodeForm(request.POST)
        if form.is_valid():
            new_code = form.cleaned_data['new_access_code'].upper()
            
            # Check kung may ibang establishment na gumagamit na ng code
            # at hindi ito ang kasalukuyang code ng establishment
            if FoodEstablishment.objects.filter(access_code=new_code).exclude(pk=establishment.pk).exists():
                messages.error(request, f"Error: Ang access code '{new_code}' ay ginagamit na ng ibang establisyimento.")
            else:
                establishment.access_code = new_code
                establishment.save(update_fields=['access_code'])
                messages.success(request, f"Successfully updated your Access Code to: {new_code}")
                # Optional: log the user out and redirect to owner login for security
                # return redirect('logout_owner') 
        else:
            # Add form errors as messages
            for field in form:
                for error in field.errors:
                    messages.error(request, f"{field.label}: {error}")
            for error in form.non_field_errors():
                messages.error(request, f"Form Error: {error}")
    else:
        # Para sa GET request, ipakita ang blank form
        form = AccessCodeForm()

    context = {
        'establishment': establishment,
        'form': form,
    }
    return render(request, 'webapplication/owner_settings.html', context)

def logout_owner(request):
    """Logs out the owner and redirects them to the owner login page."""
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, "You have been successfully logged out from your dashboard.")
    return redirect(reverse('food_establishment_login'))

def toggle_item_availability(request, item_id):
    if request.method == 'POST':
        item = get_object_or_404(MenuItem, id=item_id, establishment=request.user.food_establishment)
        item.is_available = not item.is_available
        item.save()
        return redirect('food_establishment_dashboard')
    return HttpResponseBadRequest()

def delete_menu_item(request, item_id):
    establishment_id = request.session.get('food_establishment_id')
    if not establishment_id:
        return HttpResponseForbidden("You are not logged in as a food establishment owner.")

    food_establishment = get_object_or_404(FoodEstablishment, pk=establishment_id)
    menu_item = get_object_or_404(MenuItem, pk=item_id, food_establishment=food_establishment)

    if request.method == 'POST':
        menu_item.delete()
        messages.success(request, 'Menu item deleted successfully.')
        return redirect('food_establishment_dashboard')

    return redirect('food_establishment_dashboard')

@login_required(login_url='food_establishment_login')
def store_reviews_view(request):
    """
    Renders the page for the food establishment owner to view their store's reviews.
    """
    establishment_id = request.session.get('food_establishment_id')
    if not establishment_id:
        messages.error(request, "You must be logged in to view this page.")
        return redirect('food_establishment_login')

    establishment = get_object_or_404(FoodEstablishment, pk=establishment_id)
    reviews = Review.objects.filter(establishment=establishment).order_by('-created_at')

    context = {
        'establishment': establishment,
        'reviews': reviews,
    }
    return render(request, 'webapplication/store_reviews.html', context)

@require_POST
def edit_menu_item(request, item_id):
    food_establishment_id = request.session.get('food_establishment_id')
    establishment = get_object_or_404(FoodEstablishment, id=food_establishment_id)
    menu_item = get_object_or_404(MenuItem, id=item_id, food_establishment=establishment)
    form = MenuItemForm(request.POST, request.FILES, instance=menu_item)
    if form.is_valid():
        form.save()
        messages.success(request, f"'{menu_item.name}' updated successfully.")
    else:

        for field, errors in form.errors.items():
            for error in errors:
                messages.error(request, f"Error in '{form.fields[field].label}': {error}")
    return redirect("food_establishment_dashboard")

@csrf_exempt
@require_http_methods(["PATCH"])
def toggle_establishment_status(request, establishment_id):
    """
    Toggles the status of a food establishment between 'Open' and 'Disabled'.
    """
    try:
        establishment = get_object_or_404(FoodEstablishment, id=establishment_id)
        current_status = establishment.status

        if current_status == 'Open':
            establishment.status = 'Disabled'
            message = "Food establishment successfully disabled."
        else:
            establishment.status = 'Open'
            message = "Food establishment successfully enabled."

        establishment.save()
        return JsonResponse({'message': message, 'status': establishment.status})
    except FoodEstablishment.DoesNotExist:
        return HttpResponseBadRequest("Food establishment not found.")
    
@require_POST
def toggle_top_seller(request, item_id):
    """
    Toggles a specific menu item's 'is_top_seller' status.
    This now allows multiple items to be marked as a top seller.
    """
    item = get_object_or_404(MenuItem, id=item_id)
    establishment_id = request.session.get('food_establishment_id')

    if not establishment_id or item.food_establishment.id != int(establishment_id):
        messages.error(request, "You are not authorized to perform this action.")
        return redirect(reverse_lazy('food_establishment_dashboard'))

    item.is_top_seller = not item.is_top_seller

    if item.is_top_seller:
        item.top_seller_marked_at = timezone.now()
        messages.success(request, f"'{item.name}' has been marked as a top seller.")
    else:
        item.top_seller_marked_at = None
        messages.info(request, f"'{item.name}' has been unmarked as a top seller.")

    item.save()

    return redirect(reverse_lazy('food_establishment_dashboard'))    



    # Dahil ginamit ang URL na ito sa 'Add New Menu Item' button mo, kailangan itong may view function.
    # Ito ay temporary placeholder lamang. Palitan ito ng actual logic mo.
    messages.info(request, "Please use the 'Add New Menu Item' modal on the dashboard page.")
    return redirect('food_establishment_dashboard') 

def owner_access_code_settings(request):
    """
    Handles the view and update logic for the establishment's Access Code.
    Authentication is based on the session ID.
    """
    # 1. Kinukuha ang ID ng establishment mula sa session para malaman kung sino ang naka-login.
    establishment_id = request.session.get('food_establishment_id')
    if not establishment_id:
        messages.error(request, 'You must be logged in to view this page.')
        return redirect('food_establishment_login')

    # 2. Kinukuha ang object ng establishment mula sa database gamit ang session ID.
    establishment = get_object_or_404(FoodEstablishment, id=establishment_id)

    # 3. Kung ang form ay sinubmit (POST request).
    if request.method == 'POST':
        form = AccessCodeForm(request.POST)
        if form.is_valid():
            new_code = form.cleaned_data['new_access_code'].upper()

            # Tinitingnan kung ang bagong code ay ginagamit na ng iba.
            if FoodEstablishment.objects.exclude(pk=establishment.pk).filter(access_code=new_code).exists():
                messages.error(request, "This access code is already in use. Please choose a different one.")
            else:
                # Kung hindi pa ginagamit, ise-save ang bagong code sa database.
                establishment.access_code = new_code
                establishment.save(update_fields=['access_code'])
                messages.success(request, f"Successfully updated Access Code to: {new_code}")
                return redirect('owner_access_code_settings') # Ire-redirect pabalik sa settings page.
    
    # 4. Kung ang page ay ni-load lang (GET request).
    else:
        form = AccessCodeForm()

    # 5. Inihahanda ang data na ipapasa sa HTML template.
    context = {
        'establishment': establishment,
        'form': form
    }
    return render(request, 'webapplication/owner_access_code_settings.html', context)

#===================================================================================================================
# ================================================END OWNER ========================================================
#===================================================================================================================

# =======================================================================
# CART MANAGEMENT
# =======================================================================
@csrf_exempt 
@login_required
@require_POST
def add_to_cart(request):
    """
    Adds a menu item to the user's active shopping cart (Order with status='PENDING').
    Handles quantity updates if the item is already in the cart.
    Also handles the case where an item from a different establishment is added.
    """
    try:
        # 1. Parse JSON data from the request body
        data = json.loads(request.body)
        menu_item_id = data.get('menu_item_id')
        
        # --- FIX PARA SA VALUEERROR NG QUANTITY ---
        try:
            # Subukang i-convert ang quantity sa integer
            quantity = int(data.get('quantity', 1)) 
        except ValueError:
            # Kung hindi valid integer, magbalik ng 400 Bad Request
            return JsonResponse({'success': False, 'message': 'Invalid quantity format. Quantity must be a whole number.'}, status=400)
        # -------------------------------------------
        
        # Validation (Ito ang malamang na dahilan ng 400 Bad Request sa logs mo)
        if not menu_item_id or quantity <= 0:
            return JsonResponse({'success': False, 'message': 'Invalid item ID or quantity. Check if the item ID is present and quantity is greater than 0.'}, status=400)

        # 2. Get MenuItem object
        menu_item = get_object_or_404(MenuItem, id=menu_item_id)
        establishment = menu_item.establishment

        # 3. Find or Create the active Order (Cart)
        try:
            # FIX: select_related() is correctly called on the QuerySet manager
            active_cart = Order.objects.select_related('establishment').get(
                user=request.user, 
                status='PENDING'
            )
            
            # 4. Check for cross-establishment conflict
            if active_cart.establishment != establishment:
                # Prompt the user on the frontend to clear the existing cart
                return JsonResponse({
                    'success': False, 
                    'message': f"Your cart currently contains items from {active_cart.establishment.name}. Do you want to clear your current cart and add this item from {establishment.name}?",
                    'action': 'CLEAR_REQUIRED',
                    'new_establishment_id': establishment.id
                }, status=409) # 409 Conflict

        except Order.DoesNotExist:
            # Create a new cart if none exists
            active_cart = Order.objects.create(
                user=request.user,
                establishment=establishment,
                status='PENDING',
            )

        # 5. Find or Create the OrderItem
        order_item, created = OrderItem.objects.get_or_create(
            order=active_cart,
            menu_item=menu_item,
            defaults={
                'quantity': quantity,
                'price_at_order': menu_item.price 
            }
        )

        if not created:
            # If item exists, update the quantity (add the new quantity to the existing one)
            order_item.quantity += quantity
            order_item.price_at_order = menu_item.price
            order_item.save(update_fields=['quantity', 'price_at_order'])
        
        # 6. Update the Order total amount
        active_cart.update_total() 

        # 7. Get the new cart count
        # Siguraduhin na imported ang Sum from django.db.models
        from django.db.models import Sum 
        cart_count = OrderItem.objects.filter(order=active_cart).aggregate(Sum('quantity'))['quantity__sum'] or 0

        return JsonResponse({
            'success': True,
            'message': f"{menu_item.name} has been added to your cart.",
            'cart_count': cart_count,
            'item_added': menu_item.name,
            'item_quantity': order_item.quantity
        })
    
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON in request body.'}, status=400)
    except MenuItem.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Menu item not found.'}, status=404)
    except Exception as e:
        # Log the detailed error for debugging
        print(f"Error adding to cart for user {request.user.id}: {e}")
        return JsonResponse({'success': False, 'message': 'An internal server error occurred.'}, status=500)
    
@login_required
def view_cart(request):
    """
    Nag-papakita ng active cart ng user at nagko-compute ng totals.
    """
    try:
        active_cart = Order.objects.prefetch_related(
            'orderitem_set__menu_item'
        ).get(user=request.user, status='PENDING')
        
        # Kuhanin ang OrderItems at I-SORT (halimbawa, by Menu Item name)
        # Ito ang magso-sort ng items sa Cart Page:
        cart_items = active_cart.orderitem_set.all().order_by('menu_item__name') 
        
        cart_count = cart_items.aggregate(Sum('quantity'))['quantity__sum'] or 0

    except Order.DoesNotExist:
        active_cart = None
        cart_items = []
        cart_count = 0

    context = {
        'cart': active_cart,
        'cart_items': cart_items,
        'cart_count': cart_count,
    }
    # Tiyakin na tama ang template path
    return render(request, 'webapplication/cart.html', context)

@login_required
@require_POST
def paymongo_checkout(request):
    # Tiyakin na may PayMongo Secret Key
    PAYMONGO_SECRET_KEY = settings.PAYMONGO_SECRET_KEY
    if not PAYMONGO_SECRET_KEY:
        return JsonResponse({'success': False, 'error': 'PayMongo secret key is not configured.'}, status=500)

    try:
        cart = Cart.objects.get(user=request.user, is_active=True)
        cart_items = CartItem.objects.filter(cart=cart)

        if not cart_items.exists():
            return JsonResponse({'success': False, 'error': 'Cart is empty.'}, status=400)

        # 1. Prepare Line Items for PayMongo
        line_items = []
        total_amount_in_cents = 0

        for item in cart_items:
            # I-compute ang total price ng item sa cents
            item_total = int(item.total_price * 100) 
            total_amount_in_cents += item_total
            
            line_items.append({
                "amount": item_total,
                "currency": "PHP",
                "name": item.menu_item.name,
                "quantity": item.quantity,
            })
            
        # Idagdag ang Delivery Fee (Halimbawa: 50.00 PHP = 5000 cents)
        DELIVERY_FEE_CENTS = 5000
        total_amount_in_cents += DELIVERY_FEE_CENTS
        
        line_items.append({
            "amount": DELIVERY_FEE_CENTS,
            "currency": "PHP",
            "name": "Delivery Fee",
            "quantity": 1,
        })

        # 2. Gumawa ng Checkout Session sa PayMongo
        base_url = f"{request.scheme}://{request.get_host()}"
        
        # Success and Cancel URLs - gagamitin ang isang view function
        success_url = base_url + reverse('payment_status', kwargs={'status': 'success'})
        cancel_url = base_url + reverse('payment_status', kwargs={'status': 'cancel'})

        payload = {
            "data": {
                "attributes": {
                    "billing": {
                        "name": request.user.get_full_name() or request.user.username,
                        "email": request.user.email,
                        # Other details like phone, address, etc.
                    },
                    "send_email": True,
                    "show_description": True,
                    "show_line_items": True,
                    "description": f"Order from {cart.establishment.name}",
                    "line_items": line_items,
                    "payment_method_types": ["gcash"],
                    "success_url": success_url,
                    "cancel_url": cancel_url,
                    "metadata": {
                        "user_id": request.user.id,
                        "establishment_id": cart.establishment.id,
                    }
                }
            }
        }
        
        # PayMongo API Call
        headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'Authorization': f'Basic {settings.PAYMONGO_SECRET_KEY}'
        }
        
        PAYMONGO_API_URL = "https://api.paymongo.com/v1/checkout_sessions"
        response = requests.post(PAYMONGO_API_URL, headers=headers, json=payload)
        response.raise_for_status() # Raise exception for HTTP errors (4xx or 5xx)
        
        checkout_session_data = response.json().get('data', {}).get('attributes', {})
        checkout_url = checkout_session_data.get('checkout_url')
        paymongo_id = response.json().get('data', {}).get('id')

        if not checkout_url:
            raise Exception("PayMongo did not return a checkout URL.")

        # 3. Create Order object in the database (Status: PENDING)
        order = Order.objects.create(
            user=request.user,
            establishment=cart.establishment,
            status='PENDING',
            total_amount=total_amount_in_cents / 100, # Back to pesos
            paymongo_checkout_id=paymongo_id
        )

        # Move CartItems to OrderItems
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                menu_item=item.menu_item,
                quantity=item.quantity,
                price_at_order=item.menu_item.price
            )
        
        # Clear the cart after creating the order
        cart_items.delete()
        cart.establishment = None
        cart.save()
        
        # 4. Ibalik ang PayMongo URL sa JS para i-redirect ang user
        return JsonResponse({'success': True, 'checkout_url': checkout_url})

    except Cart.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Active cart not found.'}, status=404)
    except requests.exceptions.HTTPError as e:
        error_details = response.json() if 'response' in locals() and response.content else None
        print(f"PayMongo API HTTP Error: {e}. Details: {error_details}")
        # Simpleng error handling: kunin ang error message mula sa PayMongo response
        error_msg = error_details.get('errors', [{}])[0].get('detail', 'Payment processor error. Please try again later.') if error_details else 'Payment processor error. Please try again later.'
        return JsonResponse({'success': False, 'message': error_msg}, status=500)
    except Exception as e:
        print(f"Internal Error during checkout: {e}")
        return JsonResponse({'success': False, 'message': 'An unexpected error occurred during checkout.'}, status=500)

def payment_status(request, status):
    """View to display payment success or cancellation."""
    # Note: Sa production, dapat may PayMongo Webhook Handler para i-verify ang status.
    # Pero for now, ipapakita lang ang message batay sa URL
    
    # Simple context based on status
    if status == 'success':
        title = "Payment Successful!"
        message = "Your order has been placed successfully. You will receive an update once the establishment processes your order."
    elif status == 'cancel':
        title = "Payment Cancelled"
        message = "Your payment was cancelled. You can return to your cart and try again."
    else:
        # Should not happen with current setup but for safety
        title = "Payment Status"
        message = "An unknown payment status was received."

    context = {
        'title': title,
        'message': message,
        'is_success': status == 'success',
        'home_url': reverse('kabsueats_home')
    }
    
    return render(request, 'webapplication/payment_status.html', context)

@login_required
@require_POST
def clear_cart(request):
    """
    Clears the user's active shopping cart (Order with status='PENDING').
    """
    try:
        active_cart = Order.objects.get(
            user=request.user, 
            status='PENDING'
        )
        
        active_cart.delete()
        
        return JsonResponse({
            'success': True, 
            'message': 'Your cart has been successfully cleared.',
            'cart_count': 0 
        })
        
    except Order.DoesNotExist:
        return JsonResponse({
            'success': True, 
            'message': 'Your cart was already empty.',
            'cart_count': 0
        })
    except Exception as e:
        print(f"Error clearing cart: {e}")
        return JsonResponse({
            'success': False, 
            'message': 'An unexpected error occurred while clearing the cart.'
        }, status=500)