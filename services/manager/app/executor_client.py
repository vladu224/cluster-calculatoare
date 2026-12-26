import json
import socket

from app.config import settings


def send_task(task_id: str) -> dict:
    message = {
        "type": "run",
        "job_id": task_id    
    }

    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(2)
        connection.connect(settings.executor_socket)
        connection.sendall((json.dumps(message) + "\n").encode())
        reply = connection.makefile().readline()

    return json.loads(reply)