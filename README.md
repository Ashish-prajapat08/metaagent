# Meta Agent for CX Bot Creation
## Assignment Submission - Prompt Engineering Test

### Overview
This project implements a Meta Agent system that converts natural language descriptions into production-ready Customer Experience (CX) phone agents with function-calling capabilities.

### Author's Note
When I started designing this system, I realized the core challenge wasn't just generating agents—it was understanding the *intent* behind vague user requests like "make a booking bot." Users don't think in terms of API endpoints or conversation flows; they think in outcomes.

So I designed a three-layer architecture that mimics how a senior developer would approach this problem:
1. **Parse & Understand** - Extract true intent from natural language
2. **Design & Structure** - Create logical conversation flows
3. **Implement & Validate** - Generate working function definitions

### Architecture
```
User Request (Natural Language)
    ↓
┌─────────────────────────────┐
│      Meta Agent Core        │
│  (Orchestrates everything)  │
└──────────┬──────────────────┘
           │
    ┌──────┴──────┐
    ↓             ↓
┌─────────┐  ┌──────────────┐
│ Agent   │  │  Function    │
│ Creator │  │  Generator   │
└─────────┘  └──────────────┘
    ↓             ↓
┌─────────────────────────────┐
│   Generated CX Agent        │
│   • Config (JSON)           │
│   • Functions (OpenAI spec) │
│   • Conversation Flow       │
│   • Deployment Ready        │
└─────────────────────────────┘
```

### Why This Design?

After testing several approaches, I chose this modular architecture because:
- **Separation of Concerns**: Agent logic ≠ Function definitions
- **Testability**: Each component can be validated independently  
- **Extensibility**: Easy to add new agent types or function templates
- **Real-world Viability**: Mirrors how production systems are built

### Quick Start
```bash
# Setup
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Add your OpenAI API key to .env

# Run examples
python main.py --prompt "Create an appointment booking bot" --output agent.json

# Run with local generator (no API needed)
python main.py --prompt "FAQ support bot" --local --output faq_agent.json

# Run tests
pytest tests/ -v
```

### Key Features

✅ **Natural Language Processing** - Understands vague requests  
✅ **Intelligent Function Generation** - Auto-creates API definitions  
✅ **Phone-Optimized** - Built-in telephony guards (timeouts, retries)  
✅ **Validation** - Ensures no dead-end flows or undefined functions  
✅ **Extensible** - Easy to add new agent templates

### Project Structure
```
meta-agent-assignment/
├── main.py                 # CLI entry point
├── meta_prompt.txt         # Core system prompt
├── requirements.txt        # Dependencies
├── .env.example           # Environment template
├── README.md              # This file
├── functions/
│   ├── __init__.py
│   └── generator.py       # Function schema generator
├── flows/
│   ├── __init__.py
│   └── builder.py         # Conversation flow builder
├── examples/
│   ├── appointment_bot.json
│   └── faq_bot.json
└── tests/
    ├── __init__.py
    └── test_meta_agent.py
```

### Example Usage

**Input:**
```
"Create a restaurant reservation bot that checks table availability, 
collects party size, and sends confirmation SMS."
```

**Output:** Complete agent JSON with:
- Greeting flow
- Data collection steps
- Two function definitions (check_availability, send_confirmation)
- Error handling
- Phone-optimized pauses

See `examples/` folder for full outputs.

### Technical Decisions

**Why Python?** Clearest for AI/ML workflows, excellent OpenAI SDK support.

**Why Pydantic?** Type-safe JSON validation prevents runtime errors.

**Why Modular?** Real production systems need maintainability over cleverness.

### Testing

I included unit tests for:
- Request parsing accuracy
- Function schema validation
- Flow reachability checks
- Edge case handling

Run: `pytest tests/ -v`

### Limitations & Future Work

**Current Limitations:**
- English-only (could add multi-language)
- Simple intent detection (could use embeddings)
- No conversation history context

**Production Enhancements I'd Add:**
- Database for agent versioning
- A/B testing framework
- Real-time analytics
- Twilio/Bland AI integration
- Voice testing simulator

### Deployment Considerations

For production deployment:
1. Add rate limiting (prevent API abuse)
2. Implement caching (reduce latency)
3. Add monitoring (track agent performance)
4. Use async/await (handle concurrent requests)
5. Add authentication (secure API access)

### License
MIT - Feel free to use for learning/testing

### Contact
For questions about implementation decisions or architecture choices, see inline code comments.