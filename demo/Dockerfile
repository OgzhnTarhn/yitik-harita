# Demo imaji: modelleri kaynagindan alip ONNX'e cevirir, arayuzu derler, ikisini Python sunucusuyla birlestirir
FROM python:3.13-slim AS modeller
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.11.0 torchvision \
    && pip install --no-cache-dir numpy==2.5.5 opencv-python-headless==5.1.0.95 rasterio pyproj scipy \
        onnx==1.24.0 onnxruntime==1.32.0 kornia==0.10.0 \
    && pip install --no-cache-dir --no-deps git+https://github.com/cvg/LightGlue.git@5a650c444718caffc2669dc0094cde908f42dd73
WORKDIR /is
COPY src src
COPY scripts/onnx_aktar.py scripts/
RUN PYTHONPATH=src python scripts/onnx_aktar.py /modeller

FROM node:22-slim AS arayuz
WORKDIR /arayuz
COPY arayuz/package.json arayuz/package-lock.json ./
RUN npm ci
COPY arayuz .
RUN rm -rf public/veri && npm run build

FROM python:3.13-slim AS sunucu
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /uygulama
COPY pyproject.toml uv.lock README.md ./
COPY src src
RUN uv sync --locked --no-dev --no-cache
COPY scripts scripts
COPY --from=modeller /modeller /modeller
COPY --from=arayuz /arayuz/out /arayuz
COPY demo/paket /paket
RUN useradd --system --uid 10001 yitik
USER yitik
EXPOSE 8080
ENTRYPOINT ["/uygulama/.venv/bin/python", "scripts/demo_sunucu.py"]
CMD ["/paket", "--arayuz", "/arayuz", "--motor", "http://motor:8090", "--motor-harita", "/ortak/harita", \
     "--modeller", "/modeller", "--adres", "0.0.0.0"]
