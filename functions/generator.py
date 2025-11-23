"""
Function Schema Generator

Author's Note:
Function calling is the most critical part of CX agents. If your
function schemas are unclear or have wrong parameter types, the LLM
will fail to call them correctly - leading to broken agents.

I designed this generator to enforce OpenAI's function calling
standard strictly. Every parameter has a type, description, and
required flag. No ambiguity.

Why this matters: I've debugged production agents where function calls
failed because someone used "phoneNumber" instead of "phone_number"
(OpenAI prefers snake_case). Small details like this matter.
"""

import re
from typing import Dict, List, Any, Optional


class FunctionGenerator:
    """
    Generates OpenAI-compatible function schemas.
    
    Design Philosophy:
    - Explicit over implicit (all parameters documented)
    - Validation first (catch errors at generation time)
    - Standard compliance (follows OpenAI spec exactly)
    """
    
    @staticmethod
    def to_snake_case(name: str) -> str:
        """
        Convert any string to snake_case.
        
        Why? OpenAI function names must be snake_case. User input
        might be camelCase, PascalCase, or "space separated".
        """
        # Remove special characters except spaces and underscores
        name = re.sub(r'[^a-zA-Z0-9\s_]', '', name)
        # Replace spaces with underscores
        name = name.replace(' ', '_')
        # Convert camelCase to snake_case
        name = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', name)
        # Lowercase and clean up multiple underscores
        name = name.lower()
        name = re.sub(r'_+', '_', name)
        return name.strip('_')
    
    def create_function(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Dict[str, Any]],
        examples: Optional[List[str]] = None
    ) -> Dict:
        """
        Create a complete function schema.
        
        Args:
            name: Function name (will be converted to snake_case)
            description: Clear explanation of what this function does
            parameters: Dict mapping param names to their specs
                       Each spec should have: type, description, required (optional)
            examples: Optional usage examples for documentation
        
        Returns:
            OpenAI function calling schema
        
        Example:
            create_function(
                name="check availability",
                description="Check if appointment slots are available",
                parameters={
                    "date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format",
                        "required": True
                    },
                    "duration": {
                        "type": "number",
                        "description": "Duration in minutes",
                        "required": False
                    }
                }
            )
        """
        function_name = self.to_snake_case(name)
        
        # Build properties and required list
        properties = {}
        required = []
        
        for param_name, param_spec in parameters.items():
            param_name_clean = self.to_snake_case(param_name)
            
            # Validate parameter spec
            if "type" not in param_spec:
                raise ValueError(f"Parameter '{param_name}' missing 'type' field")
            if "description" not in param_spec:
                raise ValueError(f"Parameter '{param_name}' missing 'description' field")
            
            # Build property schema
            prop = {
                "type": param_spec["type"],
                "description": param_spec["description"]
            }
            
            # Add enum if specified
            if "enum" in param_spec:
                prop["enum"] = param_spec["enum"]
            
            properties[param_name_clean] = prop
            
            # Track required parameters (default to True if not specified)
            if param_spec.get("required", True):
                required.append(param_name_clean)
        
        # Build complete function schema
        schema = {
            "name": function_name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required
            }
        }
        
        # Add examples to description if provided (helps LLM understand usage)
        if examples:
            schema["description"] += f"\n\nExamples: {', '.join(examples)}"
        
        return schema
    
    def create_search_function(self, domain: str = "knowledge base") -> Dict:
        """Quick template for search/lookup functions."""
        return self.create_function(
            name=f"search_{self.to_snake_case(domain)}",
            description=f"Search the {domain} for relevant information",
            parameters={
                "query": {
                    "type": "string",
                    "description": "Search query or question",
                    "required": True
                },
                "limit": {
                    "type": "number",
                    "description": "Maximum number of results to return",
                    "required": False
                }
            }
        )
    
    def create_booking_function(self, resource: str = "appointment") -> Dict:
        """Quick template for booking/reservation functions."""
        return self.create_function(
            name=f"book_{self.to_snake_case(resource)}",
            description=f"Book or reserve a {resource}",
            parameters={
                "customer_name": {
                    "type": "string",
                    "description": "Full name of the customer",
                    "required": True
                },
                "date": {
                    "type": "string",
                    "description": "Date in YYYY-MM-DD format",
                    "required": True
                },
                "time": {
                    "type": "string",
                    "description": "Time in HH:MM format",
                    "required": True
                },
                "contact_phone": {
                    "type": "string",
                    "description": "Contact phone number",
                    "required": False
                }
            }
        )
    
    def validate_function_schema(self, schema: Dict) -> bool:
        """
        Validate that a function schema follows OpenAI standards.
        
        Returns True if valid, raises ValueError if invalid.
        
        Why validate? Better to catch errors during generation than
        at runtime when the LLM tries to call the function.
        """
        # Check required top-level fields
        required_fields = ["name", "description", "parameters"]
        for field in required_fields:
            if field not in schema:
                raise ValueError(f"Function schema missing required field: {field}")
        
        # Validate name format (snake_case, alphanumeric + underscore)
        if not re.match(r'^[a-z][a-z0-9_]*$', schema["name"]):
            raise ValueError(
                f"Function name '{schema['name']}' must be snake_case "
                f"(lowercase letters, numbers, underscores only)"
            )
        
        # Validate parameters structure
        params = schema["parameters"]
        if params.get("type") != "object":
            raise ValueError("Parameters must be of type 'object'")
        
        if "properties" not in params:
            raise ValueError("Parameters must have 'properties' field")
        
        # Validate each property
        for prop_name, prop_spec in params["properties"].items():
            if "type" not in prop_spec:
                raise ValueError(f"Property '{prop_name}' missing 'type' field")
            if "description" not in prop_spec:
                raise ValueError(f"Property '{prop_name}' missing 'description' field")
        
        return True