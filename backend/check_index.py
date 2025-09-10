#!/usr/bin/env python3

import pickle
import os

def check_index_content():
    index_path = 'vector_store/index.pkl'
    if not os.path.exists(index_path):
        print("Index file not found")
        return
        
    try:
        with open(index_path, 'rb') as f:
            data = pickle.load(f)
            
        print(f"Type: {type(data)}")
        print(f"Length: {len(data) if hasattr(data, '__len__') else 'No length'}")
        
        if hasattr(data, '__dict__'):
            print(f"Attributes: {list(data.__dict__.keys())}")
        elif isinstance(data, dict):
            print(f"Dictionary keys: {list(data.keys())}")
        elif isinstance(data, list):
            print(f"List length: {len(data)}")
            if len(data) > 0:
                print(f"First item type: {type(data[0])}")
                if hasattr(data[0], '__dict__'):
                    print(f"First item attributes: {list(data[0].__dict__.keys())}")
                elif isinstance(data[0], dict):
                    print(f"First item keys: {list(data[0].keys())}")
        else:
            print(f"Data: {str(data)[:200]}...")
            
    except Exception as e:
        print(f"Error loading index: {e}")

if __name__ == "__main__":
    check_index_content()
