# For more information, please refer to https://aka.ms/vscode-docker-python
FROM python:3.12-slim-bookworm

RUN apt update -y && apt install -y lilypond

# Keeps Python from generating .pyc files in the container
ENV PYTHONDONTWRITEBYTECODE 1

# Turns off buffering for easier container logging
ENV PYTHONUNBUFFERED 1

WORKDIR /app
COPY . /app

# Install pip requirements
RUN python -m pip install --no-cache-dir .

# # Switching to a non-root user, please refer to https://aka.ms/vscode-docker-python-user-rights
RUN useradd appuser && chown -R appuser /app
USER appuser

# # During debugging, this entry point will be overridden. For more information, please refer to https://code.visualstudio.com/docs/containers/quickstart-python#_gunicorn-modifications-for-django-and-flask-apps
# CMD ["python", "app.py"]
CMD ["python3", "-m", "unittest", "discover", "-p", "*Test.py", "-v"]
