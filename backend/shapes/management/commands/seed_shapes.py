"""
Management command to seed the database with preset shapes.
"""
from django.core.management.base import BaseCommand
from shapes.models import Shape
from shapes.services import ShapeService


class Command(BaseCommand):
    help = 'Seed the database with preset shapes'

    def handle(self, *args, **options):
        presets = ShapeService.get_preset_shapes()
        
        created_count = 0
        updated_count = 0
        
        for preset in presets:
            shape, created = Shape.objects.update_or_create(
                name=preset['name'],
                is_preset=True,
                defaults={
                    'description': preset.get('description', ''),
                    'category': preset.get('category', 'custom'),
                    'icon': preset.get('icon', '✨'),
                    'svg_path': ShapeService.points_to_svg_path(preset['points']),
                    'is_active': True,
                }
            )
            
            # Set points
            shape.points = preset['points']
            shape.save()
            
            if created:
                created_count += 1
                self.stdout.write(f"Created shape: {shape}")
            else:
                updated_count += 1
                self.stdout.write(f"Updated shape: {shape}")
        
        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully seeded {created_count} new shapes, updated {updated_count} existing shapes"
            )
        )
