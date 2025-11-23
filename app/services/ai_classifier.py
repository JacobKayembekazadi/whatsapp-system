"""AI Lead Classification Service using Google AI SDK (Gemini)"""
import google.generativeai as genai
from app.config import get_settings
import json
import logging
from typing import Dict, Any

# Configure logging
logger = logging.getLogger(__name__)


class AIClassifier:
    """Classify leads as Hot/Warm/Cold using Google Gemini AI"""
    
    def __init__(self):
        """Initialize the AI classifier with Google Gemini model"""
        settings = get_settings()
        genai.configure(api_key=settings.google_api_key)
        # Using gemini-1.5-pro as it's the current stable model
        # If gemini-2.5-pro becomes available, update here
        self.model = genai.GenerativeModel('gemini-1.5-pro')
        logger.info("AIClassifier initialized with Gemini 1.5 Pro")
    
    async def classify_lead(self, message: str) -> Dict[str, Any]:
        """
        Classify a lead response as Hot/Warm/Cold
        
        Args:
            message: The lead's response message to classify
            
        Returns:
            Dictionary with classification results:
            {
                "classification": "Hot" | "Warm" | "Cold",
                "lead_score": 0-100,
                "sentiment": "Positive" | "Neutral" | "Negative",
                "keywords": [...],
                "urgency": "High" | "Medium" | "Low",
                "reasoning": "..."
            }
        """
        prompt = f"""You are an AI assistant that classifies real estate lead responses. 
Analyze the message and return ONLY a valid JSON object with this exact structure:

{{
  "classification": "Hot" or "Warm" or "Cold",
  "lead_score": number from 0-100,
  "sentiment": "Positive" or "Neutral" or "Negative",
  "keywords": ["array", "of", "key", "phrases"],
  "urgency": "High" or "Medium" or "Low",
  "reasoning": "brief explanation"
}}

Classification criteria:
- Hot: Explicitly interested, wants to sell/meet, asks for next steps, provides availability
- Warm: Curious, asks questions, needs more info, maybe interested later
- Cold: Not interested, says no, asks to stop contact, negative/rude

Message to classify: "{message}"

Return ONLY the JSON object, no other text."""

        try:
            # Generate content using Gemini
            response = self.model.generate_content(
                prompt,
                generation_config={
                    "temperature": 0.3,
                    "max_output_tokens": 300,
                }
            )
            
            # Parse response
            text = response.text.strip()
            
            # Remove markdown code blocks if present
            if text.startswith('```json'):
                text = text.replace('```json', '').replace('```', '').strip()
            elif text.startswith('```'):
                text = text.replace('```', '').strip()
            
            # Parse JSON
            classification = json.loads(text)
            
            # Validate classification value
            valid_classifications = ['Hot', 'Warm', 'Cold']
            if classification.get('classification') not in valid_classifications:
                logger.warning(f"Invalid classification: {classification.get('classification')}, defaulting to Warm")
                classification['classification'] = 'Warm'
            
            # Ensure lead_score is within range
            lead_score = classification.get('lead_score', 50)
            if not isinstance(lead_score, (int, float)) or lead_score < 0:
                classification['lead_score'] = 0
            elif lead_score > 100:
                classification['lead_score'] = 100
            else:
                classification['lead_score'] = int(lead_score)
            
            # Ensure all required fields are present
            result = {
                "classification": classification.get('classification', 'Warm'),
                "lead_score": classification.get('lead_score', 50),
                "sentiment": classification.get('sentiment', 'Neutral'),
                "keywords": classification.get('keywords', []),
                "urgency": classification.get('urgency', 'Medium'),
                "reasoning": classification.get('reasoning', '')
            }
            
            logger.info(f"Successfully classified lead: {result['classification']} (score: {result['lead_score']})")
            return result
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}. Response text: {text if 'text' in locals() else 'N/A'}")
            return self._get_default_classification(f"JSON parsing error: {str(e)}")
            
        except Exception as e:
            logger.error(f"AI classification error: {e}", exc_info=True)
            return self._get_default_classification(f"Error during classification: {str(e)}")
    
    def _get_default_classification(self, error_reason: str) -> Dict[str, Any]:
        """
        Return safe default classification when errors occur
        
        Args:
            error_reason: Reason for the error
            
        Returns:
            Default classification dictionary
        """
        return {
            "classification": "Warm",
            "lead_score": 50,
            "sentiment": "Neutral",
            "keywords": [],
            "urgency": "Medium",
            "reasoning": error_reason
        }

