# Image for hosting the whole app (API + UI) in one container.
FROM python:3.11-slim

# Hugging Face Spaces runs containers as user 1000
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" \
    PYTHONUNBUFFERED=1
WORKDIR /home/user/app

# Install dependencies first so Docker can cache this layer
COPY --chown=user requirements.txt ./requirements.txt
COPY --chown=user frontend/requirements.txt ./frontend/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt -r frontend/requirements.txt

COPY --chown=user . .

# 7860 is the port Spaces exposes; the API stays internal on 8000
EXPOSE 7860
CMD ["bash", "deploy/start.sh"]
