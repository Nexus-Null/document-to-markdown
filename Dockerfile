FROM apify/actor-python:3.13
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
# Modelle (Layout + Tabellen) ins Image, damit kein Lauf sie neu laden muss
ENV DOCLING_ARTIFACTS_PATH=/opt/docling-models HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4
RUN HF_HUB_OFFLINE=0 docling-tools models download layout tableformer -o /opt/docling-models
COPY . ./
RUN python -m compileall -q src/
CMD ["python3", "-m", "src"]
