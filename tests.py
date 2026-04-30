import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app, word_buckets
from app.algo import is_traceable, apply_vowpass, get_vowels_in_word

# --- SETUP: Mock Data ---
from app import main
main.word_buckets = {
    'subject': [{'word': 'robot', 'concreteness': 5.0}],
    'verb': [{'word': 'builds', 'concreteness': 5.0}],
    'object': [{'word': 'rocket', 'concreteness': 5.0}]
}

client = TestClient(app)

# --- ALGORITHM TESTS ---

def test_metadata_smart_buttons_global():
    vowels = get_vowels_in_word("robot-builds-rocket")
    assert vowels == ['e', 'i', 'o', 'u']

def test_vowpass_failsafe():
    assert apply_vowpass("aeiou", "aeiou") == "aeiou"

# --- API TESTS ---

def test_vowpass_global_effect():
    raw_object = "rocket"
    cleaned = apply_vowpass(raw_object, "o")
    assert cleaned == "rcket"

def test_api_returns_raw_and_final():
    response = client.post("/generate", json={
        "vowels_to_remove": "o", 
        "separator": "-"
    })
    assert response.status_code == 200
    data = response.json()
    
    assert data["raw_passphrase"] == "robot-builds-rocket"
    assert data["final_passphrase"] == "robot-builds-rcket"

def test_entropy_uses_final_passphrase():
    response = client.post("/generate", json={"vowels_to_remove": "ae", "separator": "-"})
    data = response.json()
    
    # Entropy should be calculated on the SHORTER (final) string
    len_final = len(data["final_passphrase"])
    expected_entropy = round(len_final * 4.70, 2) # log2(26) approx 4.7004
    
    # Allow small float rounding difference
    assert abs(data["entropy"] - expected_entropy) < 0.1

# --- MOCK TESTS ---

@patch('app.main.check_pwned_status')
def test_breach_alert_simulation(mock_pwned):
    mock_pwned.return_value = 500
    response = client.post("/generate", json={"vowels_to_remove": "ae"})
    assert response.json()["breach_count"] == 500

@patch('app.main.assess_strength')
def test_strength_meter_simulation(mock_zxcvbn):
    mock_zxcvbn.return_value = {"score": 4, "crack_time": "centuries"}
    response = client.post("/generate", json={"vowels_to_remove": "ae"})
    assert response.json()["zxcvbn_score"] == 4