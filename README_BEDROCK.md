# AWS Bedrock Integration for Credit Analysis

## Overview
Complete AWS Bedrock integration using Claude Sonnet 4 for Ford Motor Company credit risk analysis.

## Setup Complete ✅

### 1. Configuration
- **Region**: `us-east-2`
- **Model**: `global.anthropic.claude-sonnet-4-20250514-v1:0`
- **Configuration files updated**: `.env` and `config/settings.py`

### 2. Modules Created
```
modules/llm/
├── __init__.py
├── bedrock_client.py     # Bedrock API wrapper with retry logic
└── credit_analyst.py     # Credit analysis using Ford data
```

### 3. Test Scripts
- `test_bedrock_analysis.py` - Interactive testing interface
- `example_bedrock_usage.py` - Simple usage examples

## Usage

### Interactive Testing
```bash
python test_bedrock_analysis.py
```

**Menu Options:**
1. Test Bedrock Connection
2. Run Default Credit Analysis  
3. Custom Prompt Analysis
4. Focus Area Analysis (EV, debt, competition, etc.)
5. Display Analysis Results
6. Exit

### Simple Examples
```bash
python example_bedrock_usage.py
```

### Programmatic Usage
```python
from modules.llm.credit_analyst import CreditAnalyst

# Initialize
analyst = CreditAnalyst()

# Analyze Ford with custom prompt
result = analyst.analyze_ford_credit(
    llm_data_path="outputs/FORD_MOTOR_CO_F/llm_input.json",
    custom_prompt="Focus on EV transition risks",
    focus_area="ev_transition"
)

# Access results
print(result['downgrade_probability'])
print(result['recommendation'])
print(result['key_risks'])
```

## Data Package
The system uses Ford's complete financial data package:
- **Size**: 870KB (868,095 characters)
- **Contents**: 
  - BBB- Fitch rating with Stable outlook
  - 9 SEC documents (10-K, 10-Q, 8-K filings)
  - 11 recent news articles
  - Complete financial analysis prompt

## Sample Analysis Output
```
📊 Token Usage: ~9,000 tokens per comprehensive analysis
📈 Downgrade Probability: Specific percentage with confidence level
💡 Recommendation: Maintain Watch/Increase Monitoring/Stable Outlook
⚠️ Key Risks: Top 5 prioritized risk factors
✅ Positive Factors: Supporting current rating stability
```

## Features
- **Comprehensive Analysis**: Uses all Ford data (rating, documents, news)
- **Custom Prompts**: Inject specific analysis questions
- **Focus Areas**: Target specific risk categories
- **Structured Output**: Parsed results with probability assessments
- **Token Tracking**: Monitor API usage costs
- **Retry Logic**: Handles rate limits automatically
- **Error Handling**: Robust error management

## Test Results ✅
- ✅ Bedrock connection: WORKING
- ✅ Model access: `global.anthropic.claude-sonnet-4-20250514-v1:0`
- ✅ Ford data loading: 870KB package
- ✅ Analysis generation: ~9K tokens per analysis
- ✅ Structured parsing: Risk factors, probabilities, recommendations
- ✅ Interactive interface: Full menu system

## Next Steps
1. Run `python test_bedrock_analysis.py` for interactive testing
2. Try different custom prompts to refine analysis
3. Test focus areas (EV transition, debt levels, competition)
4. Integrate with your existing credit risk workflows

## AWS Credentials
Ensure your environment has appropriate AWS credentials configured for Bedrock access in the `us-east-2` region.