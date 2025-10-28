FROM astral/uv:0.9.4-python3.14-bookworm-slim@sha256:a9cceaa484b002f06f730b886f61172622589ccdf3ccfa801346aa0fb222fb39

ENV UV_SYSTEM_PYTHON=1

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project

ADD . /app


RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --compile-bytecode

CMD ["uv", "run", "-m", "src"]