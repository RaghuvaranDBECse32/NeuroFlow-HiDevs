"""Check a NeuroFlow HTTP health endpoint without changing remote state."""
import argparse
import json
import urllib.error
import urllib.request


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="Base URL, for example http://127.0.0.1:8000")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args()
    request = urllib.request.Request(args.url.rstrip("/") + "/health")
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
            print(json.dumps({"status_code": response.status, "body": body}, indent=2))
            return 0 if response.status == 200 else 1
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        print(f"health check failed: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
