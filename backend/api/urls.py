"""
API URL configuration for WALK OUT app.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, ShapeViewSet, RouteViewSet, WalkViewSet, ConfigView

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'shapes', ShapeViewSet)
router.register(r'routes', RouteViewSet)
router.register(r'walks', WalkViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('config/', ConfigView.as_view(), name='config'),
]
