# FreeCAD + MCP bridge + AI agent (Claude Code or opencode) in one image.
# Build:  docker build -t cad-agent .
# Run:    docker run -it --rm -e ANTHROPIC_API_KEY -v "$PWD":/work cad-agent
FROM debian:12-slim

ARG TARGETARCH
ARG FREECAD_VERSION=26.3
ARG COOLPROP_VERSION=8.1.0
ARG ROBUST_MCP_VERSION=0.8.0
ARG ROBUST_MCP_SHA256=3c4e9099845174ac40f7f2c00bd1a14517ad10fe9d4a64aa7f730e847e143a68
ARG FASTENERS_VERSION=V0.6.04-beta
ARG FASTENERS_SHA256=fa5613f4515ea042c28e72afa01c28fa4c511f543085208791c1faeae806e895

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl bzip2 git ripgrep procps poppler-utils \
        xvfb xauth libgl1 libegl1 libglx-mesa0 libgl1-mesa-dri fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# FreeCAD from conda-forge: same recipe for arm64 and amd64. The engineering skills' Python
# packages are solved together with it, so gmsh shares FreeCAD's OpenCASCADE. CoolProp has no
# conda build that fits, so it comes from PyPI. `python` on PATH is this environment.
RUN arch=$([ "$TARGETARCH" = arm64 ] && echo linux-aarch64 || echo linux-64) \
    && curl -fsSL "https://micro.mamba.pm/api/micromamba/$arch/latest" | tar -xj -C /usr/local bin/micromamba \
    && micromamba create -y -p /opt/freecad -c conda-forge "freecad=$FREECAD_VERSION" python=3.12 \
        scipy pint scikit-fem python-gmsh ezdxf \
    && /opt/freecad/bin/pip install --no-cache-dir "CoolProp==$COOLPROP_VERSION" \
    && micromamba clean -afy \
    && rm -rf /opt/freecad/include && find /opt/freecad -name '*.a' -delete \
    && ln -s /opt/freecad/bin/python /usr/local/bin/python \
    && ln -s /opt/freecad/bin/python /usr/local/bin/python3

# MCP server in its own venv, so its deps never mix with FreeCAD's.
RUN /opt/freecad/bin/python -m venv /opt/mcp \
    && /opt/mcp/bin/pip install --no-cache-dir "freecad-robust-mcp==$ROBUST_MCP_VERSION"

# FreeCAD add-ons, pinned and checksummed: the MCP bridge (same version as the server) and
# Fasteners (parametric ISO/DIN screws, nuts, washers).
RUN cd /tmp \
    && curl -fsSL -o bridge.tgz "https://github.com/spkane/freecad-addon-robust-mcp-server/releases/download/robust-mcp-workbench-v$ROBUST_MCP_VERSION/freecad-mcp-workbench-$ROBUST_MCP_VERSION.tar.gz" \
    && curl -fsSL -o fasteners.tgz "https://github.com/shaise/FreeCAD_FastenersWB/archive/refs/tags/$FASTENERS_VERSION.tar.gz" \
    && echo "$ROBUST_MCP_SHA256  bridge.tgz" | sha256sum -c - \
    && echo "$FASTENERS_SHA256  fasteners.tgz" | sha256sum -c - \
    && mkdir /opt/freecad/Mod/RobustMCPBridge /opt/freecad/Mod/Fasteners \
    && tar -xzf bridge.tgz --strip-components=1 -C /opt/freecad/Mod/RobustMCPBridge \
    && tar -xzf fasteners.tgz --strip-components=1 -C /opt/freecad/Mod/Fasteners \
    && rm bridge.tgz fasteners.tgz

RUN useradd -m -u 1000 -s /bin/bash agent && mkdir /work && chown agent /work
USER agent
ENV PATH=/home/agent/.local/bin:/home/agent/.opencode/bin:$PATH \
    DISABLE_AUTOUPDATER=1 \
    MPLBACKEND=Agg
RUN curl -fsSL https://claude.ai/install.sh | bash \
    && curl -fsSL https://opencode.ai/v2/install | bash

# The bridge normally asks in FreeCAD before running Python or touching files. Nobody can click
# that dialog on the container's invisible screen, and the container is the sandbox: turn it off.
RUN /opt/freecad/bin/freecadcmd -c "import FreeCAD as A; p = A.ParamGet('User parameter:BaseApp/Preferences/Mod/RobustMCPBridge'); p.SetBool('ReviewPython', False); p.SetBool('ReviewFiles', False); A.saveParameter()"

COPY agent /opt/cad-agent
# Built-in instructions and skills, read by both agents (opencode also reads ~/.claude/*).
# Drop the installer's ~/.claude.json so each container gets its own IDs; the container is the
# sandbox, so skip the bypass-permissions warning.
RUN rm -f ~/.claude.json && mkdir -p ~/.claude ~/.config/opencode \
    && echo '{"skipDangerousModePermissionPrompt": true}' > ~/.claude/settings.json \
    && ln -s /opt/cad-agent/skills ~/.claude/skills \
    && ln -s /opt/cad-agent/AGENTS.md ~/.claude/CLAUDE.md \
    && ln -s /opt/cad-agent/AGENTS.md ~/.config/opencode/AGENTS.md \
    && ln -s /opt/cad-agent/opencode.json ~/.config/opencode/opencode.json

WORKDIR /work
ENTRYPOINT ["/opt/cad-agent/entrypoint.sh"]
