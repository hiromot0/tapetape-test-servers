# Generates the test library: Python + Pillow for the covers, ffmpeg for the tones, Noto CJK for the Japanese/Chinese titles
FROM python:3.12-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg fonts-noto-cjk \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir pillow==11.3.0
COPY make-library.py /make-library.py
ENTRYPOINT ["python3", "/make-library.py"]
