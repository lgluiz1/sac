FROM python:3.11-slim

# Evita arquivos .pyc e buffer de log
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Dependências do sistema para MariaDB e builds
RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    default-libmysqlclient-dev \
    libmariadb-dev \
    libmariadb-dev-compat \
    pkg-config \
    python3-dev \
    libjpeg-dev \
    zlib1g-dev \
    libpq-dev \
    graphviz \
    libgraphviz-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia dependências Python
COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copia projeto
COPY . .

# Porta do Daphne
EXPOSE 8076

# Comando padrão
CMD ["daphne", "-b", "0.0.0.0", "-p", "8076", "core.asgi:application"]