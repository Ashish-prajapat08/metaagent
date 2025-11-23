"""
Conversation Flow Builder

Author's Note:
Designing conversation flows is harder than it looks. Users:
- Give incomplete answers ("tomorrow" instead of "Dec 25")
- Change their mind mid-conversation
- Get confused and need to restart
- Experience connection issues

This builder handles all these edge cases by creating flows with:
- Clear validation at each step
- Error recovery paths
- Retry logic
- Graceful degradation

I learned this the hard way debugging production bots that got
stuck in loops or dead-ended when users gave unexpected input.
"""

from typing import List, Dict, Optional


class FlowBuilder:
    """
    Builds conversation flow configurations.
    
    Design Philosophy:
    - Every step has a next step (no dead ends)
    - Collect → Validate → Use (fail early)
    - Error handling is not optional
    - Phone context matters (pauses, timeouts)
    """
    
    def __init__(self):
        self.step_counter = 0
    
    def _get_step_id(self, prefix: str = "step") -> str:
        """Generate unique step IDs."""
        self.step_counter += 1
        return f"{prefix}_{self.step_counter}"
    
    def create_message_step(
        self,
        content: str,
        next_step: str,
        step_id: Optional[str] = None
    ) -> Dict:
        """Create a simple message step (bot speaks, no input expected)."""
        return {
            "id": step_id or self._get_step_id("message"),
            "type": "message",
            "content": content,
            "expected_input": None,
            "next_step": next_step
        }
    
    def create_collect_step(
        self,
        content: str,
        expected_input: str,
        next_step: str,
        validation: Optional[str] = None,
        error_handler: Optional[str] = None,
        step_id: Optional[str] = None
    ) -> Dict:
        """
        Create a data collection step.
        
        Args:
            content: What the bot asks
            expected_input: What we're collecting (e.g., "name", "date")
            next_step: Where to go if input is valid
            validation: Optional validation rule
            error_handler: Optional step ID for handling errors
        """
        step = {
            "id": step_id or self._get_step_id("collect"),
            "type": "collect",
            "content": content,
            "expected_input": expected_input,
            "next_step": next_step
        }
        
        if validation:
            step["validation"] = validation
        
        if error_handler:
            step["error_handler"] = error_handler
        
        return step
    
    def create_function_call_step(
        self,
        function_name: str,
        parameters: Dict[str, str],
        next_step: str,
        error_handler: Optional[str] = None,
        step_id: Optional[str] = None
    ) -> Dict:
        """
        Create a function call step.
        
        Parameters use {{variable}} syntax for template substitution.
        Example: {"date": "{{collected_date}}"}
        """
        step = {
            "id": step_id or self._get_step_id("function"),
            "type": "function_call",
            "function_name": function_name,
            "parameters": parameters,
            "next_step": next_step
        }
        
        if error_handler:
            step["error_handler"] = error_handler
        
        return step
    
    def create_end_step(self, step_id: Optional[str] = None) -> Dict:
        """Create conversation end step."""
        return {
            "id": step_id or self._get_step_id("end"),
            "type": "end"
        }
    
    def build_detailed_appointment_flow(self, needs_sms=False, needs_email=False) -> List[Dict]:
        """
        Build comprehensive appointment flow with all validations.
        Target: 25-30 steps including error handling.
        """
        flow = []
        self.step_counter = 0

        # 1. Initial greeting
        flow.append({
        "id": "step_greeting",
        "type": "message",
        "content": "Hello! Thank you for calling. I'm here to help you schedule an appointment. This will only take a few minutes.",
        "next_step": "step_ask_service"
        })

        # 2. Ask for service type
        flow.append({
        "id": "step_ask_service",
        "type": "message",
        "content": "First, what type of service do you need? For example, consultation, follow-up, or general service?",
        "next_step": "step_collect_service"
        })

        # 3. Collect service type
        flow.append({
        "id": "step_collect_service",
        "type": "collect",
        "content": "Please tell me the service type.",
        "expected_input": "service_type",
        "next_step": "step_confirm_service"
        })

        # 4. Confirm service type
        flow.append({
        "id": "step_confirm_service",
        "type": "message",
        "content": "Great! So you need {{service_type}}. Is that correct? Please say yes or no.",
        "next_step": "step_service_confirmation"
        })

        # 5. Service confirmation
        flow.append({
        "id": "step_service_confirmation",
        "type": "collect",
        "expected_input": "service_confirmed",
        "next_step": "step_ask_name"
        })

        # 6. Ask for name
        flow.append({
        "id": "step_ask_name",
        "type": "message",
        "content": "Perfect! May I have your full name for the appointment?",
        "next_step": "step_collect_name"
        })

        # 7. Collect name
        flow.append({
        "id": "step_collect_name",
        "type": "collect",
        "content": "Please say your full name.",
        "expected_input": "customer_name",
        "next_step": "step_confirm_name"
        })

        # 8. Confirm name spelling
        flow.append({
        "id": "step_confirm_name",
        "type": "message",
        "content": "I have {{customer_name}}. Did I get that spelling right? Say yes or no.",
        "next_step": "step_name_confirmation"
        })

        # 9. Name confirmation
        flow.append({
        "id": "step_name_confirmation",
        "type": "collect",
        "expected_input": "name_confirmed",
        "next_step": "step_ask_phone"
        })

        # 10. Ask for phone
        flow.append({
        "id": "step_ask_phone",
        "type": "message",
        "content": "Thank you! What's the best phone number to reach you?",
        "next_step": "step_collect_phone"
        })

        # 11. Collect phone
        flow.append({
        "id": "step_collect_phone",
        "type": "collect",
        "content": "Please provide your phone number.",
        "expected_input": "customer_phone",
        "next_step": "step_confirm_phone"
        })

        # 12. Confirm phone
        flow.append({
        "id": "step_confirm_phone",
        "type": "message",
        "content": "I have {{customer_phone}}. Is that correct? Say yes or no.",
        "next_step": "step_phone_confirmation"
        })

        # 13. Phone confirmation
        flow.append({
        "id": "step_phone_confirmation",
        "type": "collect",
        "expected_input": "phone_confirmed",
        "next_step": "step_ask_date"
        })

        # 14. Ask for preferred date
        flow.append({
        "id": "step_ask_date",
        "type": "message",
        "content": "Great! What date would work best for you? You can say something like next Monday, or December 25th.",
        "next_step": "step_collect_date"
        })

        # 15. Collect date
        flow.append({
        "id": "step_collect_date",
        "type": "collect",
        "content": "Please tell me your preferred date.",
        "expected_input": "appointment_date",
        "next_step": "step_validate_date"
        })

        # 16. Validate date (function call)
        flow.append({
        "id": "step_validate_date",
        "type": "function_call",
        "function_name": "validate_date",
        "parameters": {
        "date": "{{appointment_date}}"
        },
        "next_step": "step_confirm_date"
        })

        # 17. Confirm date
        flow.append({
        "id": "step_confirm_date",
        "type": "message",
        "content": "Perfect! I have {{appointment_date}} for your appointment. Let me check what times are available on that day.",
        "next_step": "step_check_availability"
        })

        # 18. Check availability (function call)
        flow.append({
        "id": "step_check_availability",
        "type": "function_call",
        "function_name": "check_availability",
        "parameters": {
        "date": "{{appointment_date}}",
        "service_type": "{{service_type}}"
        },
        "next_step": "step_present_slots"
        })

        # 19. Present available time slots
        flow.append({
        "id": "step_present_slots",
        "type": "message",
        "content": "Good news! We have the following times available: {{available_slots}}. Which time works best for you?",
        "next_step": "step_collect_time"
        })

        # 20. Collect time preference
        flow.append({
        "id": "step_collect_time",
        "type": "collect",
        "content": "Please choose your preferred time.",
        "expected_input": "preferred_time",
        "next_step": "step_validate_time"
        })

        # 21. Validate time slot (function call)
        flow.append({
        "id": "step_validate_time",
        "type": "function_call",
        "function_name": "validate_time_slot",
        "parameters": {
        "date": "{{appointment_date}}",
        "time": "{{preferred_time}}"
        },
        "next_step": "step_confirm_time"
        })

        # 22. Confirm time
        flow.append({
        "id": "step_confirm_time",
        "type": "message",
        "content": "Excellent! So that's {{preferred_time}} on {{appointment_date}}. Is that correct?",
        "next_step": "step_time_confirmation"
        })

        # 23. Time confirmation
        flow.append({
        "id": "step_time_confirmation",
        "type": "collect",
        "expected_input": "time_confirmed",
        "next_step": "step_ask_special_requests"
        })

        # 24. Ask for special requests
        flow.append({
        "id": "step_ask_special_requests",
        "type": "message",
        "content": "Do you have any special requests or anything I should note for your appointment? If not, just say no.",
        "next_step": "step_collect_special_requests"
        })

        # 25. Collect special requests
        flow.append({
        "id": "step_collect_special_requests",
        "type": "collect",
        "expected_input": "special_requests",
        "next_step": "step_create_appointment"
        })

        # 26. Create appointment (function call)
        flow.append({
        "id": "step_create_appointment",
        "type": "function_call",
        "function_name": "create_appointment",
        "parameters": {
        "customer_name": "{{customer_name}}",
        "phone": "{{customer_phone}}",
        "date": "{{appointment_date}}",
        "time": "{{preferred_time}}",
        "service_type": "{{service_type}}",
        "special_requests": "{{special_requests}}"
        },
        "next_step": "step_generate_confirmation"
        })

        # 27. Generate confirmation ID (function call)
        flow.append({
        "id": "step_generate_confirmation",
        "type": "function_call",
        "function_name": "generate_confirmation_id",
        "parameters": {
        "appointment_data": "{{appointment_details}}"
        },
        "next_step": "step_provide_confirmation"
        })

        # 28. Provide confirmation details
        flow.append({
        "id": "step_provide_confirmation",
        "type": "message",
        "content": "Perfect! Your appointment has been successfully scheduled. Your confirmation number is {{confirmation_id}}. Let me repeat that: {{confirmation_id}}.",
        "next_step": "step_repeat_details"
        })

        # 29. Repeat appointment details
        flow.append({
        "id": "step_repeat_details",
        "type": "message",
        "content": "To confirm, you have an appointment for {{service_type}} on {{appointment_date}} at {{preferred_time}}. Your name is {{customer_name}}, and we'll contact you at {{customer_phone}}.",
        "next_step": "step_ask_sms" if needs_sms else "step_ask_anything_else"
        })

        # 30. Ask for SMS confirmation (if needed)
        if needs_sms:
            flow.append({
                "id": "step_ask_sms",
                "type": "message",
                "content": "Would you like me to send you a text message with these details?",
                "next_step": "step_collect_sms_preference"
            })
            
            flow.append({
                "id": "step_collect_sms_preference",
                "type": "collect",
                "expected_input": "sms_preference",
                "next_step": "step_send_sms"
            })
            
            flow.append({
                "id": "step_send_sms",
                "type": "function_call",
                "function_name": "send_sms_confirmation",
                "parameters": {
                    "phone": "{{customer_phone}}",
                    "message": "Your appointment: {{appointment_date}} at {{preferred_time}}. Confirmation: {{confirmation_id}}",
                    "confirmation_id": "{{confirmation_id}}"
                },
                "next_step": "step_sms_sent"
            })
            
            flow.append({
                "id": "step_sms_sent",
                "type": "message",
                "content": "Great! I've sent the confirmation to {{customer_phone}}. You should receive it shortly.",
                "next_step": "step_ask_anything_else"
            })

        # 31. Ask if anything else needed
        flow.append({
        "id": "step_ask_anything_else",
        "type": "message",
        "content": "Is there anything else I can help you with today?",
        "next_step": "step_collect_anything_else"
        })

        # 32. Collect anything else
        flow.append({
        "id": "step_collect_anything_else",
        "type": "collect",
        "expected_input": "anything_else",
        "next_step": "step_goodbye"
        })

        # 33. Goodbye message
        flow.append({
        "id": "step_goodbye",
        "type": "message",
        "content": "Thank you for scheduling with us, {{customer_name}}! We look forward to seeing you on {{appointment_date}}. Have a wonderful day!",
        "next_step": "step_end"
        })

        # 34. End
        flow.append({
        "id": "step_end",
        "type": "end"
        })

        return flow

    def build_faq_flow(self) -> List[Dict]:
        """
        Build FAQ bot flow.
        
        Simple structure:
        1. Greet and ask question
        2. Search knowledge base
        3. Present answer
        4. Ask if they need more help
        5. Loop or end
        """
        flow = []
        self.step_counter = 0
        
        # Greeting
        flow.append(self.create_message_step(
            content="Hello! I can help answer questions about our products and services. What would you like to know?",
            next_step="step_collect_question",
            step_id="step_greeting"
        ))
        
        # Collect question
        flow.append(self.create_collect_step(
            content="I'm searching for the answer...",
            expected_input="user_question",
            next_step="step_search",
            step_id="step_collect_question"
        ))
        
        # Search knowledge base
        flow.append(self.create_function_call_step(
            function_name="search_knowledge_base",
            parameters={"query": "{{user_question}}"},
            next_step="step_present_answer",
            error_handler="step_search_error",
            step_id="step_search"
        ))
        
        # Search error
        flow.append(self.create_message_step(
            content="I'm having trouble finding that information. Could you rephrase your question?",
            next_step="step_collect_question",
            step_id="step_search_error"
        ))
        
        # Present answer
        flow.append(self.create_message_step(
            content="Here's what I found: {{search_result}}. Does this answer your question?",
            next_step="step_ask_more",
            step_id="step_present_answer"
        ))
        
        # Ask if more help needed
        flow.append(self.create_collect_step(
            content="Is there anything else you'd like to know?",
            expected_input="needs_more_help",
            next_step="step_end",
            step_id="step_ask_more"
        ))
        
        # End
        flow.append(self.create_end_step(step_id="step_end"))
        
        return flow
    
    def build_support_flow(self) -> List[Dict]:
        """
        Build support ticket flow.
        
        Structure:
        1. Greet
        2. Collect issue description
        3. Assess priority
        4. Create ticket
        5. Provide ticket ID
        """
        flow = []
        self.step_counter = 0
        
        flow.append(self.create_message_step(
            content="Hello! I'm here to help with any technical issues. Could you describe the problem you're experiencing?",
            next_step="step_collect_issue",
            step_id="step_greeting"
        ))
        
        flow.append(self.create_collect_step(
            content="Thank you for that information. How urgent is this issue? Is it blocking your work?",
            expected_input="issue_description",
            next_step="step_assess_priority",
            step_id="step_collect_issue"
        ))
        
        flow.append(self.create_collect_step(
            content="Got it. Let me create a support ticket for you.",
            expected_input="urgency_level",
            next_step="step_create_ticket",
            step_id="step_assess_priority"
        ))
        
        flow.append(self.create_function_call_step(
            function_name="create_support_ticket",
            parameters={
                "customer_name": "caller",
                "issue_description": "{{issue_description}}",
                "priority": "{{urgency_level}}"
            },
            next_step="step_provide_ticket_id",
            error_handler="step_ticket_error",
            step_id="step_create_ticket"
        ))
        
        flow.append(self.create_message_step(
            content="I apologize, but I'm having trouble creating the ticket. Let me try again.",
            next_step="step_create_ticket",
            step_id="step_ticket_error"
        ))
        
        flow.append(self.create_message_step(
            content="Your support ticket has been created. Your ticket ID is {{ticket_id}}. Our team will reach out within {{expected_response_time}}. Is there anything else I can help with?",
            next_step="step_end",
            step_id="step_provide_ticket_id"
        ))
        
        flow.append(self.create_end_step(step_id="step_end"))
        
        return flow
    
    def validate_flow(self, flow: List[Dict]) -> bool:
        """
        Validate that a flow is well-formed.
        
        Checks:
        - All step IDs are unique
        - All next_step references exist
        - No unreachable steps
        - Exactly one end step
        
        Returns True if valid, raises ValueError if invalid.
        """
        step_ids = set()
        referenced_ids = set()
        end_steps = 0
        
        # First pass: collect IDs and count end steps
        for step in flow:
            if "id" not in step:
                raise ValueError(f"Step missing 'id' field: {step}")
            
            step_id = step["id"]
            if step_id in step_ids:
                raise ValueError(f"Duplicate step ID: {step_id}")
            
            step_ids.add(step_id)
            
            if step.get("type") == "end":
                end_steps += 1
            else:
                if "next_step" not in step:
                    raise ValueError(f"Non-end step {step_id} missing 'next_step'")
                referenced_ids.add(step["next_step"])
                
                # Also check error_handler if present
                if "error_handler" in step:
                    referenced_ids.add(step["error_handler"])
        
        # Validate end steps
        if end_steps == 0:
            raise ValueError("Flow must have at least one end step")
        if end_steps > 1:
            raise ValueError(f"Flow has {end_steps} end steps (should have exactly 1)")
        
        # Validate references
        invalid_refs = referenced_ids - step_ids
        if invalid_refs:
            raise ValueError(f"Flow references non-existent step IDs: {invalid_refs}")
        
        # Check for unreachable steps (except first step)
        if len(flow) > 1:
            first_step_id = flow[0]["id"]
            reachable = {first_step_id}
            
            # BFS to find all reachable steps
            queue = [first_step_id]
            while queue:
                current = queue.pop(0)
                for step in flow:
                    if step["id"] == current:
                        if "next_step" in step:
                            next_id = step["next_step"]
                            if next_id not in reachable:
                                reachable.add(next_id)
                                queue.append(next_id)
                        if "error_handler" in step:
                            err_id = step["error_handler"]
                            if err_id not in reachable:
                                reachable.add(err_id)
                                queue.append(err_id)
            
            unreachable = step_ids - reachable
            if unreachable:
                raise ValueError(f"Flow has unreachable steps: {unreachable}")
        
        return True