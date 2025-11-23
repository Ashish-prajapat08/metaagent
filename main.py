#!/usr/bin/env python3
"""
Meta Agent for CX Bot Creation - Main Entry Point

Author's Note:
I designed this as a CLI tool because production systems need to be 
scriptable and testable. The architecture separates concerns cleanly:
- main.py: User interface and orchestration
- functions/: Function schema generation logic
- flows/: Conversation flow building utilities

Why this matters: When debugging a bad agent output, you want to know
exactly which component failed. Monolithic code makes that impossible.
"""

import os
import sys
import json
import argparse
from typing import Dict, Optional
from dotenv import load_dotenv

# Local imports
from functions.generator import FunctionGenerator
from flows.builder import FlowBuilder

# Load environment variables
load_dotenv()

class MetaAgent:
    """
    Main orchestrator for agent generation.
    
    Design Decision: I chose a class over functions because state management
    (API client, config, etc.) becomes cleaner. In production, this would
    likely be a service with dependency injection.
    """
    
    def __init__(self, use_api: bool = True, model: str = "gpt-4o-mini"):
        self.use_api = use_api
        self.model = model
        self.function_gen = FunctionGenerator()
        self.flow_builder = FlowBuilder()
        
        if use_api:
            try:
                from openai import OpenAI
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    raise ValueError(
                        "OPENAI_API_KEY not found. "
                        "Copy .env.example to .env and add your key."
                    )
                self.client = OpenAI(api_key=api_key)
            except ImportError:
                print("Error: openai package not installed.")
                print("Run: pip install openai")
                sys.exit(1)
    
    def generate_agent(self, user_prompt: str) -> Dict:
        """
        Main generation logic.
        
        Why this flow?
        1. Parse first (understand intent)
        2. Generate locally (fast iteration, no API cost)
        3. Optionally enhance with LLM (better quality)
        
        This hybrid approach gives us speed + quality.
        """
        print(f"\n🤖 Generating agent from prompt: '{user_prompt}'\n")
        
        if self.use_api:
            return self._generate_with_llm(user_prompt)
        else:
            return self._generate_locally(user_prompt)
    
    def _generate_with_llm(self, prompt: str) -> Dict:
        """
        Use OpenAI API to generate agent config.
        
        Design Note: I use temperature=0 for deterministic output.
        In production, you might want temperature=0.3 for slight
        variation while maintaining consistency.
        """
        print("📡 Calling OpenAI API...")
        
        # Load system prompt
        with open("meta_prompt.txt", "r") as f:
            system_prompt = f.read()
        
        content = ""  # Initialize content variable
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0,  # Deterministic output
                max_tokens=2000
            )
            
            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from API")
            
            # Parse JSON (strip markdown if present)
            content = content.strip()
            if content.startswith("```"):
                # Remove markdown code fences
                lines = content.split("\n")
                content = "\n".join(lines[1:-1])
            
            agent_config = json.loads(content)
            print("✅ Agent generated successfully via API\n")
            return agent_config
            
        except json.JSONDecodeError as e:
            print(f"❌ Error: Could not parse LLM output as JSON: {e}")
            if content:
                print(f"Raw output: {content[:200]}...")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Error calling OpenAI API: {e}")
            sys.exit(1)
    
    def _generate_locally(self, prompt: str) -> Dict:
        """
        Local generation using heuristics (no API needed).
        
        Why include this?
        1. Testing without API costs
        2. Fast iteration during development
        3. Fallback if API is down
        
        Trade-off: Less intelligent than LLM, but good enough
        for common patterns (appointment, FAQ, support bots).
        """
        print("🏠 Generating locally (no API)...")
        
        prompt_lower = prompt.lower()
        
        # Detect agent type from keywords
        agent_type = self._detect_agent_type(prompt_lower)
        
        # Generate appropriate config
        if agent_type == "appointment":
            config = self._generate_appointment_agent(prompt)
        elif agent_type == "faq":
            config = self._generate_faq_agent(prompt)
        elif agent_type == "support":
            config = self._generate_support_agent(prompt)
        else:
            config = self._generate_generic_agent(prompt)
        
        print(f"✅ Generated {agent_type} agent locally\n")
        return config
    
    def _detect_agent_type(self, prompt: str) -> str:
        """Simple keyword-based type detection."""
        if any(word in prompt for word in ["appointment", "booking", "reservation", "schedule"]):
            return "appointment"
        elif any(word in prompt for word in ["faq", "question", "help", "support"]):
            return "faq"
        elif any(word in prompt for word in ["ticket", "issue", "problem"]):
            return "support"
        else:
            return "generic"
    
    def _generate_appointment_agent(self, prompt: str) -> Dict:
        """Generate comprehensive appointment booking agent."""
        needs_sms = "sms" in prompt.lower() or "text" in prompt.lower()
        needs_email = "email" in prompt.lower()
        
        # Generate detailed functions
        functions = [
        self.function_gen.create_function(
            name="validate_date",
            description="Validate if the provided date is valid and in the future",
            parameters={
                "date": {"type": "string", "description": "Date to validate in YYYY-MM-DD format"}
            }
        ),
        self.function_gen.create_function(
            name="check_availability",
            description="Check available appointment slots for a specific date",
            parameters={
                "date": {"type": "string", "description": "Date in YYYY-MM-DD format"},
                "service_type": {"type": "string", "description": "Type of service", "required": False}
            }
        ),
        self.function_gen.create_function(
            name="validate_time_slot",
            description="Validate if the selected time slot is still available",
            parameters={
                "date": {"type": "string", "description": "Appointment date"},
                "time": {"type": "string", "description": "Selected time slot"}
            }
        ),
        self.function_gen.create_function(
            name="create_appointment",
            description="Create and confirm the appointment in the system",
            parameters={
                "customer_name": {"type": "string", "description": "Customer's full name"},
                "phone": {"type": "string", "description": "Contact phone number"},
                "date": {"type": "string", "description": "Appointment date"},
                "time": {"type": "string", "description": "Appointment time"},
                "service_type": {"type": "string", "description": "Type of service", "required": False},
                "special_requests": {"type": "string", "description": "Any special requests", "required": False}
            }
        ),
        self.function_gen.create_function(
            name="generate_confirmation_id",
            description="Generate a unique confirmation ID for the appointment",
            parameters={
                "appointment_data": {"type": "object", "description": "Appointment details"}
            }
        )
        ]
        
        if needs_sms:
            functions.append(
                self.function_gen.create_function(
                    name="send_sms_confirmation",
                    description="Send SMS confirmation with appointment details",
                    parameters={
                        "phone": {"type": "string", "description": "Phone number"},
                        "message": {"type": "string", "description": "Confirmation message"},
                        "confirmation_id": {"type": "string", "description": "Appointment confirmation ID"}
                    }
                )
            )
        
        if needs_email:
            functions.append(
                self.function_gen.create_function(
                    name="send_email_confirmation",
                    description="Send email confirmation with appointment details",
                    parameters={
                        "email": {"type": "string", "description": "Email address"},
                        "appointment_details": {"type": "object", "description": "Full appointment information"}
                    }
                )
            )
        
        # Build comprehensive flow (25+ steps)
        flow = self.flow_builder.build_detailed_appointment_flow(
            needs_sms=needs_sms,
            needs_email=needs_email
        )
        
        return {
        "agent_name": "Appointment Booking Assistant",
        "intent": "Help customers book appointments with comprehensive validation and confirmation",
        "persona": "Professional, patient, and thorough - ensures all details are correct before booking",
        "language": "English",
        "voice_settings": {
            "style": "warm",
            "pace": "moderate",
            "pauses_enabled": True
        },
        "telephony_guards": {
            "max_silence_seconds": 5,
            "retry_attempts": 3,
            "timeout_message": "I'm still here to help you book your appointment. Are you there?"
        },
        "conversation_flow": flow,
        "functions": functions,
        "error_handling": {
            "no_input": "I didn't hear anything. Could you please repeat that?",
            "invalid_input": "I didn't quite understand. Could you say that again in a different way?",
            "api_failure": "I'm having trouble connecting to our system. Let me try that again for you."
        },
        "success_criteria": "Appointment successfully booked with confirmation ID provided to customer"
    }

    def _generate_faq_agent(self, prompt: str) -> Dict:
        """Generate FAQ bot configuration."""
        
        functions = [
            self.function_gen.create_function(
                name="search_knowledge_base",
                description="Search the FAQ database for relevant answers",
                parameters={
                    "query": {"type": "string", "description": "User's question or search terms"}
                }
            )
        ]
        
        flow = self.flow_builder.build_faq_flow()
        
        return {
            "agent_name": "FAQ Support Assistant",
            "intent": "Answer frequently asked questions by searching knowledge base",
            "persona": "Helpful and knowledgeable, patient with confused users",
            "language": "English",
            "voice_settings": {
                "style": "neutral",
                "pace": "moderate",
                "pauses_enabled": True
            },
            "telephony_guards": {
                "max_silence_seconds": 5,
                "retry_attempts": 2,
                "timeout_message": "I'm still here if you have more questions."
            },
            "conversation_flow": flow,
            "functions": functions,
            "error_handling": {
                "no_input": "What would you like to know?",
                "invalid_input": "Could you rephrase that question?",
                "api_failure": "I'm having trouble accessing the knowledge base. Please try again."
            },
            "success_criteria": "User's question is answered satisfactorily"
        }
    
    def _generate_support_agent(self, prompt: str) -> Dict:
        """Generate support ticket agent configuration."""
        
        functions = [
            self.function_gen.create_function(
                name="create_support_ticket",
                description="Create a new support ticket in the system",
                parameters={
                    "customer_name": {"type": "string", "description": "Customer's name"},
                    "issue_description": {"type": "string", "description": "Description of the issue"},
                    "priority": {"type": "string", "description": "Priority level: low, medium, high"}
                }
            ),
            self.function_gen.create_function(
                name="check_ticket_status",
                description="Check the status of an existing support ticket",
                parameters={
                    "ticket_id": {"type": "string", "description": "Support ticket ID"}
                }
            )
        ]
        
        flow = self.flow_builder.build_support_flow()
        
        return {
            "agent_name": "Technical Support Assistant",
            "intent": "Help users create and track support tickets for technical issues",
            "persona": "Patient and technical, good at explaining complex concepts simply",
            "language": "English",
            "voice_settings": {
                "style": "calm",
                "pace": "slower",
                "pauses_enabled": True
            },
            "telephony_guards": {
                "max_silence_seconds": 6,
                "retry_attempts": 3,
                "timeout_message": "Take your time describing the issue. I'm here to help."
            },
            "conversation_flow": flow,
            "functions": functions,
            "error_handling": {
                "no_input": "Could you describe the issue you're experiencing?",
                "invalid_input": "I need a bit more detail to help you properly.",
                "api_failure": "I'm having trouble creating the ticket. Let me try once more."
            },
            "success_criteria": "Support ticket created and customer has ticket ID for tracking"
        }
    
    def _generate_generic_agent(self, prompt: str) -> Dict:
        """Fallback for unclear requests."""
        
        return {
            "agent_name": "General Assistant",
            "intent": "Provide general assistance based on user needs",
            "persona": "Friendly and adaptable, ready to help with various tasks",
            "language": "English",
            "voice_settings": {
                "style": "neutral",
                "pace": "moderate",
                "pauses_enabled": True
            },
            "telephony_guards": {
                "max_silence_seconds": 4,
                "retry_attempts": 2,
                "timeout_message": "How can I help you today?"
            },
            "conversation_flow": [
                {
                    "id": "step_greeting",
                    "type": "message",
                    "content": "Hello! How can I assist you today?",
                    "expected_input": "user query",
                    "next_step": "step_end"
                },
                {
                    "id": "step_end",
                    "type": "end"
                }
            ],
            "functions": [],
            "error_handling": {
                "no_input": "I'm here to help. What do you need?",
                "invalid_input": "Could you clarify what you need help with?",
                "api_failure": "I apologize for the confusion. Let's try again."
            },
            "success_criteria": "User receives appropriate assistance"
        }


def main():
    """CLI entry point."""
    
    parser = argparse.ArgumentParser(
        description="Meta Agent: Generate CX phone agents from natural language",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate with API (recommended)
  python main.py --prompt "Create an appointment booking bot"
  
  # Generate locally (no API cost)
  python main.py --prompt "FAQ bot for website" --local
  
  # Specify output file
  python main.py --prompt "Support ticket bot" --output my_agent.json
        """
    )
    
    parser.add_argument(
        "--prompt", "-p",
        type=str,
        required=True,
        help="Natural language description of the agent you want to create"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="generated_agent.json",
        help="Output file path (default: generated_agent.json)"
    )
    
    parser.add_argument(
        "--local",
        action="store_true",
        help="Use local generation instead of API (faster, no cost, but less intelligent)"
    )
    
    parser.add_argument(
        "--model",
        type=str,
        default="gpt-4o-mini",
        help="OpenAI model to use (default: gpt-4o-mini)"
    )
    
    args = parser.parse_args()
    
    # Initialize meta agent
    meta = MetaAgent(use_api=not args.local, model=args.model)
    
    # Generate agent
    try:
        agent_config = meta.generate_agent(args.prompt)
        
        # Save to file
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(agent_config, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Agent configuration saved to: {args.output}")
        print(f"\n📊 Summary:")
        print(f"   Name: {agent_config.get('agent_name')}")
        print(f"   Functions: {len(agent_config.get('functions', []))}")
        print(f"   Flow Steps: {len(agent_config.get('conversation_flow', []))}")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Generation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()