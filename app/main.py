import math
import os
import csv
import hashlib
import uuid
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from contextlib import asynccontextmanager
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)

from .algo import (
    generate_svo_passphrase,
    apply_vowpass,
    get_vowels_in_word,
    check_pwned_status,
    assess_strength,
    log_anonymous_stats
)
from .word_loader import load_word_buckets
from .build_data import pre_compute_buckets

word_buckets = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    global word_buckets

    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(os.path.dirname(current_dir), "data")
    json_path = os.path.join(data_dir, "compiled_buckets.json")

    if not os.path.exists(json_path):
        print(">>> compiled_buckets.json missing. Auto-building data...")
        pre_compute_buckets()

    word_buckets = load_word_buckets()

    if not word_buckets or not word_buckets.get('subject'):
        print(">>> CRITICAL ERROR: Word buckets are empty!")
    else:
        print(f">>> SUCCESS: Server ready with {len(word_buckets['subject'])} subjects.")

    yield
    word_buckets.clear()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000",
                   "http://localhost:5173",
                   "https://passphrase-generator-thesis.vercel.app",
                    "https://universe-unawake-strategic.ngrok-free.dev"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GenerationRequest(BaseModel):
    user_bio: str | None = None
    vowels_to_remove: str = "ae"
    separator: str = "-"
    capitalize: bool = False
    max_length: int = 64

    @field_validator('vowels_to_remove')
    def check_vowels_not_empty(cls, v):
        return v

class GenerationResponse(BaseModel):
    raw_passphrase: str
    final_passphrase: str
    entropy: float
    concreteness_score: float
    available_vowels: list[str]
    breach_count: int
    zxcvbn_score: int
    crack_time_display: str
    participant_id: str

def calculate_entropy(passphrase: str) -> float:
    if not passphrase: return 0.0
    return round(len(passphrase) * math.log2(26), 2)

def register_participant_for_study(passphrase: str) -> str:
    participant_id = str(uuid.uuid4())
    attempt_hash = hashlib.sha256(f"{participant_id}{passphrase}".encode('utf-8')).hexdigest()

    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(os.path.dirname(current_dir), "data")
    os.makedirs(data_dir, exist_ok=True)
    file_path = os.path.join(data_dir, "participants.csv")

    file_exists = os.path.isfile(file_path)
    with open(file_path, mode='a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["Participant_ID", "Hashed_Passphrase"])
        if not file_exists:
            writer.writeheader()
        writer.writerow({"Participant_ID": participant_id, "Hashed_Passphrase": attempt_hash})

    return participant_id

class RecallRequest(BaseModel):
    participant_id: str
    attempted_passphrase: str

@app.post("/generate", response_model=GenerationResponse, operation_id="generate_new_passphrase")
@limiter.limit("100/minute")
async def generate_passphrase(request: Request, req: GenerationRequest):
    if not word_buckets:
         raise HTTPException(status_code=500, detail="Word lists not loaded yet.")

    try:
        svo_list, concreteness = generate_svo_passphrase(word_buckets, req.user_bio, req.max_length)
        subject, verb, obj = svo_list

        if req.capitalize:
            subject = subject.capitalize()
            verb = verb.capitalize()
            obj = obj.capitalize()

        raw_pass = f"{subject}{req.separator}{verb}{req.separator}{obj}"
        valid_vowels = get_vowels_in_word(raw_pass)

        mangled_obj = apply_vowpass(obj, req.vowels_to_remove)
        final_pass = f"{subject}{req.separator}{verb}{req.separator}{mangled_obj}"

        participant_id = register_participant_for_study(final_pass)

        # Return zeros for stats since we evaluate on the frontend live,
        # and officially log them only upon confirmation.
        return {
            "raw_passphrase": raw_pass,
            "final_passphrase": final_pass,
            "entropy": 0.0,
            "concreteness_score": concreteness,
            "available_vowels": valid_vowels,
            "breach_count": 0,
            "zxcvbn_score": 0,
            "crack_time_display": "Pending...",
            "participant_id": participant_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
@app.post("/verify-recall")
async def verify_recall(req: RecallRequest):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(os.path.dirname(current_dir), "data", "participants.csv")

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="No participants found.")

    attempt_hash = hashlib.sha256(f"{req.participant_id}{req.attempted_passphrase}".encode('utf-8')).hexdigest()

    with open(file_path, mode='r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["Participant_ID"] == req.participant_id:
                if row["Hashed_Passphrase"] == attempt_hash:
                    return {"success": True, "message": "Passphrase remembered perfectly!"}
                else:
                    return {"success": False, "message": "Incorrect passphrase."}

    raise HTTPException(status_code=404, detail="Participant ID not found.")

class ConfirmRequest(BaseModel):
    participant_id: str
    confirmed_passphrase: str

@app.post("/confirm")
async def confirm_passphrase(req: ConfirmRequest):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(os.path.dirname(current_dir), "data", "participants.csv")

    # 1. Evaluate the final, user-modified passphrase here
    breaches = check_pwned_status(req.confirmed_passphrase)
    strength = assess_strength(req.confirmed_passphrase)
    entropy = calculate_entropy(req.confirmed_passphrase)

    # 2. Log the accurate stats to your dataset
    log_anonymous_stats(entropy, strength['score'], breaches)

    # 3. Securely hash and save for the 7-day recall
    attempt_hash = hashlib.sha256(f"{req.participant_id}{req.confirmed_passphrase}".encode('utf-8')).hexdigest()

    rows = []
    if os.path.exists(file_path):
        with open(file_path, mode='r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

    updated = False
    for row in rows:
        if row["Participant_ID"] == req.participant_id:
            row["Hashed_Passphrase"] = attempt_hash
            updated = True
            break

    if not updated:
        rows.append({"Participant_ID": req.participant_id, "Hashed_Passphrase": attempt_hash})

    with open(file_path, mode='w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=["Participant_ID", "Hashed_Passphrase"])
        writer.writeheader()
        writer.writerows(rows)

    return {"success": True, "message": "Passphrase securely locked in."}
