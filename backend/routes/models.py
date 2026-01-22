"""
Route models for WALK OUT app.
"""
from django.db import models
from django.conf import settings
import json


class Route(models.Model):
    """A generated route that matches a shape."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('generating', 'Generating'),
        ('ready', 'Ready'),
        ('failed', 'Failed'),
    ]
    
    # Reference to shape
    shape = models.ForeignKey(
        'shapes.Shape',
        on_delete=models.CASCADE,
        related_name='routes'
    )
    
    # User who requested this route
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='routes',
        null=True,
        blank=True
    )
    
    # Location center point
    center_lat = models.FloatField(help_text="Center latitude")
    center_lng = models.FloatField(help_text="Center longitude")
    
    # Route parameters
    target_distance = models.FloatField(help_text="Target distance in km")
    road_type = models.CharField(max_length=20, default='mixed')
    altitude_preference = models.CharField(max_length=20, default='moderate')
    
    # Generated route data
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    waypoints_json = models.TextField(blank=True, default='', help_text="JSON array of waypoints")
    
    # Route statistics
    actual_distance = models.FloatField(null=True, blank=True, help_text="Actual route distance in km")
    estimated_time = models.IntegerField(null=True, blank=True, help_text="Estimated time in minutes")
    elevation_gain = models.FloatField(null=True, blank=True, help_text="Elevation gain in meters")
    elevation_loss = models.FloatField(null=True, blank=True, help_text="Elevation loss in meters")
    match_score = models.FloatField(null=True, blank=True, help_text="Shape match score 0-100")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'routes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Route for {self.shape.name} at ({self.center_lat}, {self.center_lng})"
    
    @property
    def waypoints(self):
        """Get waypoints as Python list."""
        if self.waypoints_json:
            return json.loads(self.waypoints_json)
        return []
    
    @waypoints.setter
    def waypoints(self, value):
        """Set waypoints from Python list."""
        self.waypoints_json = json.dumps(value)


class Walk(models.Model):
    """A user's walking session."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='walks'
    )
    route = models.ForeignKey(
        Route,
        on_delete=models.CASCADE,
        related_name='walks'
    )
    
    # Walk status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Recorded trajectory
    trajectory_json = models.TextField(blank=True, default='', help_text="JSON array of GPS points with timestamps")
    
    # Walk statistics
    distance_walked = models.FloatField(default=0.0, help_text="Distance walked in km")
    duration = models.IntegerField(default=0, help_text="Duration in seconds")
    calories_burned = models.FloatField(default=0.0, help_text="Estimated calories burned")
    final_match_score = models.FloatField(null=True, blank=True, help_text="Final shape match score 0-100")
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'walks'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.user.username}'s walk on {self.started_at.strftime('%Y-%m-%d')}"
    
    @property
    def trajectory(self):
        """Get trajectory as Python list."""
        if self.trajectory_json:
            return json.loads(self.trajectory_json)
        return []
    
    @trajectory.setter
    def trajectory(self, value):
        """Set trajectory from Python list."""
        self.trajectory_json = json.dumps(value)
