# Despliegue en AWS EC2

1. Cree una instancia Ubuntu 24.04 con al menos 2 vCPU y 4 GB de RAM.
2. Abra los puertos 22 desde su IP administrativa y 8000 desde el balanceador o red autorizada.
3. Instale Docker y Docker Compose:

   ```bash
   sudo apt-get update
   sudo apt-get install -y docker.io docker-compose-v2
   sudo usermod -aG docker ubuntu
   ```

4. Copie el repositorio a la instancia y cree `.env` desde `.env.example`.
5. Configure una clave real de OpenAI y una contraseña PostgreSQL distinta de la de desarrollo.
6. Inicie el servicio:

   ```bash
   docker compose up -d --build
   docker compose ps
   curl http://localhost:8000/api/v1/health
   curl http://localhost:8000/api/v1/health/database
   ```

Para producción, coloque una instancia como FastAPI detrás de Nginx o un Application Load Balancer con HTTPS. Habilite backups de PostgreSQL y autorización de la API antes de exponerla públicamente. Añada alarmas para disponibilidad, latencia y errores OpenAI/PostgreSQL.
