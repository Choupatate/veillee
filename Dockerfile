FROM python:3.12-slim

# The release tag, so a family can say which version they are running when
# something goes wrong. `dev` for anyone building this themselves — which
# is honest: an image built from a working tree is not a release.
ARG VERSION=dev
ENV STORYBOOK_VERSION=$VERSION

WORKDIR /app
# ffmpeg converts uploaded videos to an MP4 every browser plays (F74). A
# Debian package, not a wheel: nothing is compiled, on amd64 or arm64.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home --shell /usr/sbin/nologin storybook \
    && mkdir -p /data/stories \
    && chown -R storybook:storybook /app /data/stories

ENV STORYBOOK_STORIES_DIR=/data/stories
ENV PORT=5011
VOLUME ["/data/stories"]
EXPOSE 5011

USER storybook

CMD ["python", "serve.py"]
