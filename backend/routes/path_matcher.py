"""
Path matching service for WALK OUT app.
Matches shapes to real road networks using Mapbox API.
"""
import os
import math
import requests
from typing import List, Dict, Tuple, Optional
from django.conf import settings


class PathMatcher:
    """Service for matching shapes to real road paths."""
    
    def __init__(self):
        self.mapbox_token = settings.MAPBOX_ACCESS_TOKEN
        self.base_url = "https://api.mapbox.com"
    
    def match_shape_to_route(
        self,
        shape_points: List[Dict[str, float]],
        center_lat: float,
        center_lng: float,
        target_distance: float,
        road_type: str = 'mixed',
        altitude_preference: str = 'moderate'
    ) -> Dict:
        """
        Match a shape to real road paths.
        
        Args:
            shape_points: Normalized shape points (0-1 range)
            center_lat: Center latitude for the route
            center_lng: Center longitude for the route
            target_distance: Target distance in km
            road_type: Type of roads to prefer
            altitude_preference: Altitude preference
            
        Returns:
            Route data with waypoints and statistics
        """
        # Convert target distance to meters for calculations
        target_meters = target_distance * 1000
        
        # Estimate the size of the shape area based on target distance
        # Assume the shape perimeter is roughly the target distance
        shape_size_meters = target_meters / math.pi  # Rough estimate
        
        # Scale shape points to lat/lng coordinates
        from shapes.services import ShapeService
        
        scaled_points = ShapeService.scale_shape_to_meters(shape_points, shape_size_meters)
        geo_points = ShapeService.meters_to_lat_lng(scaled_points, center_lat, center_lng)
        
        # If no Mapbox token, return simulated route
        if not self.mapbox_token:
            return self._generate_simulated_route(
                geo_points, target_distance, shape_points
            )
        
        try:
            # Get route from Mapbox Directions API
            route_data = self._get_mapbox_route(geo_points, road_type)
            
            if route_data:
                # Calculate match score
                match_score = self._calculate_match_score(
                    route_data['waypoints'],
                    geo_points
                )
                
                return {
                    'waypoints': route_data['waypoints'],
                    'distance': route_data['distance'] / 1000,  # Convert to km
                    'estimated_time': int(route_data['duration'] / 60),  # Convert to minutes
                    'elevation_gain': route_data.get('elevation_gain', 0),
                    'elevation_loss': route_data.get('elevation_loss', 0),
                    'match_score': match_score
                }
            else:
                return self._generate_simulated_route(
                    geo_points, target_distance, shape_points
                )
                
        except Exception as e:
            print(f"Mapbox API error: {e}")
            return self._generate_simulated_route(
                geo_points, target_distance, shape_points
            )
    
    def _get_mapbox_route(
        self,
        geo_points: List[Dict[str, float]],
        road_type: str
    ) -> Optional[Dict]:
        """
        Get a walking route from Mapbox Directions API.
        
        Args:
            geo_points: List of {lat, lng} waypoints
            road_type: Type of roads to prefer
            
        Returns:
            Route data or None if request fails
        """
        # Mapbox accepts max 25 waypoints, so sample if necessary
        if len(geo_points) > 25:
            step = len(geo_points) // 24
            sampled_points = [geo_points[i] for i in range(0, len(geo_points), step)][:25]
        else:
            sampled_points = geo_points
        
        # Build coordinates string (lng,lat format for Mapbox)
        coords = ';'.join([f"{p['lng']},{p['lat']}" for p in sampled_points])
        
        # Build profile based on road_type
        profile = 'mapbox/walking'
        
        url = f"{self.base_url}/directions/v5/{profile}/{coords}"
        
        params = {
            'access_token': self.mapbox_token,
            'geometries': 'geojson',
            'overview': 'full',
            'steps': 'false'
        }
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get('routes') and len(data['routes']) > 0:
                route = data['routes'][0]
                geometry = route.get('geometry', {})
                coordinates = geometry.get('coordinates', [])
                
                # Convert coordinates to our format
                waypoints = [
                    {'lat': coord[1], 'lng': coord[0]}
                    for coord in coordinates
                ]
                
                return {
                    'waypoints': waypoints,
                    'distance': route.get('distance', 0),
                    'duration': route.get('duration', 0)
                }
        
        return None
    
    def _generate_simulated_route(
        self,
        geo_points: List[Dict[str, float]],
        target_distance: float,
        shape_points: List[Dict[str, float]]
    ) -> Dict:
        """
        Generate a simulated route when Mapbox is unavailable.
        This creates a route that follows the shape points directly.
        
        Args:
            geo_points: Target geographic points
            target_distance: Target distance in km
            shape_points: Original shape points for match calculation
            
        Returns:
            Simulated route data
        """
        # Add some randomness to simulate real roads
        import random
        
        waypoints = []
        for i, point in enumerate(geo_points):
            # Add small random offset to simulate road snapping
            offset_lat = random.uniform(-0.0001, 0.0001)
            offset_lng = random.uniform(-0.0001, 0.0001)
            
            waypoints.append({
                'lat': point['lat'] + offset_lat,
                'lng': point['lng'] + offset_lng
            })
        
        # Calculate actual distance
        actual_distance = self.calculate_trajectory_distance(waypoints)
        
        # Estimate time (average walking speed ~5 km/h)
        estimated_time = int((actual_distance / 5) * 60)
        
        # Simulate elevation (random values for demo)
        elevation_gain = random.uniform(10, 50) * target_distance
        elevation_loss = elevation_gain * random.uniform(0.8, 1.2)
        
        # Calculate match score
        match_score = self._calculate_match_score(waypoints, geo_points)
        
        return {
            'waypoints': waypoints,
            'distance': actual_distance,
            'estimated_time': estimated_time,
            'elevation_gain': elevation_gain,
            'elevation_loss': elevation_loss,
            'match_score': match_score
        }
    
    def _calculate_match_score(
        self,
        route_points: List[Dict[str, float]],
        target_points: List[Dict[str, float]]
    ) -> float:
        """
        Calculate how well a route matches the target shape.
        Uses a simplified Frechet distance approximation.
        
        Args:
            route_points: Actual route waypoints
            target_points: Target shape points
            
        Returns:
            Match score from 0-100
        """
        if not route_points or not target_points:
            return 0.0
        
        # Normalize both sets of points for comparison
        route_normalized = self._normalize_geo_points(route_points)
        target_normalized = self._normalize_geo_points(target_points)
        
        # Resample to same number of points
        from shapes.services import ShapeService
        num_samples = 50
        
        route_resampled = ShapeService.resample_points(route_normalized, num_samples)
        target_resampled = ShapeService.resample_points(target_normalized, num_samples)
        
        # Calculate average distance between corresponding points
        total_distance = 0
        for i in range(num_samples):
            dx = route_resampled[i]['x'] - target_resampled[i]['x']
            dy = route_resampled[i]['y'] - target_resampled[i]['y']
            total_distance += math.sqrt(dx * dx + dy * dy)
        
        avg_distance = total_distance / num_samples
        
        # Convert to score (0-100)
        # Perfect match = 0 distance = 100 score
        # Max reasonable distance = 1 = 0 score
        score = max(0, 100 * (1 - avg_distance * 2))
        
        return round(score, 1)
    
    def _normalize_geo_points(
        self,
        points: List[Dict[str, float]]
    ) -> List[Dict[str, float]]:
        """
        Normalize geographic points to 0-1 range.
        
        Args:
            points: List of {lat, lng} points
            
        Returns:
            Normalized list of {x, y} points
        """
        if not points:
            return []
        
        lats = [p['lat'] for p in points]
        lngs = [p['lng'] for p in points]
        
        min_lat, max_lat = min(lats), max(lats)
        min_lng, max_lng = min(lngs), max(lngs)
        
        range_lat = max_lat - min_lat or 1
        range_lng = max_lng - min_lng or 1
        
        scale = max(range_lat, range_lng)
        
        normalized = []
        for p in points:
            normalized.append({
                'x': (p['lng'] - min_lng) / scale,
                'y': (p['lat'] - min_lat) / scale
            })
        
        return normalized
    
    @staticmethod
    def calculate_trajectory_distance(
        points: List[Dict[str, float]]
    ) -> float:
        """
        Calculate total distance of a trajectory in km.
        
        Args:
            points: List of {lat, lng} points
            
        Returns:
            Total distance in km
        """
        if len(points) < 2:
            return 0.0
        
        total = 0.0
        for i in range(len(points) - 1):
            total += PathMatcher._haversine_distance(
                points[i]['lat'], points[i]['lng'],
                points[i + 1]['lat'], points[i + 1]['lng']
            )
        
        return total
    
    @staticmethod
    def _haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """
        Calculate the great-circle distance between two points in km.
        
        Args:
            lat1, lng1: First point coordinates
            lat2, lng2: Second point coordinates
            
        Returns:
            Distance in km
        """
        R = 6371  # Earth's radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = (math.sin(delta_lat / 2) ** 2 + 
             math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lng / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c
    
    @staticmethod
    def calculate_match_score(
        trajectory: List[Dict],
        shape_points: List[Dict[str, float]]
    ) -> float:
        """
        Calculate match score for a completed walk trajectory.
        
        Args:
            trajectory: List of GPS points from the walk
            shape_points: Original shape points
            
        Returns:
            Match score from 0-100
        """
        if not trajectory or not shape_points:
            return 0.0
        
        # Extract lat/lng from trajectory (may have timestamp and other data)
        traj_points = [
            {'lat': p.get('lat', p.get('latitude')), 'lng': p.get('lng', p.get('longitude'))}
            for p in trajectory
            if 'lat' in p or 'latitude' in p
        ]
        
        matcher = PathMatcher()
        
        # Convert shape points to geographic coordinates
        # using the trajectory's bounding box
        if not traj_points:
            return 0.0
        
        center_lat = sum(p['lat'] for p in traj_points) / len(traj_points)
        center_lng = sum(p['lng'] for p in traj_points) / len(traj_points)
        
        # Estimate the size from trajectory
        from shapes.services import ShapeService
        distance = PathMatcher.calculate_trajectory_distance(traj_points)
        shape_size = distance * 1000 / math.pi  # Rough estimate
        
        scaled_shape = ShapeService.scale_shape_to_meters(shape_points, shape_size)
        geo_shape = ShapeService.meters_to_lat_lng(scaled_shape, center_lat, center_lng)
        
        return matcher._calculate_match_score(traj_points, geo_shape)
