# Imagen base: Python 3.12 sobre Debian slim (liviana pero con herramientas de build disponibles)
FROM python:3.12-slim

# Instala compilador C/C++ para que llama-cpp-python compile bien DENTRO de Linux
# (esto es controlado y reproducible, a diferencia de Windows con Visual Studio)
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiamos primero solo requirements.txt para aprovechar el cache de Docker:
# si no cambian las dependencias, Docker no las reinstala en cada build
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Ahora copiamos el resto del código
COPY . .

# Puerto donde correrá la API interna del servicio de IA
EXPOSE 8001

# Comando de arranque
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
