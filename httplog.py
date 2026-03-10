#!/usr/bin/env python3
"""httplog - HTTP request logger and inspector server.

One file. Zero deps. See every request.

Usage:
  httplog.py                           → log all requests on :9000
  httplog.py -p 8080                   → custom port
  httplog.py --body                    → also log request bodies
  httplog.py --save requests.jsonl     → save requests to file
  httplog.py --respond 201 '{"ok":1}'  → custom response
"""

import argparse
import json
import os
import sys
import time
from http.server import HTTPServer, BaseHTTPRequestHandler


class LogHandler(BaseHTTPRequestHandler):
    log_body = False
    save_file = None
    resp_status = 200
    resp_body = '{"status":"logged"}'

    def handle_any(self):
        ts = time.strftime("%H:%M:%S")
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len).decode(errors="replace") if content_len else ""

        entry = {
            "time": ts,
            "method": self.command,
            "path": self.path,
            "headers": dict(self.headers),
        }
        if body and self.log_body:
            entry["body"] = body[:10000]

        # Console output
        print(f"\n  [{ts}] {self.command} {self.path}")
        for k, v in self.headers.items():
            if k.lower() not in ("host", "user-agent", "accept", "connection"):
                print(f"    {k}: {v}")
        if self.headers.get("Content-Type"):
            print(f"    Content-Type: {self.headers['Content-Type']}")
        if body and self.log_body:
            preview = body[:200]
            print(f"    Body: {preview}")

        # Save to file
        if self.save_file:
            with open(self.save_file, "a") as f:
                f.write(json.dumps(entry) + "\n")

        # Respond
        self.send_response(self.resp_status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()
        self.wfile.write(self.resp_body.encode())

    do_GET = handle_any
    do_POST = handle_any
    do_PUT = handle_any
    do_PATCH = handle_any
    do_DELETE = handle_any
    do_OPTIONS = handle_any
    do_HEAD = handle_any

    def log_message(self, format, *args):
        pass  # suppress default logging


def main():
    p = argparse.ArgumentParser(description="HTTP request logger")
    p.add_argument("-p", "--port", type=int, default=9000)
    p.add_argument("--body", action="store_true", help="Log request bodies")
    p.add_argument("--save", help="Save requests to JSONL file")
    p.add_argument("--respond", nargs=2, metavar=("STATUS", "BODY"), help="Custom response")
    p.add_argument("--bind", default="0.0.0.0")
    args = p.parse_args()

    LogHandler.log_body = args.body
    LogHandler.save_file = args.save
    if args.respond:
        LogHandler.resp_status = int(args.respond[0])
        LogHandler.resp_body = args.respond[1]

    server = HTTPServer((args.bind, args.port), LogHandler)
    print(f"📡 Logging HTTP requests on http://localhost:{args.port}")
    print(f"   Body logging: {'on' if args.body else 'off'}")
    if args.save:
        print(f"   Saving to: {args.save}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
