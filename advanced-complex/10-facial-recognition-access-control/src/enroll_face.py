"""
Enroll a new face into the access-control system.

Usage:
    python3 enroll_face.py --name "Alice" --image alice.jpg

Also callable programmatically from api_server.py's /api/enroll endpoint.
"""
import argparse
import pickle
import sqlite3

import face_recognition

import config


def init_users_db():
    conn = sqlite3.connect(config.USERS_DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            name TEXT PRIMARY KEY, embedding BLOB NOT NULL
        )
    """)
    conn.commit()
    return conn


def enroll(name: str, image_path: str) -> bool:
    image = face_recognition.load_image_file(image_path)
    encodings = face_recognition.face_encodings(image)
    if not encodings:
        print(f"No face found in {image_path}")
        return False

    embedding = encodings[0]
    conn = init_users_db()
    conn.execute(
        "INSERT OR REPLACE INTO users (name, embedding) VALUES (?, ?)",
        (name, pickle.dumps(embedding)),
    )
    conn.commit()
    conn.close()
    print(f"Enrolled '{name}' from {image_path}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--image", required=True)
    args = parser.parse_args()
    enroll(args.name, args.image)
