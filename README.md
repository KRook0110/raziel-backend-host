# CSH Passphrase Generator Backend
This is the backend engine for the Cognitive-Semantic Hybrid (CSH) Password Generator. It implements the secure generation algorithms, NIST compliance checks, and privacy-preserving analytics described in the thesis Methodologies section.
### Implementation Map

| Thesis Concept | Implementation File | Description |
| :--- | :--- | :--- |
| Corpus Construction | `app/word_loader.py` | Filters EFF words by Brysbaert Concreteness > 4.0. |
| SVO Grammar Structure | `app/algo.py` | Generates Subject-Verb-Object structures. |
| Traceability Filter | `app/algo.py` | Uses Levenshtein Distance to reject PII patterns. |
| VowPass Algorithm | `app/algo.py` | Selectively removes vowels to increase search space. |
| NIST Compliance | `app/algo.py` | Integrates HIBP (Breach check) and zxcvbn (Strength). |
| Quantitative Data | `app/algo.py` | Logs anonymous entropy stats to `data/study_results.csv`. |
| Participant Recall | `app/main.py` | Registers participants and securely hashes recall attempts to `data/participants.csv`. |

## 🚀 Getting Started

**1. Prerequisites**
* Python 3.10 or higher
* pip (Python Package Manager)

### 2. Installation
Clone the repository and install dependencies:
```bash
cd backend
pip install -r requirements.txt
```
### 3. Running the Server 🏃
```bash
uvicorn app.main:app --reload
```

## 🛠 Testing the API (No Code Required!)

FastAPI gives us a Visual Testing Tool automatically. You don't need to write a React fetch script just to test if the backend works.
* Start the server (see step 3 above).
* Open your browser to: http://localhost:8000/docs
* Click on POST /generate -> Try it out.
* Edit the JSON and click Execute.
* Scroll down to see the result!

## 🔌 API Documentation

Endpoint: POST /generate
### 1. The Input (Request)

Send this JSON to the backend:
```javascript
{
"user_bio": "I live in London", // (Optional) Words to exclude/filter out
"vowels_to_remove": "ae", // The vowels selected by your UI buttons
"separator": "-" // "-", "_", ".", or " " (Space)
}
```


### 2. The Output (Response)
We now send two versions of the password + metadata for your UI.
```javascript
{
"raw_passphrase": "robot-builds-rocket", // SHOW THIS FIRST (Before VowPass)
"final_passphrase": "rbt-builds-rcket", // THE RESULT (After VowPass)
"entropy": 70.1, // Calculated on the FINAL passphrase
"available_vowels": ["e", "i", "o", "u"], // Use this to ENABLE/DISABLE your buttons
"breach_count": 0, // If > 0, show RED WARNING!
"zxcvbn_score": 4, // 0-4 Scale (4 is best)
"crack_time_display": "centuries" // Show this to the user
}
```

## 🧪 Running the "Limit" Tests
We have a test suite that checks everything: the logic, the security filters, and the NIST connection.
To run it:
```bash
pytest tests.py
```
* Green Lines: Everything is perfect.
* Red Lines: Something is broken (check the error message).
