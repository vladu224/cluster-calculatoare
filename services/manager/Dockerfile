FROM python:3.12-slim

# SSH executor
RUN python3 -m venv /opt/ssh-executor/venv && \
    /opt/ssh-executor/venv/bin/pip install --no-cache-dir asyncssh==2.21.0 pymongo==4.15.1
COPY services/manager/ssh-executor/ /opt/ssh-executor/
RUN chmod 0755 /opt/ssh-executor/run-with.sh
ENTRYPOINT ["/opt/ssh-executor/run-with.sh"]

# Job management
WORKDIR /code

COPY libs/auth_client /libs/auth_client
RUN pip install --no-cache-dir /libs/auth_client

COPY services/manager/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/manager/app ./app

CMD [ "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]