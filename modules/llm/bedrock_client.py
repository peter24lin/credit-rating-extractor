"""
AWS Bedrock Client for Claude Sonnet 4
Handles communication with Bedrock Runtime API
"""

import boto3
import json
import time
from typing import Dict, Any, List, Optional
from botocore.exceptions import ClientError
import sys
from pathlib import Path

# Add modules to path
sys.path.append(str(Path(__file__).parent.parent.parent))
from config.settings import AWS_REGION, BEDROCK_MODEL_ID


class BedrockClient:
    """AWS Bedrock Runtime client for LLM interactions"""
    
    def __init__(self, region: str = None, model_id: str = None):
        self.region = region or AWS_REGION
        self.model_id = model_id or BEDROCK_MODEL_ID
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Bedrock Runtime client"""
        try:
            self.client = boto3.client(
                'bedrock-runtime',
                region_name=self.region
            )
            print(f"✓ Bedrock client initialized for region: {self.region}")
        except Exception as e:
            print(f"❌ Failed to initialize Bedrock client: {e}")
            raise
    
    def converse(self, messages: List[Dict[str, Any]], 
                 system_prompt: str = None,
                 max_tokens: int = 4000,
                 temperature: float = 0.1) -> Dict[str, Any]:
        """
        Use Bedrock Converse API for chat completion
        
        Args:
            messages: List of message objects with 'role' and 'content'
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            
        Returns:
            Response from Bedrock Converse API
        """
        try:
            # Prepare request
            request_params = {
                'modelId': self.model_id,
                'messages': messages,
                'inferenceConfig': {
                    'maxTokens': max_tokens,
                    'temperature': temperature
                }
            }
            
            # Add system prompt if provided
            if system_prompt:
                request_params['system'] = [{'text': system_prompt}]
            
            print(f"🔄 Sending request to {self.model_id}")
            print(f"📊 Request size: {len(str(request_params))} characters")
            
            # Make API call with retry logic
            response = self._call_with_retry(request_params)
            
            print(f"✅ Received response from Bedrock")
            return response
            
        except Exception as e:
            print(f"❌ Bedrock converse error: {e}")
            raise
    
    def _call_with_retry(self, request_params: Dict[str, Any], max_retries: int = 3) -> Dict[str, Any]:
        """Make API call with retry logic for rate limits"""
        for attempt in range(max_retries):
            try:
                response = self.client.converse(**request_params)
                return response
                
            except ClientError as e:
                error_code = e.response['Error']['Code']
                
                if error_code == 'ThrottlingException' and attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    print(f"⚠️ Rate limited, retrying in {wait_time}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                else:
                    raise
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"⚠️ API error, retrying in {wait_time}s: {e}")
                    time.sleep(wait_time)
                else:
                    raise
    
    def extract_text_response(self, response: Dict[str, Any]) -> str:
        """Extract text content from Bedrock response"""
        try:
            output = response.get('output', {})
            message = output.get('message', {})
            content = message.get('content', [])
            
            if content and len(content) > 0:
                return content[0].get('text', '')
            
            return ""
            
        except Exception as e:
            print(f"❌ Error extracting text from response: {e}")
            return ""
    
    def get_usage_info(self, response: Dict[str, Any]) -> Dict[str, int]:
        """Extract token usage information from response"""
        try:
            usage = response.get('usage', {})
            return {
                'input_tokens': usage.get('inputTokens', 0),
                'output_tokens': usage.get('outputTokens', 0),
                'total_tokens': usage.get('totalTokens', 0)
            }
        except Exception:
            return {'input_tokens': 0, 'output_tokens': 0, 'total_tokens': 0}


def test_connection():
    """Test Bedrock connection"""
    try:
        client = BedrockClient()
        
        # Simple test message
        messages = [
            {
                'role': 'user',
                'content': [{'text': 'Hello, can you confirm you are working?'}]
            }
        ]
        
        response = client.converse(messages)
        text_response = client.extract_text_response(response)
        usage = client.get_usage_info(response)
        
        print(f"✅ Bedrock connection test successful!")
        print(f"Response: {text_response[:100]}...")
        print(f"Usage: {usage}")
        
        return True
        
    except Exception as e:
        print(f"❌ Bedrock connection test failed: {e}")
        return False


if __name__ == "__main__":
    test_connection()