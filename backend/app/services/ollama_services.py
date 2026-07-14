"""
Ollama integration service for AI Inventory Management System
Provides AI-powered insights and analysis using Ollama LLM
Complete production-ready Ollama service with error handling and streaming
"""
import requests
import logging
import json
from typing import Optional, Dict, List, Generator
from datetime import datetime
import time

# Configure logging
logger = logging.getLogger(__name__)


class OllamaService:
    """
    Service for interacting with Ollama LLM models.
    Handles requests to Ollama API for generating AI responses based on inventory data.
    """
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5-coder:7b",
        timeout: int = 300
    ):
        """
        Initialize Ollama Service.
        
        Args:
            base_url: Base URL of Ollama API (default: http://localhost:11434)
            model: Model name to use (default: qwen2.5-coder:7b)
            timeout: Request timeout in seconds (default: 300)
        """
        self.base_url = base_url
        self.model = model
        self.timeout = timeout
        self.api_endpoint = f"{base_url}/api/generate"
        self.tags_endpoint = f"{base_url}/api/tags"
        
        logger.info(f"Ollama Service initialized: model={model}, endpoint={self.api_endpoint}")
    
    def check_connection(self) -> bool:
        """
        Check if Ollama service is available and model is loaded.
        
        Returns:
            bool: True if connection successful, False otherwise
        """
        try:
            logger.info("Checking Ollama connection...")
            response = requests.get(self.tags_endpoint, timeout=10)
            
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name") for m in models]
                logger.info(f"Available models: {model_names}")
                
                if any(self.model in name for name in model_names):
                    logger.info(f"✓ Ollama connected. Model '{self.model}' available.")
                    return True
                else:
                    logger.warning(f"Model '{self.model}' not found in available models.")
                    return False
            else:
                logger.error(f"Ollama connection failed with status {response.status_code}")
                return False
        
        except requests.ConnectionError:
            logger.error(f"Cannot connect to Ollama at {self.base_url}")
            return False
        except Exception as e:
            logger.error(f"Error checking Ollama connection: {str(e)}")
            return False
    
    def format_inventory_context(self, inventory_data: Dict) -> str:
        """
        Format inventory data into a context string for the LLM.
        
        Args:
            inventory_data: Dictionary with inventory statistics
            
        Returns:
            str: Formatted inventory context
        """
        context = "Current Inventory Status:\n"
        context += "=" * 50 + "\n"
        
        if isinstance(inventory_data, dict):
            for key, value in inventory_data.items():
                formatted_key = key.replace('_', ' ').title()
                
                if isinstance(value, float):
                    formatted_value = f"{value:.2f}"
                elif isinstance(value, list):
                    formatted_value = json.dumps(value, indent=2)
                else:
                    formatted_value = str(value)
                
                context += f"• {formatted_key}: {formatted_value}\n"
        else:
            context += str(inventory_data)
        
        context += "=" * 50 + "\n"
        return context
    
    def generate_response(
        self,
        prompt: str,
        inventory_data: Optional[Dict] = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
        top_k: int = 40,
        num_predict: int = 256,
        stream: bool = False
    ) -> str:
        """
        Generate a response from Ollama based on the provided prompt and inventory data.
        
        Args:
            prompt: User's question or request
            inventory_data: Optional inventory data to provide context
            temperature: Controls randomness (0.0-1.0, default: 0.7)
            top_p: Nucleus sampling parameter (0.0-1.0, default: 0.9)
            top_k: Top-k sampling parameter (default: 40)
            num_predict: Maximum number of tokens to generate (default: 256)
            stream: Whether to stream the response (default: False)
            
        Returns:
            str: Generated response from the model
            
        Raises:
            requests.RequestException: If API request fails
            ValueError: If Ollama service is unavailable
        """
        logger.info(f"Generating response for prompt: {prompt[:50]}...")
        
        if not self.check_connection():
            logger.error("Ollama service is not available")
            raise ValueError(
                "Ollama service is not available. "
                f"Please ensure Ollama is running at {self.base_url}"
            )
        
        system_prompt = "You are an expert inventory management assistant. "
        system_prompt += "Provide clear, actionable insights based on the inventory data provided. "
        system_prompt += "Be concise and practical in your recommendations.\n\n"
        
        if inventory_data:
            system_prompt += self.format_inventory_context(inventory_data)
        
        system_prompt += f"\nUser Question: {prompt}"
        
        payload = {
            "model": self.model,
            "prompt": system_prompt,
            "stream": stream,
            "temperature": temperature,
            "top_p": top_p,
            "top_k": top_k,
            "num_predict": num_predict,
        }
        
        logger.debug(f"Payload: {json.dumps({**payload, 'prompt': '...'}, indent=2)}")
        
        try:
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=self.timeout,
                stream=stream
            )
            
            response.raise_for_status()
            
            if stream:
                full_response = ""
                for chunk in response.iter_lines():
                    if chunk:
                        try:
                            data = json.loads(chunk)
                            if "response" in data:
                                full_response += data["response"]
                        except json.JSONDecodeError:
                            logger.warning(f"Failed to parse JSON chunk: {chunk}")
                            continue
                
                logger.info(f"Generated response: {full_response[:100]}...")
                return full_response.strip()
            else:
                result = response.json()
                generated_text = result.get("response", "").strip()
                
                logger.info(f"Generated response: {generated_text[:100]}...")
                return generated_text
        
        except requests.Timeout:
            logger.error(f"Request timeout after {self.timeout} seconds")
            raise requests.RequestException("Request timed out - Ollama may be processing a large request")
        
        except requests.ConnectionError as e:
            logger.error(f"Connection error: {str(e)}")
            raise requests.RequestException(
                f"Cannot connect to Ollama at {self.base_url}. "
                "Please ensure Ollama is running."
            )
        
        except requests.HTTPError as e:
            logger.error(f"HTTP error: {str(e)}")
            raise requests.RequestException(f"Ollama API error: {str(e)}")
        
        except Exception as e:
            logger.error(f"Unexpected error in generate_response: {str(e)}")
            raise
    
    def generate_response_stream(
        self,
        prompt: str,
        inventory_data: Optional[Dict] = None,
        temperature: float = 0.7,
        top_p: float = 0.9,
        top_k: int = 40,
        num_predict: int = 256
    ) -> Generator[str, None, None]:
        """
        Generate a streaming response from Ollama (yields tokens as they arrive).
        
        Args:
            prompt: User's question or request
            inventory_data: Optional inventory data to provide context
            temperature: Controls randomness
            top_p: Nucleus sampling parameter
            top_k: Top-k sampling parameter
            num_predict: Maximum number of tokens to generate
            
        Yields:
            str: Individual tokens/chunks from the model
        """
        logger.info(f"Generating streaming response for prompt: {prompt[:50]}...")
        
        if not self.check_connection():
            raise ValueError(
                "Ollama service is not available. "
                f"Please ensure Ollama is running at {self.base_url}"
            )
        
        system_prompt = "You are an expert inventory management assistant. "
        system_prompt += "Provide clear, actionable insights based on the inventory data provided.\n\n"
        
        if inventory_data:
            system_prompt += self.format_inventory_context(inventory_data)
        
        system_prompt += f"\nUser Question: {prompt}"
        
        payload = {
            "model": self.model,
            "prompt": system_prompt,
            "stream": True,
            "temperature": temperature,
            "top_p": top_p,
            "top_k": top_k,
            "num_predict": num_predict,
        }
        
        try:
            response = requests.post(
                self.api_endpoint,
                json=payload,
                timeout=self.timeout,
                stream=True
            )
            
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        if "response" in data:
                            yield data["response"]
                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse JSON chunk: {line}")
                        continue
        
        except requests.Timeout:
            logger.error(f"Streaming request timeout")
            raise requests.RequestException("Streaming request timed out")
        
        except requests.ConnectionError as e:
            logger.error(f"Connection error during streaming: {str(e)}")
            raise requests.RequestException(
                f"Cannot connect to Ollama at {self.base_url}"
            )
        
        except requests.HTTPError as e:
            logger.error(f"HTTP error during streaming: {str(e)}")
            raise requests.RequestException(f"Ollama API error: {str(e)}")
    
    def analyze_inventory(
        self,
        inventory_data: Dict,
        analysis_type: str = "general"
    ) -> str:
        """
        Perform specific inventory analysis based on the data.
        
        Args:
            inventory_data: Inventory statistics dictionary
            analysis_type: Type of analysis ('general', 'health', 'optimization', 'forecast')
            
        Returns:
            str: Analysis results
        """
        logger.info(f"Performing {analysis_type} inventory analysis")
        
        analysis_prompts = {
            "general": "Provide a comprehensive analysis of the current inventory status and key insights.",
            "health": "Assess the overall health of the inventory and identify critical issues.",
            "optimization": "Suggest specific recommendations for optimizing inventory management.",
            "forecast": "Based on current data, what are the predicted inventory challenges in the next 30 days?",
            "categories": "Analyze inventory by category and identify underperforming categories.",
            "pricing": "Analyze pricing strategy and identify opportunities for price optimization.",
        }
        
        prompt = analysis_prompts.get(
            analysis_type,
            analysis_prompts["general"]
        )
        
        return self.generate_response(prompt, inventory_data)
    
    def answer_inventory_question(
        self,
        question: str,
        inventory_data: Dict
    ) -> str:
        """
        Answer a specific user question about inventory.
        
        Args:
            question: User's inventory-related question
            inventory_data: Current inventory data for context
            
        Returns:
            str: Answer to the question
        """
        logger.info(f"Answering inventory question: {question}")
        return self.generate_response(question, inventory_data)
    
    def generate_recommendations(
        self,
        inventory_data: Dict
    ) -> Dict[str, List[str]]:
        """
        Generate AI-powered recommendations based on inventory data.
        
        Args:
            inventory_data: Inventory statistics dictionary
            
        Returns:
            dict: Dictionary with different types of recommendations
        """
        logger.info("Generating AI-powered recommendations")
        
        recommendations = {
            "reordering": [],
            "optimization": [],
            "risk_management": []
        }
        
        try:
            reorder_prompt = (
                "Based on the inventory data, which products should be reordered urgently? "
                "Provide a brief, numbered list."
            )
            reorder_response = self.generate_response(reorder_prompt, inventory_data)
            recommendations["reordering"] = reorder_response.split('\n')
            
            optimize_prompt = (
                "What are the top 3 actions we should take to optimize our inventory management? "
                "Be specific and practical."
            )
            optimize_response = self.generate_response(optimize_prompt, inventory_data)
            recommendations["optimization"] = optimize_response.split('\n')
            
            risk_prompt = (
                "Identify potential risks in our current inventory situation and how to mitigate them."
            )
            risk_response = self.generate_response(risk_prompt, inventory_data)
            recommendations["risk_management"] = risk_response.split('\n')
            
            logger.info("Recommendations generated successfully")
            return recommendations
        
        except Exception as e:
            logger.error(f"Error generating recommendations: {str(e)}")
            raise
    
    def predict_stock_issues(
        self,
        inventory_data: Dict,
        days_ahead: int = 30
    ) -> str:
        """
        Predict potential stock issues in the future.
        
        Args:
            inventory_data: Inventory statistics dictionary
            days_ahead: Number of days to forecast (default: 30)
            
        Returns:
            str: Prediction analysis
        """
        logger.info(f"Predicting stock issues for next {days_ahead} days")
        
        prompt = (
            f"Based on the current inventory levels, predict potential stock issues "
            f"that might occur in the next {days_ahead} days. "
            f"What products are at risk? What preventive actions are recommended?"
        )
        
        return self.generate_response(prompt, inventory_data)
    
    def categorize_products(
        self,
        inventory_data: Dict
    ) -> str:
        """
        Categorize products based on inventory characteristics (ABC analysis).
        
        Args:
            inventory_data: Inventory statistics dictionary
            
        Returns:
            str: Product categorization and analysis
        """
        logger.info("Categorizing products")
        
        prompt = (
            "Categorize the products in our inventory by priority (A, B, C) "
            "based on their stock levels, value, and importance. "
            "What's your ABC analysis recommendation?"
        )
        
        return self.generate_response(prompt, inventory_data)
    
    def generate_report(
        self,
        inventory_data: Dict,
        report_type: str = "executive_summary"
    ) -> str:
        """
        Generate a formal report about inventory status.
        
        Args:
            inventory_data: Inventory statistics dictionary
            report_type: Type of report ('executive_summary', 'detailed', 'action_plan')
            
        Returns:
            str: Generated report
        """
        logger.info(f"Generating {report_type} report")
        
        report_prompts = {
            "executive_summary": (
                "Create a concise executive summary (3-4 paragraphs) of our inventory status, "
                "highlighting the most critical issues and opportunities."
            ),
            "detailed": (
                "Generate a detailed inventory management report including current status, "
                "issues, risks, and recommendations. Format it professionally."
            ),
            "action_plan": (
                "Create an action plan to address current inventory issues. "
                "Include priorities, timeline, and responsible parties."
            ),
        }
        
        prompt = report_prompts.get(report_type, report_prompts["executive_summary"])
        return self.generate_response(prompt, inventory_data)
    
    def get_model_info(self) -> Dict:
        """
        Get information about the current model.
        
        Returns:
            dict: Model information including name, size, etc.
        """
        try:
            logger.info(f"Fetching model info for {self.model}")
            
            response = requests.get(self.tags_endpoint, timeout=10)
            response.raise_for_status()
            
            models = response.json().get("models", [])
            for model in models:
                if self.model in model.get("name", ""):
                    return model
            
            logger.warning(f"Model {self.model} not found")
            return {"name": self.model, "status": "not_found"}
        
        except Exception as e:
            logger.error(f"Error fetching model info: {str(e)}")
            return {"name": self.model, "error": str(e)}


class OllamaInventoryAssistant:
    """
    High-level assistant for inventory-related AI queries.
    Combines Ollama service with inventory data for comprehensive analysis.
    """
    
    def __init__(self, ollama_service: OllamaService):
        """
        Initialize the inventory assistant.
        
        Args:
            ollama_service: OllamaService instance
        """
        self.ollama = ollama_service
        logger.info("Inventory Assistant initialized")
    
    def process_query(
        self,
        query: str,
        inventory_data: Dict
    ) -> Dict:
        """
        Process a user query about inventory.
        
        Args:
            query: User's question or request
            inventory_data: Current inventory data
            
        Returns:
            dict: Result containing the response and metadata
        """
        logger.info(f"Processing query: {query}")
        
        start_time = time.time()
        
        try:
            response = self.ollama.generate_response(query, inventory_data)
            elapsed_time = time.time() - start_time
            
            return {
                "success": True,
                "query": query,
                "response": response,
                "timestamp": datetime.utcnow().isoformat(),
                "processing_time": elapsed_time,
                "model": self.ollama.model
            }
        
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            
            return {
                "success": False,
                "query": query,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
                "model": self.ollama.model
            }
    
    def get_insights(
        self,
        inventory_data: Dict
    ) -> Dict[str, str]:
        """
        Get various AI insights about the inventory.
        
        Args:
            inventory_data: Current inventory data
            
        Returns:
            dict: Dictionary containing different types of insights
        """
        logger.info("Generating comprehensive insights")
        
        insights = {}
        
        try:
            insights["health_analysis"] = self.ollama.analyze_inventory(
                inventory_data,
                "health"
            )
            insights["optimization"] = self.ollama.analyze_inventory(
                inventory_data,
                "optimization"
            )
            insights["forecast"] = self.ollama.predict_stock_issues(
                inventory_data,
                30
            )
            
            logger.info("Insights generated successfully")
            return insights
        
        except Exception as e:
            logger.error(f"Error generating insights: {str(e)}")
            return {"error": str(e)}