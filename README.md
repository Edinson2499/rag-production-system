# RAG Production System

API consultiva de soporte técnico construida con FastAPI, LangChain, OpenAI y PostgreSQL/pgvector. Combina recuperación semántica y BM25, y añade citas con archivo y página.

## Alcance y límites

- Solo responde consultas de soporte técnico e incidencias operativas, usando el material indexado.
- Si no encuentra evidencia suficiente, devuelve: **“No tengo información documentada sobre este incidente. Por favor, escala el ticket al Nivel 2 de soporte.”**
- No se conecta por SSH, no ejecuta comandos ni modifica sistemas.
- Las instrucciones de dominio y evidencia se aplican al prompt del modelo; para un despliegue crítico, compleméntalas con controles de acceso, monitoreo y evaluación de respuestas.
- La API de esta base no incluye autenticación ni límites por usuario; mantenla en una red privada o añade esos controles antes de exponerla públicamente.

## Requisitos

- Docker y Docker Compose
- Una clave de API de OpenAI (para embeddings y generación)

## Ejecución local con Docker

1. Copia `.env.example` a `.env` y configura `OPENAI_API_KEY`.
2. Ejecuta `docker compose up --build`.
3. Abre `http://localhost:8000/docs`; la API queda disponible bajo `/api/v1`.

El endpoint `/api/v1/health` no requiere credenciales. PostgreSQL guarda los vectores y el corpus de chunks usado para BM25.

## Uso de la API

Sube un documento PDF, TXT o Markdown (PDF conserva páginas; TXT/Markdown se registran como página 1):

```powershell
curl.exe -X POST http://localhost:8000/api/v1/documents `
  -F "file=@manual.pdf"
```

Consulta la base de conocimiento:

```powershell
curl.exe -X POST http://localhost:8000/api/v1/query `
  -H "Content-Type: application/json" `
  -d '{"question":"¿Qué significa el error 404?"}'
```

La respuesta incluye `answer` y `citations` (`source` y `page`). Solo se admiten archivos de hasta 10 MiB por defecto.

## Desarrollo local

Con Python 3.12 y PostgreSQL con pgvector disponibles:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL = "postgresql+psycopg://rag:rag@localhost:5432/rag"
$env:OPENAI_API_KEY = "..."
uvicorn app.main:app --reload
pytest
```

La búsqueda BM25 recompone el índice desde los chunks persistidos en PostgreSQL en cada consulta; es adecuada para un prototipo y corpus moderados. Para corpus grandes, conviene migrar la recuperación léxica a un índice dedicado y medir la calidad/costo con un conjunto de evaluación (por ejemplo, Ragas).

## Estructura

```text
app/
  api/          Endpoints de FastAPI
  core/         Configuración por variables de entorno
  database/     PGVector y repositorio de chunks
  services/     Ingesta y recuperación/generación
  utils/        Chunking con separadores por párrafo y encabezados
tests/          Pruebas unitarias
data/           Espacio local para documentos; no se versionan documentos
```
