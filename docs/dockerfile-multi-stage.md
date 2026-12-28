# Single-Stage vs Multi-Stage Docker Builds

This document compares the two ways of writing a Dockerfile and explains why this project moved to a multi-stage build.

- Single-stage example: [`docs/examples/Dockerfile.single-stage`](examples/Dockerfile.single-stage)
- Multi-stage (current): [`Dockerfile`](../Dockerfile)

---

## 1. Single-stage build

A single-stage Dockerfile has **one `FROM` instruction**. Everything happens in one image: installing build tools, downloading dependencies, compiling, copying the source code, and running the app.

```dockerfile
FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0"]
```

Every instruction adds a **layer**, and every layer stays in the final image. If a step installs a compiler, downloads a large file, or creates temporary build output, that data is shipped to production even if a later step deletes it. Deleting a file in a later layer only hides it; the bytes are still in the earlier layer.

**Advantages**

- Simple to write and to read
- Easy to debug: everything is in one place
- Fine for small apps whose dependencies are all prebuilt

**Disadvantages**

- The final image contains build tools and leftovers it does not need at runtime
- Larger image: slower to push, pull and start
- Larger attack surface: every extra package is something that could have a vulnerability
- Build secrets used in a `RUN` step can be left behind in a layer

---

## 2. Multi-stage build

A multi-stage Dockerfile has **several `FROM` instructions**. Each `FROM` starts a new **stage** with a fresh filesystem. A later stage can copy selected files from an earlier one with `COPY --from=<stage>`. Only the **last stage** becomes the final image; earlier stages are thrown away.

```dockerfile
# Stage 1: build
FROM python:3.13-slim AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install -r requirements.txt

# Stage 2: run
FROM python:3.13-slim AS runtime
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0"]
```

The typical split is:

| Stage | Contains | Shipped? |
|---|---|---|
| **builder** | Compilers, headers, package managers, build caches, source of native extensions | No |
| **runtime** | The base image, the installed dependencies, the app code | Yes |

**Advantages**

- **Smaller images.** Build tools and temporary files never reach the final image.
- **Better security.** Fewer packages in production means fewer possible vulnerabilities, and build-time secrets stay in the discarded stage.
- **Clear separation.** "How to build" and "how to run" are separate and easy to change independently.
- **Flexible base images.** The builder can use a full image with compilers while the runtime uses a minimal one (slim, distroless).
- **Several targets from one file.** `docker build --target builder` can produce a development or test image from the same Dockerfile.

**Disadvantages**

- Slightly longer and more complex Dockerfile
- You must know exactly which files the runtime needs; a missing `COPY --from` causes errors only at runtime
- Debugging the runtime image is harder if it has no shell or tools

---

## 3. Side-by-side comparison

| Aspect | Single-stage | Multi-stage |
|---|---|---|
| Number of `FROM` | One | Two or more |
| Build tools in final image | Yes | No |
| Final image size | Larger | Smaller (big gain when compiling) |
| Attack surface | Larger | Smaller |
| Leftover build secrets | Possible | Stay in the discarded stage |
| Dockerfile complexity | Low | Medium |
| Layer caching | Good | Good, and each stage caches separately |
| Different base for build and run | No | Yes |
| Several targets (dev, test, prod) | No | Yes (`--target`) |
| Best for | Prototypes, simple apps | Production images |

---

## 4. How this project uses it

The current [`Dockerfile`](../Dockerfile) has two stages:

**`builder` stage**

1. Creates a virtual environment in `/opt/venv`.
2. Installs `requirements.txt` into it.
3. Compiles the translation files (`.po` to `.mo`) with Babel.

**`runtime` stage**

1. Starts again from a clean `python:3.13-slim`.
2. Creates a non-root user (`uid 10001`).
3. Copies **only** `/opt/venv` and the compiled translations from the builder, plus the app code.
4. Adds a `HEALTHCHECK` and uses `entrypoint.sh` as the `ENTRYPOINT`.

Copying a virtual environment is the standard way to move Python dependencies between stages: everything the app needs is in one folder, and nothing else from the builder comes along.

### Measured result

Both Dockerfiles are built by the CI pipeline on every push, and the sizes are written to the run summary:

| Build | Image size |
|---|---|
| Single-stage (`docs/examples/Dockerfile.single-stage`) | 86 MB |
| Multi-stage, first attempt (venv with its own pip) | 89 MB |
| Multi-stage, final (`Dockerfile`, venv without pip) | 86 MB |

The final multi-stage image is **the same size** as the single-stage one. Sizes are measured by the `docker` job of the CI/CD pipeline with `docker image inspect`.

### Lesson learned: multi-stage does not shrink an image by itself

The first multi-stage version of the Dockerfile produced a **bigger** image than the single-stage one. The builder created the virtual environment with `python -m venv /opt/venv`, which puts a full copy of pip inside the venv. That venv was copied to the runtime stage, but the runtime base image already contains pip, so pip ended up in the final image twice.

The fix was to create the venv with `--without-pip` and let the builder's own pip install into it with `pip install --python /opt/venv/bin/python`. Measuring the result in CI, instead of assuming it, is what revealed the problem.

### Why the gain is small in this project, and why it is still worth it

All dependencies of this project (`bcrypt`, `psycopg[binary]`, `cryptography`, and others) are published as **prebuilt wheels**, so no compiler is ever installed, even in the single-stage build. With nothing to compile, there are almost no build leftovers to remove, so both images end up close in size.

The gain becomes large as soon as a dependency must be compiled: the single-stage image would then carry `gcc`, Python headers and build files (often 200 to 400 MB), while the multi-stage image would not. The multi-stage structure is already in place for that, and today it already gives a clear separation between building and running, a runtime stage without build steps, and a single place to add build tools without shipping them.

---

## 5. Other Dockerfile best practices used in this project

| Practice | Why |
|---|---|
| `python:3.13-slim` base | Much smaller than the full image, but still has a shell for debugging |
| Pinned versions in `requirements.txt` | The same image every time; no surprise upgrades |
| Copy `requirements.txt` before the code | Changing code does not reinstall all packages (layer caching) |
| `.dockerignore` | Keeps `.git`, `.env`, the local database, tests and docs out of the image |
| `PIP_NO_CACHE_DIR=1` | No pip download cache inside the image |
| `PYTHONDONTWRITEBYTECODE=1` | No `.pyc` files written at runtime |
| `PYTHONUNBUFFERED=1` | Logs appear immediately in `docker logs` |
| Non-root user | Limits damage if the app is compromised |
| `HEALTHCHECK` | Docker and the platform know when the app is unhealthy |
| `ENTRYPOINT` script with `exec` | Migrations before start; clean shutdown on stop signals |
| No secrets in the image | All secrets come from environment variables at runtime |

---

## 6. Summary

A **single-stage** build is simple but ships everything used to build the app. A **multi-stage** build separates building from running and ships only what the app needs at runtime, which gives smaller, safer images.

For production images, multi-stage builds are the recommended default. In this project both images end up the same size, because every dependency is a prebuilt wheel and there is nothing to compile. The measurement also showed that multi-stage is not automatically smaller: the first attempt was 3 MB bigger until pip was kept out of the copied virtual environment. The build is now structured to stay small and safe when compiled dependencies are added.

## References

- Docker documentation: *Multi-stage builds* — https://docs.docker.com/build/building/multi-stage/
- Docker documentation: *Building best practices* — https://docs.docker.com/build/building/best-practices/
- Docker documentation: *Dockerfile reference* — https://docs.docker.com/reference/dockerfile/
