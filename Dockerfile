FROM python:3.12-slim

WORKDIR /app

ENV FLASK_APP=app.py
ENV FLASK_DEBUG=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["gunicorn", "-b", "0.0.0.0:8000", "app:app", "--reload"]
