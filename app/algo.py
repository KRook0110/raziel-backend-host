from rapidfuzz.distance import Levenshtein
import secrets
import re
import hashlib
import requests
from zxcvbn import zxcvbn
import csv
import os
from datetime import datetime
import uuid

def register_participant_for_study(final_passphrase: str) -> str:
    participant_id = str(uuid.uuid4())[:8]
    

    hashed_pass = hashlib.sha256(f"{participant_id}{final_passphrase}".encode('utf-8')).hexdigest()
    
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(os.path.dirname(current_dir), "data", "participants.csv")
    
    file_exists = os.path.exists(file_path)
    with open(file_path, mode='a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Participant_ID", "Hashed_Passphrase", "Generated_At"])
        writer.writerow([participant_id, hashed_pass, datetime.now().isoformat()])
        
    return participant_id

def apply_vowpass(word: str, vowels_to_remove: str) -> str:
    if not vowels_to_remove: 
        return word
        
    remove_set = set(vowels_to_remove.lower())
    mangled_word = "".join([char for char in word if char.lower() not in remove_set])
    
    if not mangled_word:
        return word
        
    return mangled_word

def get_vowels_in_word(word: str) -> list[str]:
    vowels = set("aeiou")
    found = vowels.intersection(set(word.lower()))
    return sorted(list(found))

def is_traceable(candidate_word: str, user_bio: str, threshold: float = 0.8) -> bool:
    if not user_bio: return False
    bio_tokens = user_bio.split()
    for token in bio_tokens:
        similarity = Levenshtein.normalized_similarity(candidate_word.lower(), token.lower())
        if similarity > threshold:
            return True 
    return False

def generate_svo_passphrase(word_list, user_bio: str = "", max_length: int = 64):
    passphrase_components = []
    total_concreteness = 0.0
    max_word_length = max(3, (max_length - 2) // 3) 
    
    for part_of_speech in ['subject', 'verb', 'object']:
        valid_word_found = False
        attempts = 0
        
        while not valid_word_found and attempts < 100:
            attempts += 1
            candidate = secrets.choice(word_list[part_of_speech])

            if candidate['concreteness'] <= 4.0: continue
            if is_traceable(candidate['word'], user_bio): continue
            if len(candidate['word']) > max_word_length: continue 

            passphrase_components.append(candidate['word'])
            total_concreteness += candidate['concreteness']
            valid_word_found = True
            
        if not valid_word_found:
            fallback_pool = [w for w in word_list[part_of_speech] if len(w['word']) <= max_word_length]
            fallback = secrets.choice(fallback_pool) if fallback_pool else secrets.choice(word_list[part_of_speech])
            passphrase_components.append(fallback['word'])
            total_concreteness += fallback['concreteness']
            
    avg_concreteness = round(total_concreteness / 3, 2)
    
    return passphrase_components, avg_concreteness


def check_pwned_status(password: str) -> int:
    """
    NIST REQUIREMENT: Checks if password is in a known breach.
    Uses k-Anonymity (SHA-1) to ensure privacy.
    Returns: Number of times breached (0 = Safe).
    """
    # Hash the password (SHA-1)
    sha1password = hashlib.sha1(password.encode('utf-8')).hexdigest().upper()
    
    prefix, suffix = sha1password[:5], sha1password[5:]
    
    # Request matching hashes from HIBP API
    try:
        url = f"https://api.pwnedpasswords.com/range/{prefix}"
        res = requests.get(url, timeout=2) # Fail fast if internet is bad
        if res.status_code != 200:
            return 0 # Fail open (assume safe if API is down)
        
        # Check if our suffix exists in the response
        hashes = (line.split(':') for line in res.text.splitlines())
        for h, count in hashes:
            if h == suffix:
                return int(count) # FOUND! Return how many times it leaked
        return 0 # Not found -> Safe
    except:
        return 0 # Assume safe if connection fails

def assess_strength(password: str) -> dict:
    """
    NIST REQUIREMENT: Strength estimation using zxcvbn.
    Returns score (0-4) and cracking time estimation.
    """
    results = zxcvbn(password)
    return {
        "score": results['score'], # 0=Weak, 4=Very Strong
        "crack_time": results['crack_times_display']['offline_slow_hashing_1e4_per_second']
    }

def log_anonymous_stats(entropy: float, score: int, breach_count: int):
    """
    REQUIREMENT: Data Collection.
    Saves anonymous metrics for the 'Quantitative Component' of the study.
    We DO NOT save the password or user_bio (Privacy Policy).
    """
    # Define file path (saved in backend/data)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(os.path.dirname(current_dir), "data")
    file_path = os.path.join(data_dir, "stats.csv")
    
    # Check if file exists to write headers
    file_exists = os.path.exists(file_path)
    
    with open(file_path, mode='a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Timestamp", "Entropy", "ZXCVBN_Score", "Breach_Count"])
        
        writer.writerow([
            datetime.now().isoformat(),
            entropy,
            score,
            breach_count
        ])