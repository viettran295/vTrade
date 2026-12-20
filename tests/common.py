import time
import subprocess
import docker
import urllib.error
import urllib.request
from dotenv import load_dotenv

load_dotenv()

FUNDAMENTAL_PORT = 8005
STRATEGY_PROCESSOR_PORT = 8000

def ensure_docker_img_exists(img: str):
    """
    Pull docker image if not exists
    """
    client = docker.from_env()
    try:
        client.images.get(img)
    except Exception:
        client.images.pull(img)


def wait_for_http(host: str, port: int, path: str = "/", timeout: float = 60.0, process: subprocess.Popen = None):
    """Block until an HTTP endpoint returns a non-5xx response."""
    url = f"http://{host}:{port}{path}"
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        if process and process.poll() is not None:
            stdout, stderr = process.communicate()
            out_s = stdout.decode(errors="replace") if stdout else ""
            err_s = stderr.decode(errors="replace") if stderr else ""
            raise RuntimeError(f"{process.args}: {process.returncode}.\nSTDOUT: {out_s}\nSTDERR: {err_s}")
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                if resp.status < 500:
                    return
        except urllib.error.HTTPError as e:
            if e.code < 500:
                return
            last_err = e
            time.sleep(1)
        except Exception as e:
            last_err = e
            time.sleep(1)
    if process and process.poll() is not None:
        stdout, stderr = process.communicate()
        out_s = stdout.decode(errors="replace") if stdout else ""
        err_s = stderr.decode(errors="replace") if stderr else ""
        raise RuntimeError(f"{process.args}: {process.returncode}.\nSTDOUT: {out_s}\nSTDERR: {err_s}")
    raise TimeoutError(f"{url} not ready after {timeout}s — last error: {last_err}")
