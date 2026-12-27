FROM python:3.11-slim

WORKDIR /app

# Copia dependências primeiro para aproveitar o cache de camadas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY app.py .

# Cria usuário não-root e ajusta permissões do diretório de trabalho
RUN useradd -m -u 10001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080

CMD ["python3", "app.py"]