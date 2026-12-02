# The image AIDEV runs this project's suites in. AIDEV builds it itself on the
# followed base of .aidev/project.yaml (`environment.base`: common-ci-configuration's
# node-test-tools at its moving `develop` tag), passing that tag's current digest as
# BASE_IMAGE, so Node and pnpm are the versions ccc's docker-bake.hcl defines; this
# repository pins neither. The build context is the checkout, narrowed by
# Dockerfile.dockerignore to the files below. Suites run with `--network none`, so
# everything an install and the Playwright suite need is in the image:
#   - a pnpm store filled from pnpm-lock.yaml (`pnpm fetch`);
#   - the Chromium build of the locked Playwright version, in /opt (the base image
#     has its system dependencies; CI's `pretest` runs `playwright install chromium`);
#   - the npm-common-config submodule as checked out, in /opt, which
#     .aidev/pnpm-deps.sh copies into a checkout whose submodule isn't initialised
#     (.npmrc, pnpm-workspace.yaml and the tsconfig base are symlinks into it).
# See .aidev/README.md.
ARG BASE_IMAGE
FROM ${BASE_IMAGE}

USER root
ENV HOME=/tmp \
    npm_config_store_dir=/opt/pnpm-store \
    PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers \
    HUSKY=0 \
    DO_NOT_TRACK=1 \
    NPM_CONFIG_UPDATE_NOTIFIER=false

COPY npm-common-config/ /opt/npm-common-config/
COPY package.json pnpm-lock.yaml /tmp/pnpm-fetch/
COPY packages/blog-logic/package.json /tmp/pnpm-fetch/packages/blog-logic/
# The checkout's .npmrc and pnpm-workspace.yaml are symlinks into the submodule, which
# COPY would bring in as links: take their targets. A context whose submodule is not
# initialised has an empty npm-common-config/, and the image would lack the catalogs.
RUN if [ ! -f /opt/npm-common-config/pnpm-config/pnpm-workspace.yaml ] || [ ! -f /opt/npm-common-config/pnpm-config/.npmrc ]; then \
        echo "the build context has no npm-common-config submodule: git submodule update --init npm-common-config" >&2; \
        exit 1; \
    fi \
    && cp /opt/npm-common-config/pnpm-config/.npmrc /opt/npm-common-config/pnpm-config/pnpm-workspace.yaml /tmp/pnpm-fetch/
# Three layers (the pnpm store, Chromium's headless shell, Chromium): as one layer it
# is too big to push before a registry upload times out. Each later layer installs a
# throwaway node_modules by copying, as hardlinks would bring the store files into it.
RUN cd /tmp/pnpm-fetch \
    && node --version && pnpm --version \
    && pnpm fetch \
    && chmod -R a+rwX /opt/pnpm-store /opt/npm-common-config
RUN cd /tmp/pnpm-fetch \
    && pnpm install --offline --frozen-lockfile --ignore-scripts --package-import-method=copy \
    && node_modules/.bin/playwright install --only-shell chromium \
    && rm -rf node_modules \
    && chmod -R a+rwX /opt/pw-browsers
RUN cd /tmp/pnpm-fetch \
    && pnpm install --offline --frozen-lockfile --ignore-scripts --package-import-method=copy \
    && node_modules/.bin/playwright install --no-shell chromium \
    && cd / && rm -rf /tmp/pnpm-fetch \
    && find /opt/pw-browsers ! -perm -a+rw -exec chmod a+rwX {} +
