"""
Unit tests for Meta Agent

Author's Note:
Testing is how you catch bugs before users do. These tests cover:
1. Function schema generation and validation
2. Flow structure and reachability
3. Edge cases in input parsing
4. Integration between components

Why test? I've seen production agents fail because someone changed
a function name in the flow but forgot to update the function definition.
These tests prevent that.
"""

import pytest
import json
from functions.generator import FunctionGenerator
from flows.builder import FlowBuilder


class TestFunctionGenerator:
    """Test function schema generation."""
    
    def setup_method(self):
        self.gen = FunctionGenerator()
    
    def test_snake_case_conversion(self):
        """Test various name formats convert to snake_case."""
        assert self.gen.to_snake_case("checkAvailability") == "check_availability"
        assert self.gen.to_snake_case("Check Availability") == "check_availability"
        assert self.gen.to_snake_case("check-availability") == "check_availability"
        assert self.gen.to_snake_case("CHECKAVAILABILITY") == "checkavailability"
    
    def test_basic_function_creation(self):
        """Test creating a simple function schema."""
        func = self.gen.create_function(
            name="test_function",
            description="A test function",
            parameters={
                "param1": {
                    "type": "string",
                    "description": "First parameter",
                    "required": True
                }
            }
        )
        
        assert func["name"] == "test_function"
        assert func["description"] == "A test function"
        assert "param1" in func["parameters"]["properties"]
        assert "param1" in func["parameters"]["required"]
    
    def test_optional_parameters(self):
        """Test that optional parameters are not in required list."""
        func = self.gen.create_function(
            name="test_func",
            description="Test",
            parameters={
                "required_param": {
                    "type": "string",
                    "description": "Required",
                    "required": True
                },
                "optional_param": {
                    "type": "string",
                    "description": "Optional",
                    "required": False
                }
            }
        )
        
        assert "required_param" in func["parameters"]["required"]
        assert "optional_param" not in func["parameters"]["required"]
    
    def test_function_validation(self):
        """Test that valid schemas pass validation."""
        valid_schema = {
            "name": "valid_function",
            "description": "A valid function",
            "parameters": {
                "type": "object",
                "properties": {
                    "test_param": {
                        "type": "string",
                        "description": "Test"
                    }
                },
                "required": []
            }
        }
        
        assert self.gen.validate_function_schema(valid_schema) == True
    
    def test_invalid_function_name(self):
        """Test that invalid function names are rejected."""
        invalid_schema = {
            "name": "Invalid-Function-Name!",  # Not snake_case
            "description": "Test",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
        
        with pytest.raises(ValueError, match="must be snake_case"):
            self.gen.validate_function_schema(invalid_schema)
    
    def test_missing_parameter_type(self):
        """Test that parameters without type are rejected."""
        with pytest.raises(ValueError, match="missing 'type' field"):
            self.gen.create_function(
                name="test",
                description="Test",
                parameters={
                    "bad_param": {
                        "description": "Missing type field"
                    }
                }
            )


class TestFlowBuilder:
    """Test conversation flow building."""
    
    def setup_method(self):
        self.builder = FlowBuilder()
    
    def test_message_step_creation(self):
        """Test creating a message step."""
        step = self.builder.create_message_step(
            content="Hello!",
            next_step="step_2"
        )
        
        assert step["type"] == "message"
        assert step["content"] == "Hello!"
        assert step["next_step"] == "step_2"
        assert step["expected_input"] is None
    
    def test_collect_step_creation(self):
        """Test creating a data collection step."""
        step = self.builder.create_collect_step(
            content="What's your name?",
            expected_input="name",
            next_step="step_3"
        )
        
        assert step["type"] == "collect"
        assert step["expected_input"] == "name"
    
    def test_function_call_step_creation(self):
        """Test creating a function call step."""
        step = self.builder.create_function_call_step(
            function_name="check_availability",
            parameters={"date": "{{date}}"},
            next_step="step_4"
        )
        
        assert step["type"] == "function_call"
        assert step["function_name"] == "check_availability"
        assert step["parameters"]["date"] == "{{date}}"
    
    def test_appointment_flow_structure(self):
        """Test that appointment flow has correct structure."""
        flow = self.builder.build_appointment_flow()
        
        # Should have greeting, collect steps, function calls, and end
        assert len(flow) > 5
        assert flow[0]["type"] == "message"  # Greeting
        assert flow[-1]["type"] == "end"  # End step
        
        # Should have function calls
        function_steps = [s for s in flow if s.get("type") == "function_call"]
        assert len(function_steps) >= 2  # At least check + book
    
    def test_flow_validation_unique_ids(self):
        """Test that flow validation catches duplicate IDs."""
        invalid_flow = [
            {"id": "step_1", "type": "message", "content": "Hi", "next_step": "step_2"},
            {"id": "step_1", "type": "message", "content": "Bye", "next_step": "step_end"},  # Duplicate ID
            {"id": "step_end", "type": "end"}
        ]
        
        with pytest.raises(ValueError, match="Duplicate step ID"):
            self.builder.validate_flow(invalid_flow)
    
    def test_flow_validation_missing_next_step(self):
        """Test that non-end steps must have next_step."""
        invalid_flow = [
            {"id": "step_1", "type": "message", "content": "Hi"},  # Missing next_step
            {"id": "step_end", "type": "end"}
        ]
        
        with pytest.raises(ValueError, match="missing 'next_step'"):
            self.builder.validate_flow(invalid_flow)
    
    def test_flow_validation_invalid_reference(self):
        """Test that flow references must exist."""
        invalid_flow = [
            {"id": "step_1", "type": "message", "content": "Hi", "next_step": "step_99"},  # Doesn't exist
            {"id": "step_end", "type": "end"}
        ]
        
        with pytest.raises(ValueError, match="non-existent step"):
            self.builder.validate_flow(invalid_flow)
    
    def test_flow_validation_no_end_step(self):
        """Test that flows must have an end step."""
        invalid_flow = [
            {"id": "step_1", "type": "message", "content": "Hi", "next_step": "step_1"}  # Infinite loop
        ]
        
        with pytest.raises(ValueError, match="must have at least one end step"):
            self.builder.validate_flow(invalid_flow)
    
    def test_flow_validation_unreachable_steps(self):
        """Test that all steps must be reachable."""
        invalid_flow = [
            {"id": "step_1", "type": "message", "content": "Hi", "next_step": "step_end"},
            {"id": "step_orphan", "type": "message", "content": "Unreachable", "next_step": "step_end"},  # Orphan
            {"id": "step_end", "type": "end"}
        ]
        
        with pytest.raises(ValueError, match="unreachable steps"):
            self.builder.validate_flow(invalid_flow)
    
    def test_valid_flow_passes_validation(self):
        """Test that a properly structured flow passes validation."""
        valid_flow = self.builder.build_faq_flow()
        assert self.builder.validate_flow(valid_flow) == True


class TestIntegration:
    """Integration tests combining multiple components."""
    
    def test_generated_agent_has_all_required_fields(self):
        """Test that generated agents have complete structure."""
        from main import MetaAgent
        
        meta = MetaAgent(use_api=False)
        agent = meta._generate_appointment_agent("Create appointment bot")
        
        required_fields = [
            "agent_name", "intent", "persona", "language",
            "voice_settings", "telephony_guards",
            "conversation_flow", "functions", "error_handling",
            "success_criteria"
        ]
        
        for field in required_fields:
            assert field in agent, f"Missing required field: {field}"
    
    def test_function_names_match_flow_references(self):
        """Test that all functions referenced in flow are defined."""
        from main import MetaAgent
        
        meta = MetaAgent(use_api=False)
        agent = meta._generate_appointment_agent("Create appointment bot")
        
        # Get all function names from definitions
        defined_functions = {f["name"] for f in agent["functions"]}
        
        # Get all function names referenced in flow
        referenced_functions = {
            step.get("function_name")
            for step in agent["conversation_flow"]
            if step.get("type") == "function_call"
        }
        
        # All referenced functions must be defined
        assert referenced_functions.issubset(defined_functions), \
            f"Undefined functions: {referenced_functions - defined_functions}"
    
    def test_all_next_steps_exist(self):
        """Test that all next_step references point to valid steps."""
        from main import MetaAgent
        
        meta = MetaAgent(use_api=False)
        agent = meta._generate_faq_agent("Create FAQ bot")
        
        flow = agent["conversation_flow"]
        step_ids = {step["id"] for step in flow}
        
        for step in flow:
            if "next_step" in step:
                assert step["next_step"] in step_ids, \
                    f"Invalid next_step reference: {step['next_step']}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])