# One worker with threads keeps Prometheus counters in a single process.
# Scale by adding pods or containers, not workers.
bind = "0.0.0.0:8000"
workers = 1
threads = 8
timeout = 30
worker_tmp_dir = "/dev/shm"  # noqa: S108  Works with a read-only root filesystem.
control_socket_disable = True
