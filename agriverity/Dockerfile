FROM python:3.12-slim

WORKDIR /srv/agriverity

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN mkdir -p data/uploads

ENV DATABASE_URL=sqlite:///./data/agriverity.db
ENV UPLOADS_DIR=/srv/agriverity/data/uploads
ENV ENVIRONMENT=development
ENV AUTH_ENABLED=true
ENV STELLAR_NETWORK=testnet
ENV STELLAR_RPC_URL=https://soroban-testnet.stellar.org
ENV STELLAR_HORIZON_URL=https://horizon-testnet.stellar.org

EXPOSE 8000

CMD ["sh", "-c", "python scripts/seed_demo.py && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
