"""
API serializers for WALK OUT app.
"""
from rest_framework import serializers
from users.models import User
from shapes.models import Shape, UserShape
from routes.models import Route, Walk


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model."""
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'avatar', 'bio',
            'preferred_distance', 'preferred_road_type', 'preferred_altitude',
            'total_walks', 'total_distance', 'date_joined'
        ]
        read_only_fields = ['id', 'date_joined', 'total_walks', 'total_distance']


class UserCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new users."""
    password = serializers.CharField(write_only=True, min_length=8)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password']
        read_only_fields = ['id']
    
    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user


class ShapeSerializer(serializers.ModelSerializer):
    """Serializer for Shape model."""
    points = serializers.JSONField(read_only=True)
    
    class Meta:
        model = Shape
        fields = [
            'id', 'name', 'description', 'category', 'points', 'svg_path',
            'icon', 'is_preset', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ShapeCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating shapes."""
    points = serializers.JSONField(write_only=True)
    
    class Meta:
        model = Shape
        fields = ['id', 'name', 'description', 'category', 'points', 'svg_path', 'icon']
        read_only_fields = ['id']
    
    def create(self, validated_data):
        points = validated_data.pop('points', [])
        shape = Shape.objects.create(**validated_data)
        shape.points = points
        shape.save()
        return shape


class UserShapeSerializer(serializers.ModelSerializer):
    """Serializer for UserShape model."""
    shape = ShapeSerializer(read_only=True)
    
    class Meta:
        model = UserShape
        fields = ['id', 'shape', 'custom_name', 'is_ai_generated', 'ai_prompt', 'created_at']
        read_only_fields = ['id', 'created_at']


class RouteSerializer(serializers.ModelSerializer):
    """Serializer for Route model."""
    shape = ShapeSerializer(read_only=True)
    waypoints = serializers.JSONField(read_only=True)
    
    class Meta:
        model = Route
        fields = [
            'id', 'shape', 'center_lat', 'center_lng', 'target_distance',
            'road_type', 'altitude_preference', 'status', 'waypoints',
            'actual_distance', 'estimated_time', 'elevation_gain', 'elevation_loss',
            'match_score', 'created_at'
        ]
        read_only_fields = ['id', 'status', 'waypoints', 'actual_distance', 
                          'estimated_time', 'elevation_gain', 'elevation_loss',
                          'match_score', 'created_at']


class RouteCreateSerializer(serializers.Serializer):
    """Serializer for creating routes."""
    shape_id = serializers.IntegerField()
    center_lat = serializers.FloatField()
    center_lng = serializers.FloatField()
    target_distance = serializers.FloatField(min_value=0.5, max_value=50.0)
    road_type = serializers.ChoiceField(choices=['paved', 'trail', 'mixed'], default='mixed')
    altitude_preference = serializers.ChoiceField(choices=['flat', 'moderate', 'challenging'], default='moderate')


class WalkSerializer(serializers.ModelSerializer):
    """Serializer for Walk model."""
    route = RouteSerializer(read_only=True)
    trajectory = serializers.JSONField(read_only=True)
    
    class Meta:
        model = Walk
        fields = [
            'id', 'route', 'status', 'trajectory', 'distance_walked',
            'duration', 'calories_burned', 'final_match_score',
            'started_at', 'completed_at'
        ]
        read_only_fields = ['id', 'started_at']


class WalkCreateSerializer(serializers.Serializer):
    """Serializer for creating walks."""
    route_id = serializers.IntegerField()


class WalkUpdateSerializer(serializers.Serializer):
    """Serializer for updating walks (adding trajectory points, completing, etc.)."""
    trajectory_point = serializers.DictField(required=False, help_text="GPS point {lat, lng, timestamp}")
    status = serializers.ChoiceField(choices=['active', 'paused', 'completed', 'cancelled'], required=False)


class AIShapeGenerateSerializer(serializers.Serializer):
    """Serializer for AI shape generation requests."""
    prompt = serializers.CharField(max_length=500, help_text="Description of the shape to generate")


class ShapeRecognitionSerializer(serializers.Serializer):
    """Serializer for shape recognition from drawn image."""
    image = serializers.CharField(help_text="Base64 encoded image of the drawn shape")
