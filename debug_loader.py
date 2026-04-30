import sys
import os

# Add the current directory to python path so we can find 'app'
sys.path.append(os.getcwd())

try:
    from app.word_loader import load_word_buckets
    print(">>> ATTEMPTING TO LOAD WORDS...")
    buckets = load_word_buckets()
    
    if buckets and buckets.get('subject'):
        print("\n✅ SUCCESS! The loader is working.")
        print(f"Loaded {len(buckets['subject'])} subjects.")
    else:
        print("\nFAILURE. The loader returned empty buckets.")
        print("Please check the error messages above.")
        
except ImportError as e:
    print(f"ERROR: Could not import loader. Make sure you are in the 'backend' folder. {e}")
except Exception as e:
    print(f"CRASHED: {e}")