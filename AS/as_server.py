
import os
import json
import re
import socket
from typing import Dict, Tuple

HOST = "0.0.0.0"
PORT = 53533

DB_DIR = "/data"
DB_FILE = os.path.join(DB_DIR, "dns_records.json")


def _ensure_db_dir():
    os.makedirs(DB_DIR, exist_ok=True)


def _load_db() -> Dict[str, Dict[str, str]]:
    _ensure_db_dir()
    if not os.path.exists(DB_FILE):
        return {}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_db(db: Dict[str, Dict[str, str]]):
    _ensure_db_dir()
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f)


def _parse_message(msg: str) -> Tuple[str, str, str, int]:
   
    text = msg.replace("\r\n", "\n").replace("\r", "\n").strip()

    rtype = ""
    name = ""
    value = ""
    ttl = None  

    
    m = re.search(r"TYPE\s*=\s*([A-Za-z0-9]+)", text)
    if m:
        rtype = m.group(1).strip()


    m = re.search(r"NAME\s*=\s*([^\s]+)", text)
    if m:
        name = m.group(1).strip()

    
    m = re.search(r"VALUE\s*=\s*([^\s]+)", text)
    if m:
        value = m.group(1).strip()

  
    m = re.search(r"TTL\s*=\s*([0-9]+)", text)
    if m:
        ttl = int(m.group(1))

   
    if ttl is None:
        ttl = 0

    return rtype, name, value, ttl


def _format_response(rtype: str, name: str, value: str, ttl: int) -> bytes:
   
    resp = f"TYPE={rtype}\nNAME={name} VALUE={value} TTL={ttl}\n"
    return resp.encode("utf-8")


def main():
    db = _load_db()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))
    print(f"[AS] UDP server listening on {HOST}:{PORT}, db={DB_FILE}")

    while True:
        data, addr = sock.recvfrom(4096)
        msg = data.decode("utf-8", errors="ignore")
        rtype, name, value, ttl = _parse_message(msg)

        
        is_registration = ("VALUE=" in msg) and ("TTL=" in msg)

        if not rtype:
            rtype = "A"

        if not name:
            
            sock.sendto(_format_response(rtype, "", "", 0), addr)
            continue

        if is_registration:
           
            db[name] = {"value": value, "ttl": str(ttl)}
            _save_db(db)
            
            sock.sendto(_format_response(rtype, name, value, ttl), addr)
        else:
            rec = db.get(name)
            if rec:
                sock.sendto(_format_response(rtype, name, rec.get("value", ""), int(rec.get("ttl", "0"))), addr)
            else:
                sock.sendto(_format_response(rtype, name, "", 0), addr)


if __name__ == "__main__":
    main()
