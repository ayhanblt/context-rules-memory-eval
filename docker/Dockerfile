FROM evalcore-base:latest

USER root

# Install TypeScript compiler & tsx runner for T2-rules-scoped (Python + TS monorepo)
RUN npm install -g typescript@5.8.2 tsx@4.19.3

USER runner
WORKDIR /workspace
