import os
import signal
import subprocess
import sys
import pytest
from testcontainers.core.container import DockerContainer
from testcontainers.core.network import Network

from .common import (
    FUNDAMENTAL_PORT,
    STRATEGY_PROCESSOR_PORT,
    ensure_docker_img_exists,
    wait_for_http,
)

@pytest.fixture(scope="session")
def app_url():
    """Single session-wide setup shared across all E2E test modules."""
    host = "localhost"
    vtrade_port = "8050"
    twel_key = os.environ.get("TWEL_DATA_KEY")

    fundamental_img = "viettrann/go-fundamental:x86_64"
    strategy_processor_img = "viettrann/strategy-processor:x86_64"
    network = Network()

    ensure_docker_img_exists(strategy_processor_img)
    strategy_processor = (
        DockerContainer(strategy_processor_img)
        .with_env("TWEL_DATA_KEY", twel_key)
        .with_exposed_ports(STRATEGY_PROCESSOR_PORT)
    )

    cache_dir = os.path.abspath(os.path.join(".pytest_cache", "go-fundamental-data"))
    os.makedirs(cache_dir, exist_ok=True)
    os.chmod(cache_dir, 0o777)

    ensure_docker_img_exists(fundamental_img)
    fundamental = (
        DockerContainer(fundamental_img)
        .with_network(network)
        .with_volume_mapping(cache_dir, "/home/nonroot/data", mode="rw")
        .with_exposed_ports(FUNDAMENTAL_PORT)
    )

    with network, fundamental, strategy_processor:
        f_port = fundamental.get_exposed_port(FUNDAMENTAL_PORT)
        s_port = strategy_processor.get_exposed_port(STRATEGY_PROCESSOR_PORT)
        # go-fundamental needs ~5-20 minutes on cold start to sync SEC bulk data
        wait_for_http(host, int(f_port), path="/", timeout=1800.0)
        env = {
            **os.environ,
            "FUNDAMENTAL_URL": f"http://{host}:{f_port}",
            "STRATEGY_PROCESSOR_URL": f"http://{host}:{s_port}",
        }
        process = subprocess.Popen(
            [sys.executable, "-c", f"from app import app; app.run(debug=False, port={int(vtrade_port)})"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            start_new_session=True,
        )
        try:
            wait_for_http(host, int(vtrade_port), process=process)
        except Exception:
            _stop_app(process)
            raise
        try:
            yield f"http://{host}:{vtrade_port}"
        finally:
            _stop_app(process)

def _stop_app(process: subprocess.Popen):
    if process.poll() is None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
