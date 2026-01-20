#!/usr/bin/env python3
"""
Script to convert Keras .hdf5 model to TensorFlow SavedModel format
for deployment with TensorFlow Serving.
"""

import os
import sys
import argparse
import tensorflow as tf
from tensorflow import keras

def convert_hdf5_to_savedmodel(hdf5_path, savedmodel_path):
    """
    Convert a Keras HDF5 model to TensorFlow SavedModel format.
    
    Args:
        hdf5_path (str): Path to the .hdf5 model file
        savedmodel_path (str): Path where SavedModel will be saved
    """
    try:
        print(f"Loading model from {hdf5_path}...")
        
        # Load the HDF5 model with custom_objects handling
        model = keras.models.load_model(hdf5_path, compile=False)
        
        print(f"Model loaded successfully!")
        print(f"Model input shape: {model.input_shape}")
        print(f"Model output shape: {model.output_shape}")
        
        # Create directory if it doesn't exist
        os.makedirs(savedmodel_path, exist_ok=True)
        
        print(f"Converting to SavedModel format...")
        
        # Convert to SavedModel format using model.export() for Keras 3
        model.export(savedmodel_path)
        
        print(f"Model successfully converted and saved to {savedmodel_path}")
        
        # Verify the SavedModel
        print("\nVerifying SavedModel...")
        loaded = tf.saved_model.load(savedmodel_path)
        print(f"SavedModel signature keys: {list(loaded.signatures.keys())}")
        
        return True
        
    except Exception as e:
        print(f"Error converting model: {str(e)}")
        return False

def main():
    parser = argparse.ArgumentParser(description='Convert Keras HDF5 model to TensorFlow SavedModel')
    parser.add_argument('--input', '-i', required=True, 
                       help='Path to input .hdf5 model file')
    parser.add_argument('--output', '-o', required=False,
                       default='./model/saved_model',
                       help='Path to output SavedModel directory')
    
    args = parser.parse_args()
    
    # Validate input file exists
    if not os.path.exists(args.input):
        print(f"Error: Input file {args.input} does not exist!")
        sys.exit(1)
    
    # Convert the model
    success = convert_hdf5_to_savedmodel(args.input, args.output)
    
    if success:
        print("\n[SUCCESS] Model conversion completed successfully!")
        print(f"SavedModel is ready at: {args.output}")
        print(f"You can now use this with TensorFlow Serving")
    else:
        print("\n[FAILED] Model conversion failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()