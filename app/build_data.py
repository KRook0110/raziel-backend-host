import json
import os
import pandas as pd
import nltk
import os

try:
    nltk.data.find('taggers/averaged_perceptron_tagger_eng')
except LookupError:
    nltk.download('averaged_perceptron_tagger_eng', quiet=True)

try:
    nltk.data.find('taggers/averaged_perceptron_tagger')
except LookupError:
    nltk.download('averaged_perceptron_tagger', quiet=True)

def pre_compute_buckets():
    print("Building static word buckets...")
    print("--- DEBUG: Starting Loader ---")
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(os.path.dirname(current_dir), "data")
    
    eff_path = os.path.join(data_dir, "eff_large_wordlist.txt")
    brysbaert_path = os.path.join(data_dir, "brysbaert_concreteness.csv")

    if not os.path.exists(eff_path):
        print(f"CRITICAL: EFF file missing at {eff_path}")
        return {}
    if not os.path.exists(brysbaert_path):
        print(f"CRITICAL: Brysbaert file missing at {brysbaert_path}")
        return {}

    # Load EFF 
    try:
        with open(eff_path, 'r', encoding='utf-8') as f:
            # Reads "12345 word" -> takes "word"
            eff_words = [line.strip().split()[-1] for line in f if line.strip()]
        print(f"Loaded {len(eff_words)} words from EFF.")
    except Exception as e:
        print(f"Error reading EFF: {e}")
        return {}

    # Load Brysbaert 
    try:
        # Try default comma
        df = pd.read_csv(brysbaert_path)
        
        # If that failed to find columns, try semicolon
        if 'Conc.M' not in df.columns:
            print("Comma failed, trying semicolon...")
            df = pd.read_csv(brysbaert_path, sep=';')
            
        # If still missing, try tab
        if 'Conc.M' not in df.columns:
            print("Semicolon failed, trying tab...")
            df = pd.read_csv(brysbaert_path, sep='\t')

        # FINAL CHECK
        if 'Conc.M' not in df.columns:
            print(f"FAILED: Columns are {list(df.columns)}. Expected 'Conc.M'")
            return {}

        # Filter > 4.0
        high_conc = df[df['Conc.M'] > 4.0]
        # Create map { "apple": 4.8 }
        conc_map = pd.Series(high_conc['Conc.M'].values, index=high_conc['Word']).to_dict()
        print(f"Loaded {len(conc_map)} high-concreteness ratings.")

    except Exception as e:
        print(f"Error reading CSV: {e}")
        return {}

    # Build Buckets
    buckets = {'subject': [], 'verb': [], 'object': []}
    
    print("Categorizing words (this takes a moment)...")
    for word in eff_words:
        if word in conc_map:
            # POS Tagging
            tag = nltk.pos_tag([word])[0][1]
            item = {'word': word, 'concreteness': conc_map[word]}
            
            if tag.startswith('N'):
                buckets['subject'].append(item)
                buckets['object'].append(item)
            elif tag.startswith('V'):
                buckets['verb'].append(item)
                
    print(f"DONE! Subjects: {len(buckets['subject'])}, Verbs: {len(buckets['verb'])}")
    output_path = os.path.join("data", "compiled_buckets.json")
    with open(output_path, 'w') as f:
        json.dump(buckets, f)
    print("Build complete.")

if __name__ == "__main__":
    pre_compute_buckets()