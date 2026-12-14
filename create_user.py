import sys
from app.db import init_db, get_conn
from app.auth import generate_api_key, hash_key

init_db()
username = sys.argv[1]
key = generate_api_key()

conn = get_conn()
conn.execute("INSERT INTO users (username, key_hash) VALUES (?, ?)", (username, hash_key(key)))
conn.commit()
conn.close()

print(f"User: {username}")
print(f"API key (save it now, it won't be shown again): {key}")