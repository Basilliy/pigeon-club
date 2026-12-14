FROM python:3.14.11-slim-trixie AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY pigeon/ pigeon/
COPY simulator/ simulator/
# COPY keeps the modes of the working folder, and those depend on the umask of whoever cloned it.
# Normalize them: files 644, directories 755, owner root. `nobody` can read everything, write nothing.
RUN chmod -R u=rwX,go=rX /srv
USER nobody
EXPOSE 8080
CMD ["python", "-m", "pigeon"]

FROM runtime AS test
USER root
COPY requirements-test.txt pyproject.toml ./
RUN pip install --no-cache-dir --only-binary=:all: -r requirements-test.txt
COPY tests/ tests/
RUN chmod -R u=rwX,go=rX /srv
USER nobody
CMD ["pytest"]
