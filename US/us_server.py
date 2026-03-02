from flask import Flask, request, Response
import socket
import requests

app = Flask(__name__)

def dns_query(as_ip: str, as_port: int, hostname: str, timeout: float = 2.0) -> str:
  
    msg = f"TYPE=A\nNAME={hostname}\n".encode("utf-8")

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(timeout)
    try:
        s.sendto(msg, (as_ip, as_port))
        data, _ = s.recvfrom(4096)
    finally:
        s.close()

    text = data.decode("utf-8", errors="replace").strip()
    
    value_ip = None
    for line in text.splitlines():
        parts = line.split()
        for p in parts:
            if p.startswith("VALUE="):
                value_ip = p.split("=", 1)[1].strip()
                break
        if value_ip is not None:
            break

    if not value_ip:
        raise ValueError(f"DNS response missing VALUE field: {text}")

    return value_ip

@app.route("/fibonacci", methods=["GET"])
def fibonacci():
  
    hostname = request.args.get("hostname")
    fs_port = request.args.get("fs_port")
    number = request.args.get("number")
    as_ip = request.args.get("as_ip")
    as_port = request.args.get("as_port")

  
    if not all([hostname, fs_port, number, as_ip, as_port]):
        return Response("Missing required query parameters", status=400, mimetype="text/plain")

    try:
        fs_port_i = int(fs_port)
        as_port_i = int(as_port)
        n = int(number)
    except ValueError:
        return Response("Bad parameter format (fs_port/as_port/number must be integers)", status=400, mimetype="text/plain")

  
    try:
        fs_ip = dns_query(as_ip=as_ip, as_port=as_port_i, hostname=hostname)
    except Exception as e:
        return Response(f"DNS query failed: {e}", status=500, mimetype="text/plain")


    try:
        url = f"http://{fs_ip}:{fs_port_i}/fibonacci"
        r = requests.get(url, params={"number": n}, timeout=3)
    except Exception as e:
        return Response(f"Failed to reach FS: {e}", status=500, mimetype="text/plain")

    
    if r.status_code != 200:
        status = 400 if r.status_code == 400 else 500
        return Response(r.text, status=status, mimetype="text/plain")

    return Response(r.text.strip(), status=200, mimetype="text/plain")

if __name__ == "__main__":
    
    app.run(host="0.0.0.0", port=8080, debug=False)
