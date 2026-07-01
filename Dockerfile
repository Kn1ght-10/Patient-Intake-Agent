FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default command runs the mock REST services. The UI service overrides this
# (see docker-compose.yml) to run Streamlit against the same image.
EXPOSE 8000 8501
CMD ["python", "run_api.py"]
