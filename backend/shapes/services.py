"""
Shape service for WALK OUT app.
Handles shape processing and manipulation.
"""
import math
import json
from typing import List, Dict, Tuple


class ShapeService:
    """Service for shape processing operations."""
    
    @staticmethod
    def normalize_points(points: List[Dict[str, float]]) -> List[Dict[str, float]]:
        """
        Normalize points to 0-1 range.
        
        Args:
            points: List of {x, y} points
            
        Returns:
            Normalized list of {x, y} points
        """
        if not points:
            return []
        
        xs = [p['x'] for p in points]
        ys = [p['y'] for p in points]
        
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        
        range_x = max_x - min_x or 1
        range_y = max_y - min_y or 1
        
        # Use the larger range to maintain aspect ratio
        scale = max(range_x, range_y)
        
        # Center the shape
        offset_x = (scale - range_x) / 2
        offset_y = (scale - range_y) / 2
        
        normalized = []
        for p in points:
            normalized.append({
                'x': (p['x'] - min_x + offset_x) / scale,
                'y': (p['y'] - min_y + offset_y) / scale
            })
        
        return normalized
    
    @staticmethod
    def scale_shape_to_meters(
        points: List[Dict[str, float]], 
        target_size_meters: float
    ) -> List[Dict[str, float]]:
        """
        Scale normalized shape to real-world meters.
        
        Args:
            points: Normalized points (0-1 range)
            target_size_meters: Target size in meters
            
        Returns:
            Scaled points in meters (centered at origin)
        """
        scaled = []
        offset = target_size_meters / 2
        
        for p in points:
            scaled.append({
                'x': p['x'] * target_size_meters - offset,
                'y': p['y'] * target_size_meters - offset
            })
        
        return scaled
    
    @staticmethod
    def meters_to_lat_lng(
        points: List[Dict[str, float]],
        center_lat: float,
        center_lng: float
    ) -> List[Dict[str, float]]:
        """
        Convert points in meters to lat/lng coordinates.
        
        Args:
            points: Points in meters relative to center
            center_lat: Center latitude
            center_lng: Center longitude
            
        Returns:
            List of {lat, lng} points
        """
        # Approximate conversions
        # 1 degree latitude ≈ 111,000 meters
        # 1 degree longitude ≈ 111,000 * cos(latitude) meters
        
        lat_per_meter = 1 / 111000
        lng_per_meter = 1 / (111000 * math.cos(math.radians(center_lat)))
        
        coords = []
        for p in points:
            coords.append({
                'lat': center_lat + p['y'] * lat_per_meter,
                'lng': center_lng + p['x'] * lng_per_meter
            })
        
        return coords
    
    @staticmethod
    def points_to_svg_path(points: List[Dict[str, float]], scale: float = 100) -> str:
        """
        Convert points to SVG path string.
        
        Args:
            points: Normalized points (0-1 range)
            scale: Scale factor for SVG coordinates
            
        Returns:
            SVG path string
        """
        if not points:
            return ''
        
        path_parts = []
        for i, p in enumerate(points):
            x = p['x'] * scale
            y = p['y'] * scale
            
            if i == 0:
                path_parts.append(f"M {x:.2f} {y:.2f}")
            else:
                path_parts.append(f"L {x:.2f} {y:.2f}")
        
        # Close the path
        path_parts.append('Z')
        
        return ' '.join(path_parts)
    
    @staticmethod
    def svg_path_to_points(svg_path: str, num_points: int = 50) -> List[Dict[str, float]]:
        """
        Sample points from an SVG path string.
        This is a simplified implementation for basic path commands.
        
        Args:
            svg_path: SVG path string
            num_points: Number of points to sample
            
        Returns:
            List of {x, y} points
        """
        # This is a simplified implementation
        # A full implementation would parse all SVG path commands
        import re
        
        points = []
        
        # Extract coordinates from M and L commands
        pattern = r'[ML]\s*([\d.]+)\s*([\d.]+)'
        matches = re.findall(pattern, svg_path, re.IGNORECASE)
        
        for match in matches:
            points.append({
                'x': float(match[0]),
                'y': float(match[1])
            })
        
        return ShapeService.normalize_points(points)
    
    @staticmethod
    def resample_points(
        points: List[Dict[str, float]], 
        num_points: int
    ) -> List[Dict[str, float]]:
        """
        Resample points to have a specific number of evenly-spaced points.
        
        Args:
            points: Original points
            num_points: Target number of points
            
        Returns:
            Resampled points
        """
        if len(points) < 2:
            return points
        
        # Calculate total path length
        total_length = 0
        segments = []
        for i in range(len(points) - 1):
            dx = points[i + 1]['x'] - points[i]['x']
            dy = points[i + 1]['y'] - points[i]['y']
            length = math.sqrt(dx * dx + dy * dy)
            segments.append(length)
            total_length += length
        
        if total_length == 0:
            return points[:num_points]
        
        # Resample at even intervals
        step = total_length / (num_points - 1)
        resampled = [points[0].copy()]
        
        current_distance = 0
        current_segment = 0
        segment_progress = 0
        
        for i in range(1, num_points - 1):
            target_distance = i * step
            
            while current_distance + segments[current_segment] - segment_progress < target_distance:
                current_distance += segments[current_segment] - segment_progress
                current_segment += 1
                segment_progress = 0
                
                if current_segment >= len(segments):
                    break
            
            if current_segment >= len(segments):
                resampled.append(points[-1].copy())
                continue
            
            # Interpolate within the current segment
            remaining = target_distance - current_distance
            t = (segment_progress + remaining) / segments[current_segment]
            
            p1 = points[current_segment]
            p2 = points[current_segment + 1]
            
            resampled.append({
                'x': p1['x'] + t * (p2['x'] - p1['x']),
                'y': p1['y'] + t * (p2['y'] - p1['y'])
            })
            
            segment_progress += remaining
            current_distance = target_distance
        
        resampled.append(points[-1].copy())
        
        return resampled
    
    @staticmethod
    def get_preset_shapes() -> List[Dict]:
        """
        Get preset shape definitions.
        
        Returns:
            List of preset shape data
        """
        return [
            {
                'name': 'Heart',
                'category': 'heart',
                'icon': '❤️',
                'description': 'A classic heart shape',
                'points': ShapeService._generate_heart_points()
            },
            {
                'name': 'Star',
                'category': 'star',
                'icon': '⭐',
                'description': 'A five-pointed star',
                'points': ShapeService._generate_star_points()
            },
            {
                'name': 'Rose',
                'category': 'nature',
                'icon': '🌹',
                'description': 'A rose-like spiral pattern',
                'points': ShapeService._generate_rose_points()
            },
            {
                'name': 'Infinity',
                'category': 'symbol',
                'icon': '∞',
                'description': 'The infinity symbol',
                'points': ShapeService._generate_infinity_points()
            },
            {
                'name': 'Cat',
                'category': 'animal',
                'icon': '🐱',
                'description': 'A cute cat silhouette',
                'points': ShapeService._generate_cat_points()
            },
            {
                'name': 'Butterfly',
                'category': 'animal',
                'icon': '🦋',
                'description': 'A beautiful butterfly',
                'points': ShapeService._generate_butterfly_points()
            },
        ]
    
    @staticmethod
    def _generate_heart_points(num_points: int = 50) -> List[Dict[str, float]]:
        """Generate heart shape points using parametric equations."""
        points = []
        for i in range(num_points):
            t = 2 * math.pi * i / num_points
            # Heart parametric equations
            x = 16 * (math.sin(t) ** 3)
            y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            points.append({'x': x, 'y': -y})  # Flip y for screen coordinates
        
        return ShapeService.normalize_points(points)
    
    @staticmethod
    def _generate_star_points(num_points: int = 10) -> List[Dict[str, float]]:
        """Generate 5-pointed star."""
        points = []
        for i in range(num_points):
            angle = math.pi / 2 + i * 2 * math.pi / num_points
            # Alternate between outer and inner radius
            radius = 1 if i % 2 == 0 else 0.4
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            points.append({'x': x, 'y': -y})
        
        return ShapeService.normalize_points(points)
    
    @staticmethod
    def _generate_rose_points(num_points: int = 100) -> List[Dict[str, float]]:
        """Generate rose curve (rhodonea curve)."""
        points = []
        k = 5  # Number of petals (if odd) or 2k petals (if even)
        
        for i in range(num_points):
            t = 2 * math.pi * i / num_points
            r = math.cos(k * t)
            x = r * math.cos(t)
            y = r * math.sin(t)
            points.append({'x': x, 'y': y})
        
        return ShapeService.normalize_points(points)
    
    @staticmethod
    def _generate_infinity_points(num_points: int = 50) -> List[Dict[str, float]]:
        """Generate infinity symbol (lemniscate)."""
        points = []
        for i in range(num_points):
            t = 2 * math.pi * i / num_points
            # Lemniscate of Bernoulli
            denom = 1 + math.sin(t) ** 2
            x = math.cos(t) / denom
            y = math.sin(t) * math.cos(t) / denom
            points.append({'x': x, 'y': y})
        
        return ShapeService.normalize_points(points)
    
    @staticmethod
    def _generate_cat_points() -> List[Dict[str, float]]:
        """Generate simplified cat silhouette."""
        # Simplified cat shape using key points
        points = [
            # Left ear
            {'x': 0.25, 'y': 0.0},
            {'x': 0.15, 'y': 0.15},
            {'x': 0.2, 'y': 0.25},
            # Head top
            {'x': 0.35, 'y': 0.2},
            {'x': 0.5, 'y': 0.15},
            {'x': 0.65, 'y': 0.2},
            # Right ear
            {'x': 0.8, 'y': 0.25},
            {'x': 0.85, 'y': 0.15},
            {'x': 0.75, 'y': 0.0},
            # Right side
            {'x': 0.7, 'y': 0.3},
            {'x': 0.75, 'y': 0.5},
            {'x': 0.8, 'y': 0.7},
            {'x': 0.75, 'y': 0.9},
            # Bottom
            {'x': 0.6, 'y': 0.95},
            {'x': 0.5, 'y': 1.0},
            {'x': 0.4, 'y': 0.95},
            # Left side
            {'x': 0.25, 'y': 0.9},
            {'x': 0.2, 'y': 0.7},
            {'x': 0.25, 'y': 0.5},
            {'x': 0.3, 'y': 0.3},
        ]
        return ShapeService.normalize_points(points)
    
    @staticmethod
    def _generate_butterfly_points(num_points: int = 80) -> List[Dict[str, float]]:
        """Generate butterfly curve."""
        points = []
        for i in range(num_points):
            t = 2 * math.pi * i / num_points
            # Butterfly curve
            exp_term = math.exp(math.cos(t))
            x = math.sin(t) * (exp_term - 2 * math.cos(4 * t) - (math.sin(t / 12) ** 5))
            y = math.cos(t) * (exp_term - 2 * math.cos(4 * t) - (math.sin(t / 12) ** 5))
            points.append({'x': x, 'y': y})
        
        return ShapeService.normalize_points(points)
