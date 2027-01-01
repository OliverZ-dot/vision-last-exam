FROM python:3.12-slim
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
RUN python -m pip install --no-cache-dir --timeout 120 numpy==2.2.6 scipy==1.15.3 pillow==11.3.0
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
