import json
import os

def load_word_buckets():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(os.path.dirname(current_dir), "data")
    file_path = os.path.join(data_dir, "compiled_buckets.json")
    
    with open(file_path, 'r') as f:
        return json.load(f)