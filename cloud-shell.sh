docker build -t minha-app-cloud:3403-v1 .

docker rm -f api-3403 2>/dev/null || true
docker run -d --name api-3403 -p 8080:8080 minha-app-cloud:3403-v1

sleep 2

{
  echo "=== TAG / CONTAINER ==="
  echo "IMAGE: minha-app-cloud:3403-v1"
  echo "CONTAINER: api-3403"
  echo ""
  echo "=== DOCKERFILE ==="
  cat Dockerfile
  echo ""
  echo "=== .DOCKERIGNORE ==="
  cat .dockerignore
  echo ""
  echo "=== DOCKER HISTORY (minha-app-cloud:3403-v1) ==="
  docker history --no-trunc minha-app-cloud:3403-v1
  echo ""
  echo "=== CURL /health (dentro do contêiner api-3403) ==="
  docker exec api-3403 curl -i -s http://localhost:8080/health
  echo ""
  echo ""
  echo "=== WHOAMI (docker exec api-3403 whoami) ==="
  docker exec api-3403 whoami
} > evidencias_lab3_3403.txt 2>&1

cat evidencias_lab3_3403.txt