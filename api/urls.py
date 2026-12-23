
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views.quicklinks_views import QuickLinkListView
from .views.auth_views import register, login, me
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
    path("auth/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", me),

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
