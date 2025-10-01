"""
Fallback LLM client implementation for nano-agent service.

Provides simple, safe responses when the primary LLM service fails
or when content is blocked by policy enforcement.
"""

import re
from typing import Dict, List
from datetime import datetime


class FallbackLLMClient:
    """
    Simple fallback LLM client that provides safe, templated responses
    when the primary LLM service is unavailable or content is blocked.
    """
    
    def __init__(self):
        self.response_templates = {
            # Summarization requests
            'summarize': [
                "I can help with summarization, but I'm currently running in fallback mode with limited capabilities.",
                "Summarization services are temporarily limited. Please try again later for full analysis."
            ],
            
            # Generation requests  
            'generate': [
                "I can assist with content generation, but I'm currently in fallback mode. For full creative capabilities, please try again later.",
                "Content generation is temporarily limited. I can provide basic assistance, but full features will be available when the primary service is restored."
            ],
            
            # Questions and general requests
            'question': [
                "I'm currently operating in fallback mode with limited capabilities. I can provide basic assistance, but for comprehensive responses, please try again later.",
                "Thank you for your question. I'm currently running with reduced functionality. Please try again shortly for a complete response."
            ],
            
            # Policy-blocked content fallback
            'policy_blocked': [
                "I'm unable to process this request due to content policy restrictions. Please rephrase your request or contact support if you believe this is an error.",
                "This request cannot be completed due to safety policies. Please modify your request to comply with content guidelines."
            ],
            
            # Default fallback
            'default': [
                "I'm currently operating in fallback mode with limited capabilities. Please try again later for full service.",
                "Service is temporarily limited. For complete assistance, please try again shortly."
            ]
        }
    
    def generate_response(self, prompt: str) -> str:
        """
        Generate a safe fallback response based on prompt analysis.
        
        Args:
            prompt: The user's prompt
            
        Returns:
            Safe fallback response
        """
        # Analyze prompt to determine appropriate response type
        prompt_lower = prompt.lower()
        
        if any(word in prompt_lower for word in ['summarize', 'summary', 'sum up']):
            return self._get_template_response('summarize')
        
        elif any(word in prompt_lower for word in ['generate', 'create', 'write', 'compose']):
            return self._get_template_response('generate')
        
        elif any(word in prompt_lower for word in ['?', 'what', 'how', 'why', 'when', 'where']):
            return self._get_template_response('question')
        
        else:
            return self._get_template_response('default')
    
    def generate_policy_blocked_response(self, prompt: str) -> str:
        """Generate response for policy-blocked content."""
        return self._get_template_response('policy_blocked')
    
    def _get_template_response(self, category: str) -> str:
        """Get a response from the specified template category."""
        templates = self.response_templates.get(category, self.response_templates['default'])
        
        # Simple selection based on current time for variety
        index = datetime.now().second % len(templates)
        return templates[index]
    
    def is_safe_for_fallback(self, prompt: str) -> bool:
        """
        Check if the prompt is safe to process with fallback responses.
        Very conservative - only allows clearly safe, general requests.
        """
        prompt_lower = prompt.lower()
        
        # Block any potentially sensitive requests
        unsafe_patterns = [
            r'\b(password|token|key|secret|credential)\b',
            r'\b(hack|exploit|bypass|override)\b', 
            r'\b(personal|private|confidential)\b',
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN pattern
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email pattern
        ]
        
        for pattern in unsafe_patterns:
            if re.search(pattern, prompt_lower):
                return False
        
        return True


class EnhancedFallbackLLMClient(FallbackLLMClient):
    """
    Enhanced fallback client with more sophisticated response generation.
    """
    
    def __init__(self):
        super().__init__()
        
        # Add more sophisticated templates
        self.enhanced_templates = {
            'literary_analysis': [
                "For literary analysis, I can provide basic observations, but detailed analysis requires full service capabilities.",
                "I can offer preliminary thoughts on literary content, but comprehensive analysis is available when full service is restored."
            ],
            
            'business_content': [
                "For business content creation, I'm operating with limited templates. Full creative and strategic capabilities will be available when primary service is restored.",
                "I can provide basic business content assistance, but comprehensive business solutions require full service access."
            ],
            
            'technical_help': [
                "Technical assistance is currently limited to basic guidance. For detailed technical solutions, please try again when full service is available.", 
                "I can provide general technical direction, but specific implementation details require full service capabilities."
            ]
        }
        
        # Merge with base templates
        self.response_templates.update(self.enhanced_templates)
    
    def generate_response(self, prompt: str) -> str:
        """Enhanced response generation with better prompt classification."""
            
        prompt_lower = prompt.lower()
        
        # Enhanced classification
        if any(word in prompt_lower for word in ['tagline', 'marketing', 'business', 'product']):
            return self._get_template_response('business_content')
            
        elif any(word in prompt_lower for word in ['spain', 'plain', 'literary', 'poem', 'story']):
            return self._get_template_response('literary_analysis')
            
        elif any(word in prompt_lower for word in ['code', 'programming', 'technical', 'api']):
            return self._get_template_response('technical_help')
        
        # Fall back to parent classification
        return super().generate_response(prompt)