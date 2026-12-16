# Image unique : interface React construite + API Python.
FROM node:22-slim AS front
WORKDIR /front
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npx tsc -b && npx vite build --outDir /static

FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY lawyertool/ lawyertool/
COPY --from=front /static lawyertool/web/static
RUN pip install --no-cache-dir '.[web,ia]'
ENV LAWYERTOOL_DATA=/data
VOLUME /data
EXPOSE 8000
USER 1000
CMD ["lawyertool", "web", "serve", "--hote", "0.0.0.0", "--port", "8000"]
