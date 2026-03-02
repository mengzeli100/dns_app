import os
import socket
from flask import Flask, request, Response

app = Flask(__name__)

PORT = int(os.environ.get("PORT", "9090"))
DEFAULT_TTL = 10


def send_udp_message(host: str, port: int, msg: str, timeout_sec: float = 2.0) -> str:
  
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout_sec)
    try:
        s.sendto(msg.encode("utf-8"), (host, port))
        data, _ = s.recvfrom(4096)
        return data.decode("utf-8", errors="replace")
    finally:
        s.close()


def parse_registration_body(data: dict):
 
    hostname = data.get("hostname")
    ip = data.get("ip")
    as_ip = data.get("as_ip")
    as_port = data.get("as_port")

    if not hostname or not ip or not as_ip or not as_port:
        return None

    try:
        as_port = int(as_port)
    except Exception:
        return None

    return {
        "hostname": str(hostname),
        "ip": str(ip),
        "as_ip": str(as_ip),
        "as_port": as_port,
    }, None


def fib(n: int) -> int:

    if n < 0:
        raise ValueError("n must be non-negative")
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


@app.route("/register", methods=["PUT"])
def register():
    if not request.is_json:
        return Response("Bad Request: JSON body required\n", status=400, mimetype="text/plain")

    payload = request.get_json(silent=True)
    if payload is None:
        return Response("Bad Request: invalid JSON\n", status=400, mimetype="text/plain")

    reg, err = parse_registration_body(payload)
    if err:
        return Response(f"Bad Request: {err}\n", status=400, mimetype="text/plain")

    hostname = reg["hostname"]
    ip = reg["ip"]
    as_ip = reg["as_ip"]
    as_port = reg["as_port"]

  
    msg = f"TYPE=A\nNAME={hostname} VALUE={ip} TTL={DEFAULT_TTL}\n"

    try:
        resp = send_udp_message(as_ip, as_port, msg)
    except socket.timeout:
        return Response("Gateway Timeout: no UDP response from AS\n", status=504, mimetype="text/plain")
    except Exception as e:
        return Response(f"Error contacting AS: {e}\n", status=500, mimetype="text/plain")

    if f"NAME={hostname}" in resp and "VALUE=" in resp:
        return Response("Registered\n", status=201, mimetype="text/plain")

    return Response(f"Registration failed. AS response:\n{resp}\n", status=500, mimetype="text/plain")


@app.route("/fibonacci", methods=["GET"])
def fibonacci():
    num = request.args.get("number", None)
    if num is None:
        return Response("Bad Request: number is required\n", status=400, mimetype="text/plain")

    try:
        n = int(num)
    except Exception:
        return Response("Bad Request: number must be an integer\n", status=400, mimetype="text/plain")

    if n < 0:
        return Response("Bad Request: number must be non-negative\n", status=400, mimetype="text/plain")

    try:
        val = fib(n)
    except Exception as e:
        return Response(f"Error: {e}\n", status=500, mimetype="text/plain")

    return Response(f"{val}\n", status=200, mimetype="text/plain")


if __name__ == "__main__":
  
    app.run(host="0.0.0.0", port=PORT)