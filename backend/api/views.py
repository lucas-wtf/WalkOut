"""
API views for WALK OUT app.
"""
from rest_framework import viewsets, status, views
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone

from users.models import User
from shapes.models import Shape, UserShape
from routes.models import Route, Walk
from .serializers import (
    UserSerializer, UserCreateSerializer,
    ShapeSerializer, ShapeCreateSerializer, UserShapeSerializer,
    RouteSerializer, RouteCreateSerializer,
    WalkSerializer, WalkCreateSerializer, WalkUpdateSerializer,
    AIShapeGenerateSerializer, ShapeRecognitionSerializer
)
from shapes.services import ShapeService
from shapes.ai_service import AIShapeService
from routes.path_matcher import PathMatcher


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet for user management."""
    queryset = User.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserCreateSerializer
        return UserSerializer


class ShapeViewSet(viewsets.ModelViewSet):
    """ViewSet for shape management."""
    queryset = Shape.objects.filter(is_active=True)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ShapeCreateSerializer
        return ShapeSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(category=category)
        preset_only = self.request.query_params.get('preset_only')
        if preset_only and preset_only.lower() == 'true':
            queryset = queryset.filter(is_preset=True)
        return queryset
    
    @action(detail=False, methods=['get'])
    def presets(self, request):
        """Get all preset shapes."""
        presets = Shape.objects.filter(is_preset=True, is_active=True)
        serializer = ShapeSerializer(presets, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate a shape using AI from a text prompt."""
        serializer = AIShapeGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            ai_service = AIShapeService()
            shape_data = ai_service.generate_shape_from_prompt(
                serializer.validated_data['prompt']
            )
            
            # Create the shape
            shape = Shape.objects.create(
                name=shape_data.get('name', 'AI Generated Shape'),
                description=shape_data.get('description', ''),
                category='custom',
                icon=shape_data.get('icon', '✨'),
                is_preset=False
            )
            shape.points = shape_data.get('points', [])
            shape.svg_path = shape_data.get('svg_path', '')
            shape.save()
            
            return Response(ShapeSerializer(shape).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['post'])
    def recognize(self, request):
        """Recognize a shape from a drawn image."""
        serializer = ShapeRecognitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            ai_service = AIShapeService()
            shape_data = ai_service.recognize_shape_from_image(
                serializer.validated_data['image']
            )
            
            # Create the shape
            shape = Shape.objects.create(
                name=shape_data.get('name', 'Drawn Shape'),
                description=shape_data.get('description', ''),
                category='custom',
                icon=shape_data.get('icon', '✏️'),
                is_preset=False
            )
            shape.points = shape_data.get('points', [])
            shape.svg_path = shape_data.get('svg_path', '')
            shape.save()
            
            return Response(ShapeSerializer(shape).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class RouteViewSet(viewsets.ModelViewSet):
    """ViewSet for route management."""
    queryset = Route.objects.all()
    serializer_class = RouteSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        # Filter by user if provided
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Create a new route by matching a shape to real roads."""
        serializer = RouteCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        shape = get_object_or_404(Shape, id=serializer.validated_data['shape_id'])
        
        # Create the route
        route = Route.objects.create(
            shape=shape,
            center_lat=serializer.validated_data['center_lat'],
            center_lng=serializer.validated_data['center_lng'],
            target_distance=serializer.validated_data['target_distance'],
            road_type=serializer.validated_data.get('road_type', 'mixed'),
            altitude_preference=serializer.validated_data.get('altitude_preference', 'moderate'),
            status='generating'
        )
        
        # Generate the route path
        try:
            path_matcher = PathMatcher()
            route_data = path_matcher.match_shape_to_route(
                shape_points=shape.points,
                center_lat=route.center_lat,
                center_lng=route.center_lng,
                target_distance=route.target_distance
            )
            
            route.waypoints = route_data.get('waypoints', [])
            route.actual_distance = route_data.get('distance')
            route.estimated_time = route_data.get('estimated_time')
            route.elevation_gain = route_data.get('elevation_gain')
            route.elevation_loss = route_data.get('elevation_loss')
            route.match_score = route_data.get('match_score')
            route.status = 'ready'
            route.save()
            
            return Response(RouteSerializer(route).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            route.status = 'failed'
            route.save()
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class WalkViewSet(viewsets.ModelViewSet):
    """ViewSet for walk management."""
    queryset = Walk.objects.all()
    serializer_class = WalkSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        return queryset
    
    def create(self, request, *args, **kwargs):
        """Start a new walk."""
        serializer = WalkCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        route = get_object_or_404(Route, id=serializer.validated_data['route_id'])
        
        # Get user if authenticated, otherwise allow anonymous
        user_id = request.data.get('user_id')
        user = get_object_or_404(User, id=user_id) if user_id else None
        
        walk = Walk.objects.create(
            route=route,
            user=user,
            status='active'
        )
        
        return Response(WalkSerializer(walk).data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def update_position(self, request, pk=None):
        """Update walk with new GPS position."""
        walk = self.get_object()
        
        if walk.status != 'active':
            return Response(
                {'error': 'Cannot update position for inactive walk'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = WalkUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        trajectory_point = serializer.validated_data.get('trajectory_point')
        if trajectory_point:
            trajectory = walk.trajectory
            trajectory.append(trajectory_point)
            walk.trajectory = trajectory
            
            # Update distance walked
            if len(trajectory) > 1:
                from routes.path_matcher import PathMatcher
                walk.distance_walked = PathMatcher.calculate_trajectory_distance(trajectory)
            
            walk.save()
        
        return Response(WalkSerializer(walk).data)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Complete a walk and calculate final stats."""
        walk = self.get_object()
        
        if walk.status == 'completed':
            return Response(
                {'error': 'Walk is already completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calculate final stats
        walk.status = 'completed'
        walk.completed_at = timezone.now()
        walk.duration = (walk.completed_at - walk.started_at).total_seconds()
        
        # Calculate match score
        if walk.trajectory:
            from routes.path_matcher import PathMatcher
            walk.final_match_score = PathMatcher.calculate_match_score(
                walk.trajectory,
                walk.route.shape.points
            )
        
        # Estimate calories (rough: ~60 calories per km for average person)
        walk.calories_burned = walk.distance_walked * 60
        
        walk.save()
        
        # Update user stats
        if walk.user:
            walk.user.total_walks += 1
            walk.user.total_distance += walk.distance_walked
            walk.user.save()
        
        return Response(WalkSerializer(walk).data)
    
    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        """Pause a walk."""
        walk = self.get_object()
        if walk.status == 'active':
            walk.status = 'paused'
            walk.save()
        return Response(WalkSerializer(walk).data)
    
    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        """Resume a paused walk."""
        walk = self.get_object()
        if walk.status == 'paused':
            walk.status = 'active'
            walk.save()
        return Response(WalkSerializer(walk).data)
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Cancel a walk."""
        walk = self.get_object()
        if walk.status in ['active', 'paused']:
            walk.status = 'cancelled'
            walk.save()
        return Response(WalkSerializer(walk).data)


class ConfigView(views.APIView):
    """API endpoint to get app configuration."""
    
    def get(self, request):
        """Get client-side configuration."""
        from django.conf import settings
        
        return Response({
            'mapbox_token': settings.MAPBOX_ACCESS_TOKEN,
            'api_version': '1.0.0',
        })
