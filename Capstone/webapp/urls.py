# your_app_name/urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

from . import views

urlpatterns = [
    # =========================================================
    # I. CLIENT (CUSTOMER) VIEWS AND FUNCTIONALITY
    # =========================================================

    # 1. Main Browsing & Information
    path('kabsueats/', views.kabsueats_main_view, name='kabsueats_home'),
    path('food_establishment/<int:establishment_id>/', views.food_establishment_details, name='food_establishment_details'),
    path('view-directions/<int:establishment_id>/', views.view_directions, name='view_directions'),
    path('about/', views.about_page, name='kabsueats_about'),

    # 2. User Authentication & Profile
    path('accounts/login/', views.user_login_register, name='user_login'),
    path('accounts/login_register/', views.user_login_register, name='user_login_register'), # Alias
    path('accounts/logout/', views.user_logout, name='user_logout'),
    path('accounts/google_login/', views.google_login, name='google_login'),
    path('accounts/google/callback/', views.google_callback, name='google_callback'),
    path('update_profile/', views.update_profile, name='update_profile'),

    # 3. Password Reset (Using Django Auth Views)
    path('accounts/forgot_password/', views.forgot_password, name='forgot_password'), # Custom View for initiating reset
    path('accounts/password_reset/', auth_views.PasswordResetView.as_view(template_name='webapplication/password_reset_form.html'), name='password_reset'),
    path('accounts/password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='webapplication/password_reset_done.html'), name='password_reset_done'),
    path('accounts/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='webapplication/password_reset_confirm.html'), name='password_reset_confirm'),
    path('accounts/reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='webapplication/password_reset_complete.html'), name='password_reset_complete'),
    # Custom Redirects
    path('accounts/password_reset_done_redirect/', views.password_reset_done_redirect, name='password_reset_done_redirect'),
    path('accounts/password_reset_complete_redirect/', views.password_reset_complete_redirect, name='password_reset_complete_redirect'),

    # 4. Cart & Payments (Checkout)
    path('cart/', views.view_cart, name='view_cart'),
    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('cart/clear/', views.clear_cart, name='clear_cart'),
    path('paymongo_checkout/', views.paymongo_checkout, name='paymongo_checkout'),
    path('payment-status/<str:status>/', views.payment_status, name='payment_status'),

    # 5. Review Submission & Management (Client Actions)
    path('food_establishment/<int:establishment_id>/submit_review/', views.submit_review, name='submit_review'),
    path('food_establishment/<int:establishment_id>/edit_review/<int:review_id>/', views.edit_review, name='edit_review'),
    path('food_establishment/<int:establishment_id>/delete_review/<int:review_id>/', views.delete_review, name='delete_review'),

    # =========================================================
    # II. BUSINESS OWNER VIEWS AND FUNCTIONALITY
    # =========================================================

    # 6. Owner Registration & Authentication
    path('accounts/validate-code/', views.validate_invitation_code, name='validate_invitation_code'),
    path('accounts/create-establishment/', views.food_establishment_registration, name='food_establishment_registration'),
    path('food_establishment/login/', views.food_establishment_login, name='food_establishment_login'),
    path('owner/logout/', views.logout_owner, name='logout_owner'),

    # 7. Owner Dashboard & Menu Management
    path('owner/access-code-settings/', views.owner_access_code_settings, name='owner_access_code_settings'),

    path('owner/dashboard/', views.food_establishment_dashboard, name='food_establishment_dashboard'),
    path('food_establishment/reviews/', views.store_reviews_view, name='store_reviews'), 
    path('toggle-top-seller/<int:item_id>/', views.toggle_top_seller, name='toggle_top_seller'),
    path('menu-item/<int:item_id>/toggle-availability/', views.toggle_item_availability, name='toggle_item_availability'),
    path('edit_menu_item/<int:item_id>/', views.edit_menu_item, name='edit_menu_item'),
    path('delete_menu_item/<int:item_id>/', views.delete_menu_item, name='delete_menu_item'),
]

# Serving media files during development (DEBUG=True)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)