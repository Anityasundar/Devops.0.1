
# DevOps Health Check API

A Flask application demonstrating a practical DevOps CI pipeline.

## Endpoints

- GET /       - Application information
- GET /health - Application health
- GET /ready  - Readiness status

## Technologies

- Python
- Flask
- Docker
- Jenkins
- GitHub
- Docker Hub
- AWS EC2

## Run locally

pip install -r requirements.txt

python -m flask --app app:create_app run --host=0.0.0.0 --port=5000

## Run tests

python3 -m unittest discover -s tests -v

## Build Docker image

docker build -t devops-health-check:v1 .

## Run container

docker run -d -p 5000:5000 --name health-api devops-health-check:v1

## Test health endpoint

curl http://localhost:5000/health

