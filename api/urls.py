
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views.quicklinks_views import QuickLinkListView
from .views.auth_views import register, login, me, verify_email, resend_verification, VerifiedTokenRefreshView, forgot_password, reset_password, change_password, google_auth
from .views.category_views import CategoryListView
from .views.client_views import ClientDetailView
from .views.choices_views import ChoicesView
from .views.property_views import (
    MyPropertiesView,
    PropertyListView,
    PropertyCreateView,
    PropertyImageUploadView,
    PropertyImageDeleteView,
    PropertyDetailView,
    MyPropertyDeleteView
)
from api.views.message_views import (
    ConversationListCreateView,
    ConversationMessagesView,
)
from .views.favorite_views import (
    PropertyFavoriteToggleView,
    PropertyFavoritesListView,
)
from .views.agency_views import AgencyListView


urlpatterns = [
    # AUTH
    path("auth/register/", register),
    path("auth/login/", login),
    path("auth/refresh/", VerifiedTokenRefreshView.as_view()),
    path("auth/me/", me),
    path("auth/verify-email/", verify_email),
    path("auth/resend-verification/", resend_verification),
    path("auth/forgot-password/", forgot_password, name="forgot-password"),
    path("auth/reset-password/", reset_password, name="reset-password"),
    path("auth/change-password/", change_password, name="change-password"),
    path("auth/google/", google_auth, name="google-auth"),
    # CATEGORIES
    path("categories/", CategoryListView.as_view(), name="categories"),

    # PROPERTIES
    path("properties/", PropertyListView.as_view(), name="properties"),
    path("properties/my/", MyPropertiesView.as_view(), name="my-properties"),
    path("properties/create/", PropertyCreateView.as_view(), name="property-create"),
    path("properties/add-images/", PropertyImageUploadView.as_view(), name="property-image-upload"),
    path("property-images/<int:image_id>/", PropertyImageDeleteView.as_view(), name="property-image-delete"),
    path("properties/<int:pk>/", PropertyDetailView.as_view(), name="property-detail"),
    path("properties/<int:pk>/delete/", MyPropertyDeleteView.as_view(), name="property-delete"),
    # FAVORITES
    path(
        "properties/<int:pk>/favorite/",
        PropertyFavoriteToggleView.as_view(),
        name="property-favorite-toggle",
    ),
    path(
        "properties/favorites/",
        PropertyFavoritesListView.as_view(),
        name="property-favorites",
    ),
    
    # MESSAGES
    path("conversations/", ConversationListCreateView.as_view(), name="conversation-list-create"),
    path("conversations/<int:conversation_id>/messages/", ConversationMessagesView.as_view(), name="conversation-messages"),

    # CLIENTS
    path("clients/<int:pk>/", ClientDetailView.as_view(), name="client-detail"),

    # CHOICES
    path("choices/", ChoicesView.as_view(), name="choices"),

    # AGENCIES
    path("agencies/", AgencyListView.as_view(), name="agency-list"),
    # QUICK LINKS
    path("quick-links/", QuickLinkListView.as_view(), name="quick-links"),
]
