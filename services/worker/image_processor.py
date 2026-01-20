import numpy as np
import cv2
from PIL import Image
import tensorflow as tf
from typing import Dict, Any, List
import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ImageProcessor:
    """
    Handles image preprocessing and postprocessing for gender classification.
    """
    
    def __init__(self):
        self.target_size = (200, 200)
        self.model_server_url = "http://model-server:8501/v1/models/gender_model:predict"
        
    def preprocess(self, image_path: str) -> np.ndarray:
        """
        Preprocess image for model inference.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            np.ndarray: Preprocessed image ready for model input
        """
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Could not load image: {image_path}")
            
            # Convert BGR to RGB
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Resize to target size
            image = cv2.resize(image, self.target_size)
            
            # Normalize pixel values to [0, 1]
            image = image.astype(np.float32) / 255.0
            
            # Add batch dimension (model expects [batch, height, width, channels])
            image = np.expand_dims(image, axis=0)
            
            logger.info(f"Preprocessed image shape: {image.shape}")
            return image
            
        except Exception as e:
            logger.error(f"Error preprocessing image: {str(e)}")
            raise
    
    def postprocess(self, prediction: Dict[str, Any]) -> Dict[str, Any]:
        """
        Postprocess model prediction to human-readable format.
        
        Args:
            prediction (Dict): Raw prediction from model server
            
        Returns:
            Dict: Processed prediction with labels and confidence
        """
        try:
            # Extract predictions from TensorFlow Serving response
            if 'predictions' in prediction:
                predictions = prediction['predictions'][0]  # First (and only) prediction
            elif 'instances' in prediction:
                predictions = prediction['instances'][0]
            else:
                raise ValueError("Unexpected prediction format")
            
            # Convert to numpy array if needed
            if isinstance(predictions, list):
                predictions = np.array(predictions)
            
            # Gender labels (assuming binary classification: [female, male])
            labels = ['Female', 'Male']
            
            # Get predicted class and confidence
            predicted_class_idx = np.argmax(predictions)
            confidence = float(predictions[predicted_class_idx])
            predicted_label = labels[predicted_class_idx]
            
            # Create result dictionary
            result = {
                'predicted_gender': predicted_label,
                'confidence': confidence,
                'probabilities': {
                    'female': float(predictions[0]),
                    'male': float(predictions[1])
                },
                'status': 'success'
            }
            
            logger.info(f"Prediction result: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Error postprocessing prediction: {str(e)}")
            raise
    
    def predict_from_model_server(self, processed_image: np.ndarray) -> Dict[str, Any]:
        """
        Send preprocessed image to TensorFlow Serving and get prediction.
        
        Args:
            processed_image (np.ndarray): Preprocessed image
            
        Returns:
            Dict: Raw prediction from model server
        """
        try:
            # Prepare payload for TensorFlow Serving
            payload = {
                "instances": processed_image.tolist()
            }
            
            # Send request to model server
            response = requests.post(
                self.model_server_url,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            prediction = response.json()
            logger.info("Successfully received prediction from model server")
            return prediction
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error calling model server: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error processing model server response: {str(e)}")
            raise
    
    def process_and_predict(self, image_path: str) -> Dict[str, Any]:
        """
        Complete pipeline: preprocess image, get prediction, postprocess result.
        
        Args:
            image_path (str): Path to the image file
            
        Returns:
            Dict: Final prediction result
        """
        try:
            # Preprocess image
            processed_image = self.preprocess(image_path)
            
            # Get prediction from model server
            raw_prediction = self.predict_from_model_server(processed_image)
            
            # Postprocess result
            final_result = self.postprocess(raw_prediction)
            
            return final_result
            
        except Exception as e:
            logger.error(f"Error in complete processing pipeline: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'predicted_gender': None,
                'confidence': 0.0
            }