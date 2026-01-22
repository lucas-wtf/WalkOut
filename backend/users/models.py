"""
User models for WALK OUT app.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Extended user model for WALK OUT app."""
    
    # Profile fields
    avatar = models.URLField(blank=True, null=True)
    bio = models.TextField(blank=True, default='')
    
    # Preferences
    preferred_distance = models.FloatField(default=2.0, help_text="Preferred walking distance in km")
    preferred_road_type = models.CharField(
        max_length=20,
        choices=[
            ('paved', 'Paved'),
            ('trail', 'Trail'),
            ('mixed', 'Mixed'),
        ],
        default='mixed'
    )
    preferred_altitude = models.CharField(
        max_length=20,
        choices=[
            ('flat', 'Flat'),
            ('moderate', 'Moderate'),
            ('challenging', 'Challenging'),
        ],
        default='moderate'
    )
    
    # Stats
    total_walks = models.IntegerField(default=0)
    total_distance = models.FloatField(default=0.0, help_text="Total distance walked in km")
    
    class Meta:
        db_table = 'users'
    
    def __str__(self):
        return self.username
