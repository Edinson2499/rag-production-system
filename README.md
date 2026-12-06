# RAG Production System

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-RAG-1C3C3C)](https://www.langchain.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

API de recuperación aumentada por generación (RAG) para consultar manuales técnicos, guías operativas y bases de conocimiento de soporte. Su objetivo es convertir documentos dispersos en respuestas trazables, sin inventar procedimientos ni ejecutar acciones remotas.

## Problema que resuelve

Los equipos de soporte pierden tiempo buscando códigos de error, procedimientos y páginas específicas entre numerosos documentos. Este proyecto ofrece:

- Ingesta de PDF, TXT y Markdown.
- Chunking con superposición para conservar contexto.
- Búsqueda semántica con pgvector y búsqueda exacta con BM25.
- Respuestas restringidas al conocimiento documentado.
- Citas con nombre de archivo y página.
- Fallback automático al soporte Nivel 2.
- Operación completamente consultiva: no ejecuta SSH ni comandos.

## Arquitectura

```mermaid
flowchart LR
    U[Usuario o cliente] -->|PDF/TXT/Markdown| API[FastAPI]
    U -->|Pregunta| API

    API -->|PyPDFLoader y splitter| ETL[ETL documental]
    ETL -->|Chunks + metadata| EMB[text-embedding-3-small]
    EMB -->|Vectores| PG[(PostgreSQL + pgvector)]
    ETL -->|Texto indexado| BM25[BM25 en PostgreSQL]

    API -->|Consulta híbrida| RET[EnsembleRetriever]
    RET --> PG
    RET --> BM25
    RET --> CTX[Contexto recuperado]

    CTX --> LLM[gpt-4o-mini]
    LLM -->|Respuesta restrictiva| API
    API -->|answer + source + page| U

    subgraph Guardrails
        PROMPT[Prompt de dominio]
        FALLBACK[Escalamiento Nivel 2]
    end

    PROMPT --> LLM
    RET --> FALLBACK
```

### Flujo de consulta

1. El usuario envía una pregunta al endpoint `/api/v1/query`.
2. LangChain ejecuta recuperación vectorial y BM25.
3. El sistema combina ambos resultados con pesos definidos.
4. Si la relevancia es insuficiente, devuelve el fallback Nivel 2 sin llamar al modelo.
5. El modelo genera una respuesta únicamente con el contexto recuperado.
6. La API devuelve la respuesta y las citas asociadas.

## Tecnologías

| Capa | Tecnología | Uso |
| --- | --- | --- |
| API | FastAPI / Pydantic | Validación y documentación OpenAPI |
| RAG | LangChain | Chunking, retriever híbrido y generación |
| Vectores | PostgreSQL + pgvector | Persistencia semántica |
| Palabras exactas | BM25 | Códigos de error e identificadores |
| Embeddings | OpenAI `text-embedding-3-small` | Representación vectorial |
| Generación | OpenAI `gpt-4o-mini` | Respuesta controlada |
| Contenedores | Docker Compose | API y base de datos reproducibles |
| Evaluación | Ragas | Faithfulness y Answer Relevance |

## Inicio local en 3 comandos

Requisitos: Docker Desktop o Docker Engine con Compose y una clave de OpenAI.

```powershell
Copy-Item .env.example .env
$env:OPENAI_API_KEY = "tu-clave-openai"
docker compose up --build
```

Servicios disponibles:

- API y documentación Swagger: <http://localhost:8000/docs>
- Estado general: <http://localhost:8000/api/v1/health>
- Estado de PostgreSQL: <http://localhost:8000/api/v1/health/database>

## Ejemplos de uso

### 1. Ingerir documentación

`/api/v1/ingest` es el endpoint principal; `/api/v1/documents` es un alias compatible.

```powershell
curl.exe -X POST http://localhost:8000/api/v1/ingest `
  -F "file=@data/manual_terminal_pos.md"
```

Respuesta esperada:

```json
{
  "filename": "manual_terminal_pos.md",
  "chunks_indexed": 4
}
```

### 2. Consultar manuales

```powershell
curl.exe -X POST http://localhost:8000/api/v1/query `
  -H "Content-Type: application/json" `
  -d '{\"question\":\"¿Qué significa el error 404 en una terminal POS?\"}'
```

Respuesta esperada:

```json
{
  "answer": "El error 404 indica que el servicio de autorización no respondió desde el endpoint configurado.\n\nFuentes: manual_terminal_pos.md, pág. 1.",
  "citations": [
    {
      "source": "manual_terminal_pos.md",
      "page": 1
    }
  ]
}
```

### 3. Verificar el fallback

```powershell
curl.exe -X POST http://localhost:8000/api/v1/query `
  -H "Content-Type: application/json" `
  -d '{\"question\":\"¿Cómo configuro mi salario mensual?\"}'
```

El sistema debe rechazar consultas fuera del dominio o indicar que la evidencia no está documentada y escalar al Nivel 2.

### Capturas

- Documentación interactiva Swagger: abre `/docs`.
- Respuesta con citas: usa el ejemplo anterior en Swagger o desde PowerShell.
- Health check: abre `/api/v1/health/database`.

Las demostraciones visuales pueden añadirse en `docs/images/` y enlazarse aquí como GIF o PNG capturado después de subir el corpus real.

## Alcance y guardrails

- Solo responde sobre soporte técnico e incidencias operativas.
- Responde con evidencia recuperada; no debe afirmar haber ejecutado acciones.
- Si no hay contexto suficiente, devuelve el fallback exacto de Nivel 2.
- Rechaza temas ajenos al soporte técnico.
- Los archivos admitidos son PDF, TXT y Markdown, con un máximo de 10 MiB.
- No incluye autenticación ni límites por usuario: mantener privado o protegerlo con TLS, autenticación y rate limiting antes de publicar.

## Evaluación

El [notebook Ragas](./notebooks/ragas_evaluation.ipynb) contiene 18 preguntas de prueba y calcula:

- **Faithfulness:** mide si la respuesta está respaldada por el contexto recuperado.
- **Answer Relevance:** mide si la respuesta realmente satisface la pregunta.

Ejecuta el notebook después de indexar el corpus y levantar la API.

```text
Repite la evaluación al cambiar:
- chunk size o overlap;
- modelos de embedding;
- pesos del EnsembleRetriever;
- filtros o prompts;
- el corpus documental.
```

## Desarrollo sin contenedores

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
uvicorn app.main:app --reload
```

Para usar PostgreSQL local fuera de Docker, cambia `DATABASE_URL` por una conexión válida de pgvector.

## Despliegue en AWS EC2

La guía reproducible está disponible en [docs/deploy-ec2.md](./docs/deploy-ec2.md). Incluye Ubuntu, Docker Compose, health checks y recomendaciones de producción.

Antes de exponer públicamente el sistema:

- Cambia las contraseñas por valores secretos.
- Configura HTTPS y autenticación.
- Limita CORS, carga y consultas por usuario.
- Habilita backups de PostgreSQL y rotación de logs.
- Configura alertas para errores de PostgreSQL y OpenAI.

## Estado del cronograma

| Semana | Estado | Entregable |
| --- | --- | --- |
| 1 | Completada | FastAPI modular, PostgreSQL/pgvector y health checks |
| 2 | Completada | Ingesta, PyPDFLoader, chunks y embeddings |
| 3 | Completada | Recuperación híbrida, guardrails, fallback y citas |
| 4 | Lista para ejecutar | Ragas, Dockerfile y guía EC2 |

## Estructura

```text
rag-production-system/
├── app/
│   ├── api/          # Endpoints FastAPI
│   ├── core/         # Configuración y variables de entorno
│   ├── database/     # pgvector y persistencia de chunks
│   ├── services/     # Ingesta, LangChain y generación
│   └── utils/        # Chunking y utilidades
├── data/             # Corpus documental de ejemplo
├── docs/             # Guías de despliegue
├── notebooks/        # Evaluación Ragas
├── tests/            # Pruebas unitarias
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```
