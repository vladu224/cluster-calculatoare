FROM python:3.12-slim
WORKDIR /code

COPY libs/auth_client /libs/auth_client
RUN pip install --no-cache-dir /libs/auth_client

COPY services/cluster/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/cluster/app ./app

CMD [ "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]