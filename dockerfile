#use python image
FROM python:3.12-slim
#install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
#set working dierectory
WORKDIR /app

#copy dependency file
COPY pyproject.toml uv.lock ./

#install dependency 
RUN uv sync --frozen --no-dev --no-install-project

#copy application code
COPY . .

#activate porject environment
ENV PATH="/app/.venv/bin:$PATH"

#expose port 
EXPOSE 8000

# Start FastAPI

CMD ["fastapi", "run", "main.py", "--host", "0.0.0.0", "--port", "8000"]