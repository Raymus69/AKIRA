# AKIRA - Asistente Virtual Inteligente

Asistente de voz local, con reconocimiento de intenciones propio, que corre completamente en tu PC usando Docker.

## Arquitectura

```
[Windows nativo — fuera de Docker]
  services/voice_client/
    ├─ Reconocimiento de voz (Vosk)
    ├─ Detección de palabra de activación ("Akira")
    └─ Texto a voz (pyttsx3)
         │
         │ HTTP
         ▼
[Docker]
  services/api_service/  (puerto 8002)
    └─ Clasificación de intenciones (spaCy, modelo propio entrenado)
         │
         │ HTTP (si es conversación, no comando)
         ▼
  services/ai_service/   (puerto 8001)
    └─ Modelo de lenguaje (Llama 3.2 1B, vía llama-cpp-python)
```

## Requisitos previos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado y corriendo
- Python 3.12 instalado (para el cliente de voz nativo)
- Windows (por el uso de `pyttsx3` con voces SAPI5 y micrófono nativo)

## Instalación desde cero

### 1. Clona el repositorio

```powershell
git clone https://github.com/Raymus69/AKIRA.git
cd AKIRA
```

### 2. Descarga los modelos genéricos (Llama y Vosk)

Estos modelos no se versionan en Git por su peso. Hay un script que los descarga automáticamente:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\download_models.ps1
```

> Nota: el modelo de clasificación de intenciones (spaCy, `spacy_akira_ner`) SÍ está incluido en el repo, ya que es un modelo propio entrenado y es liviano.

### 3. Levanta los servicios de Docker (IA + API)

```powershell
docker compose up --build
```

Esto construye y levanta:
- `ai_service` en `http://localhost:8001` (modelo de lenguaje)
- `api_service` en `http://localhost:8002` (clasificación de intenciones + orquestación)

Puedes probar que funcionan visitando:
- http://localhost:8001/docs
- http://localhost:8002/docs

### 4. Instala las dependencias del cliente de voz (nativo, fuera de Docker)

En otra terminal:

```powershell
cd services\voice_client
py -m pip install -r requirements.txt
```

### 5. Corre el cliente de voz

```powershell
py main.py
```

Di **"Akira"** para activarlo, y luego habla normalmente.

## Comandos de voz

- **Activar:** "Akira", "Oye Akira", "Hey Akira"
- **Suspender:** "Akira descansa", "Descansa"
- **Salir:** "salir", "adiós", "chao"

## Estructura del proyecto

```
AKIRA/
├── docker-compose.yml
├── download_models.ps1
├── services/
│   ├── ai_service/       # Contenedor: modelo de lenguaje (Llama)
│   ├── api_service/      # Contenedor: intenciones (spaCy) + orquestación
│   ├── voice_client/     # Nativo: voz, wake word, TTS
│   └── system_executor/  # (En desarrollo) ejecución de comandos en el SO
├── frontend/             # (En desarrollo) interfaz web
└── docs/                 # Documentación adicional
```

## Notas de desarrollo

- Los modelos `.gguf` (Llama) y de Vosk están excluidos de Git (`.gitignore`) por su peso — usa `download_models.ps1` para obtenerlos.
- El modelo de intenciones (`spacy_akira_ner`) es propio y sí está versionado.
- Para reentrenar el modelo de intenciones, reemplaza la carpeta `services/api_service/models/spacy_akira_ner/` y reconstruye `api_service`.

## Videos de prueba
- https://www.youtube.com/shorts/Ugjjx0xm4B4
- https://youtube.com/shorts/RyVjBYFf8_I
- https://youtube.com/shorts/hn8tKRYRgxY
- https://youtu.be/D_bRv5W_bPA
