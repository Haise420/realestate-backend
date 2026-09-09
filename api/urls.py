from django.urls import path

from api.serializers import PropertyFavoriteToggleView
from . import views
from rest_framework_simplejwt.views import TokenRefreshView
from .views import CategoryListView, PropertyListView, PropertyCreateView, ChoicesView, PropertyImageUploadView, PropertyDetailView, ClientDetailView

urlpatterns = [
    path("auth/register/", views.register),
    path("auth/login/", views.login),
    path("auth/refresh/", TokenRefreshView.as_view()),
    path("auth/me/", views.me),
    path("categories/", CategoryListView.as_view(), name="categories"),
    path("properties/", PropertyListView.as_view(), name="properties"),
    path("properties/create/", PropertyCreateView.as_view(), name="property-create"),
    path("properties/add-images/", PropertyImageUploadView.as_view(), name="property-image-upload"),
    path("properties/<int:pk>/", PropertyDetailView.as_view(), name="property-detail"),
    path("clients/<int:pk>/", ClientDetailView.as_view(), name="client-detail"),
    path("properties/<int:pk>/favorite/",PropertyFavoriteToggleView.as_view(),name="property-favorite-toggle"),
    path("choices/", ChoicesView.as_view(), name="choices"),
    
]