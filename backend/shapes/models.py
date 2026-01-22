"""
Shape models for WALK OUT app.
"""
from django.db import models
from django.conf import settings
import json


class Shape(models.Model):
    """A shape template that users can select for their walk."""
    
    CATEGORY_CHOICES = [
        ('heart', 'Heart'),
        ('star', 'Star'),
        ('nature', 'Nature'),
        ('animal', 'Animal'),
        ('symbol', 'Symbol'),
        ('custom', 'Custom'),
    ]
    
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default='')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='custom')
    
    # Shape data stored as JSON array of points [{x, y}, ...]
    # Normalized to 0-1 range for scaling
    points_json = models.TextField(help_text="JSON array of {x, y} points normalized to 0-1")
    
    # SVG path for rendering preview
    svg_path = models.TextField(blank=True, default='', help_text="SVG path string for rendering")
    
    # Metadata
    icon = models.CharField(max_length=10, default='✨', help_text="Emoji icon for display")
    is_preset = models.BooleanField(default=False, help_text="Whether this is a built-in preset shape")
    is_active = models.BooleanField(default=True)
    
    # Creator (null for preset shapes)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_shapes'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'shapes'
        ordering = ['-is_preset', 'name']
    
    def __str__(self):
        return f"{self.icon} {self.name}"
    
    @property
    def points(self):
        """Get points as Python list."""
        if self.points_json:
            return json.loads(self.points_json)
        return []
    
    @points.setter
    def points(self, value):
        """Set points from Python list."""
        self.points_json = json.dumps(value)


class UserShape(models.Model):
    """A user's custom drawn or AI-generated shape."""
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='custom_shapes'
    )
    shape = models.ForeignKey(
        Shape,
        on_delete=models.CASCADE,
        related_name='user_shapes'
    )
    
    # User's custom name for the shape
    custom_name = models.CharField(max_length=100, blank=True, default='')
    
    # Whether this was AI-generated
    is_ai_generated = models.BooleanField(default=False)
    ai_prompt = models.TextField(blank=True, default='', help_text="The prompt used for AI generation")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'user_shapes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}'s {self.custom_name or self.shape.name}"
