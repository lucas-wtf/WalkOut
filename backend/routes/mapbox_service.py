"""
Mapbox service wrapper for WALK OUT app.
"""
import requests
from typing import Dict, List, Optional, Tuple
from django.conf import settings


class MapboxService:
    """Service for interacting with Mapbox APIs."""
    
    def __init__(self):
        self.token = settings.MAPBOX_ACCESS_TOKEN
        self.base_url = "https://api.mapbox.com"
    
    def geocode(self, query: str, proximity: Optional[Tuple[float, float]] = None) -> List[Dict]:
        """
        Search for a location by name.
        
        Args:
            query: Search query (address, place name, etc.)
            proximity: Optional (lng, lat) to bias results
            
        Returns:
            List of matching places with coordinates
        """
        if not self.token:
            return []
        
        url = f"{self.base_url}/geocoding/v5/mapbox.places/{query}.json"
        
        params = {
            'access_token': self.token,
            'limit': 5
        }
        
        if proximity:
            params['proximity'] = f"{proximity[0]},{proximity[1]}"
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                features = data.get('features', [])
                
                return [
                    {
                        'name': f.get('place_name', ''),
                        'lat': f['center'][1],
                        'lng': f['center'][0],
                        'type': f.get('place_type', ['unknown'])[0]
                    }
                    for f in features
                ]
        except Exception as e:
            print(f"Geocoding error: {e}")
        
        return []
    
    def reverse_geocode(self, lat: float, lng: float) -> Optional[Dict]:
        """
        Get address/place name for coordinates.
        
        Args:
            lat: Latitude
            lng: Longitude
            
        Returns:
            Place information or None
        """
        if not self.token:
            return None
        
        url = f"{self.base_url}/geocoding/v5/mapbox.places/{lng},{lat}.json"
        
        params = {
            'access_token': self.token,
            'limit': 1
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                features = data.get('features', [])
                
                if features:
                    f = features[0]
                    return {
                        'name': f.get('place_name', ''),
                        'lat': lat,
                        'lng': lng,
                        'type': f.get('place_type', ['unknown'])[0]
                    }
        except Exception as e:
            print(f"Reverse geocoding error: {e}")
        
        return None
    
    def get_directions(
        self,
        waypoints: List[Tuple[float, float]],
        profile: str = 'walking'
    ) -> Optional[Dict]:
        """
        Get walking directions between waypoints.
        
        Args:
            waypoints: List of (lng, lat) tuples
            profile: Routing profile (walking, cycling, driving)
            
        Returns:
            Route data including geometry, distance, and duration
        """
        if not self.token or len(waypoints) < 2:
            return None
        
        # Mapbox limit is 25 waypoints
        if len(waypoints) > 25:
            step = len(waypoints) // 24
            waypoints = [waypoints[i] for i in range(0, len(waypoints), step)][:25]
        
        coords = ';'.join([f"{wp[0]},{wp[1]}" for wp in waypoints])
        
        url = f"{self.base_url}/directions/v5/mapbox/{profile}/{coords}"
        
        params = {
            'access_token': self.token,
            'geometries': 'geojson',
            'overview': 'full',
            'steps': 'true',
            'voice_instructions': 'true',
            'banner_instructions': 'true'
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get('routes') and len(data['routes']) > 0:
                    route = data['routes'][0]
                    
                    # Extract coordinates from geometry
                    geometry = route.get('geometry', {})
                    coordinates = geometry.get('coordinates', [])
                    
                    # Extract turn-by-turn steps
                    steps = []
                    for leg in route.get('legs', []):
                        for step in leg.get('steps', []):
                            steps.append({
                                'instruction': step.get('maneuver', {}).get('instruction', ''),
                                'distance': step.get('distance', 0),
                                'duration': step.get('duration', 0),
                                'type': step.get('maneuver', {}).get('type', ''),
                                'modifier': step.get('maneuver', {}).get('modifier', '')
                            })
                    
                    return {
                        'coordinates': [
                            {'lat': c[1], 'lng': c[0]}
                            for c in coordinates
                        ],
                        'distance': route.get('distance', 0),
                        'duration': route.get('duration', 0),
                        'steps': steps
                    }
        except Exception as e:
            print(f"Directions error: {e}")
        
        return None
    
    def get_static_map_url(
        self,
        center: Tuple[float, float],
        zoom: int = 14,
        width: int = 600,
        height: int = 400,
        markers: Optional[List[Tuple[float, float]]] = None,
        path: Optional[List[Tuple[float, float]]] = None
    ) -> str:
        """
        Generate a static map URL.
        
        Args:
            center: (lng, lat) center point
            zoom: Zoom level (0-22)
            width: Image width in pixels
            height: Image height in pixels
            markers: Optional list of (lng, lat) marker positions
            path: Optional list of (lng, lat) path coordinates
            
        Returns:
            URL for the static map image
        """
        if not self.token:
            return ""
        
        # Build overlay string
        overlays = []
        
        if markers:
            for marker in markers[:10]:  # Limit markers
                overlays.append(f"pin-s+ff0000({marker[0]},{marker[1]})")
        
        if path and len(path) >= 2:
            # Encode path as polyline
            path_coords = ','.join([f"{p[0]},{p[1]}" for p in path[:100]])
            overlays.append(f"path-5+3b82f6-0.7({path_coords})")
        
        overlay_str = ','.join(overlays) if overlays else 'auto'
        
        url = (
            f"{self.base_url}/styles/v1/mapbox/outdoors-v12/static/"
            f"{overlay_str}/{center[0]},{center[1]},{zoom},0/{width}x{height}"
            f"?access_token={self.token}"
        )
        
        return url
    
    def search_pois(
        self,
        lat: float,
        lng: float,
        category: str = 'park',
        radius: int = 1000
    ) -> List[Dict]:
        """
        Search for points of interest near a location.
        
        Args:
            lat: Center latitude
            lng: Center longitude
            category: POI category (park, cafe, restaurant, etc.)
            radius: Search radius in meters
            
        Returns:
            List of POIs with name, coordinates, and category
        """
        if not self.token:
            return []
        
        # Use Mapbox Search API (Geocoding with categories)
        url = f"{self.base_url}/geocoding/v5/mapbox.places/{category}.json"
        
        params = {
            'access_token': self.token,
            'proximity': f"{lng},{lat}",
            'limit': 10,
            'types': 'poi'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                features = data.get('features', [])
                
                pois = []
                for f in features:
                    poi_lat = f['center'][1]
                    poi_lng = f['center'][0]
                    
                    # Calculate rough distance
                    from routes.path_matcher import PathMatcher
                    distance = PathMatcher._haversine_distance(lat, lng, poi_lat, poi_lng) * 1000
                    
                    if distance <= radius:
                        pois.append({
                            'name': f.get('text', ''),
                            'address': f.get('place_name', ''),
                            'lat': poi_lat,
                            'lng': poi_lng,
                            'category': category,
                            'distance': int(distance)
                        })
                
                return pois
        except Exception as e:
            print(f"POI search error: {e}")
        
        return []
