"""
AI service for shape generation and recognition.
Uses OpenAI GPT-4 Vision and DALL-E.
"""
import os
import json
import base64
import math
from typing import Dict, List, Optional
from django.conf import settings


class AIShapeService:
    """Service for AI-powered shape operations."""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of OpenAI client."""
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(api_key=self.api_key)
        return self._client
    
    def generate_shape_from_prompt(self, prompt: str) -> Dict:
        """
        Generate a shape from a text description using GPT-4.
        
        Args:
            prompt: Description of the shape to generate
            
        Returns:
            Shape data including name, points, and SVG path
        """
        if not self.api_key:
            # Return a fallback shape if no API key
            return self._generate_fallback_shape(prompt)
        
        try:
            system_prompt = """You are a shape designer for a walking app. Users describe shapes they want to walk, 
and you generate the path coordinates.

Generate a shape based on the user's description. Return a JSON object with:
- name: A short name for the shape
- description: Brief description
- icon: A single emoji that represents the shape
- points: An array of {x, y} coordinates (normalized 0-1 range) that form the shape outline.
  Use at least 20 points for smooth shapes. The shape should be closed (first and last points should connect).

Return ONLY valid JSON, no other text."""

            response = self.client.chat.completions.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Create a shape: {prompt}"}
                ],
                temperature=0,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            
            # Generate SVG path from points
            if 'points' in result:
                from .services import ShapeService
                result['svg_path'] = ShapeService.points_to_svg_path(result['points'])
            
            return result
            
        except Exception as e:
            print(f"AI shape generation error: {e}")
            return self._generate_fallback_shape(prompt)
    
    def recognize_shape_from_image(self, image_base64: str) -> Dict:
        """
        Recognize and extract shape from a drawn image using GPT-4 Vision.
        
        Args:
            image_base64: Base64 encoded image of the drawn shape
            
        Returns:
            Shape data including recognized name and extracted points
        """
        if not self.api_key:
            return self._generate_fallback_shape("drawn shape")
        
        try:
            system_prompt = """You are a shape recognition system. Analyze the drawn shape in the image and:
1. Identify what the shape represents (heart, star, animal, etc.)
2. Extract the outline as coordinates

Return a JSON object with:
- name: What the shape looks like (e.g., "Heart", "Star", "Cat")
- description: Brief description of the shape
- icon: A single emoji that represents the shape
- points: An array of {x, y} coordinates (normalized 0-1 range) that trace the shape outline.
  Use at least 20 points for smooth shapes.

Return ONLY valid JSON, no other text."""

            response = self.client.chat.completions.create(
                model="gpt-4-vision-preview",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Analyze this drawn shape and extract its outline:"},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0,
                max_tokens=2000
            )
            
            # Parse the response
            content = response.choices[0].message.content
            
            # Try to extract JSON from the response
            try:
                result = json.loads(content)
            except json.JSONDecodeError:
                # Try to find JSON in the response
                import re
                json_match = re.search(r'\{[\s\S]*\}', content)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    return self._generate_fallback_shape("drawn shape")
            
            # Generate SVG path from points
            if 'points' in result:
                from .services import ShapeService
                result['svg_path'] = ShapeService.points_to_svg_path(result['points'])
            
            return result
            
        except Exception as e:
            print(f"AI shape recognition error: {e}")
            return self._generate_fallback_shape("drawn shape")
    
    def _generate_fallback_shape(self, description: str) -> Dict:
        """
        Generate a fallback shape when AI is not available.
        Returns a simple circle or the closest matching preset.
        """
        from .services import ShapeService
        
        description_lower = description.lower()
        
        # Try to match to a preset
        presets = ShapeService.get_preset_shapes()
        
        for preset in presets:
            if preset['name'].lower() in description_lower or description_lower in preset['name'].lower():
                return preset
        
        # Default to a circle
        num_points = 36
        points = []
        for i in range(num_points):
            angle = 2 * math.pi * i / num_points
            points.append({
                'x': 0.5 + 0.4 * math.cos(angle),
                'y': 0.5 + 0.4 * math.sin(angle)
            })
        
        return {
            'name': description.title() if description else 'Circle',
            'description': f'Shape based on: {description}',
            'icon': '⭕',
            'points': points,
            'svg_path': ShapeService.points_to_svg_path(points)
        }
    
    def suggest_shapes_for_location(self, lat: float, lng: float) -> List[Dict]:
        """
        Suggest appropriate shapes based on location context.
        Could use nearby POIs, local culture, or seasonal events.
        
        Args:
            lat: Latitude
            lng: Longitude
            
        Returns:
            List of suggested shape data
        """
        # This could be enhanced with location-based data
        # For now, return preset shapes
        from .services import ShapeService
        return ShapeService.get_preset_shapes()
