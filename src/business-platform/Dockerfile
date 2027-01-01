# Implements: architecture/reference/components/business-platform.md §Runtime Requirements (for Dockerfile + startup)
# Constitutional basis: C-059 (Implementation Traceability), C-071 (Quality Gates), C-080 (Docker Test Isolation)
FROM mcr.microsoft.com/dotnet/sdk:9.0@sha256:01fabc4758d1d74e39eda700c8463dae6241a61481f973683692ddcb59a5eeb7 AS build
WORKDIR /src
COPY src/business-platform/business-platform.csproj .
COPY src/business-platform/Clients/Generated/EmploymentWbe/src/Waooaw.Generated.WbeEmployment/Waooaw.Generated.WbeEmployment.csproj Clients/Generated/EmploymentWbe/src/Waooaw.Generated.WbeEmployment/
COPY src/business-platform/Clients/Generated/EmploymentDomainAdapter/src/Waooaw.Generated.DomainEmployment/Waooaw.Generated.DomainEmployment.csproj Clients/Generated/EmploymentDomainAdapter/src/Waooaw.Generated.DomainEmployment/
RUN dotnet restore --runtime linux-musl-x64 -p:DeclaredDataRoot=/declared/
COPY src/digital-marketing-agent/integration/business-platform/ /digital-marketing-agent/integration/business-platform/
COPY src/ /declared-src/
RUN cd /declared-src \
    && mkdir /declared \
    && find . -name node_modules -prune -o \( -name planner-declaration.v1.json -o -name induction-requirements.v1.json -o -name expert-identity.v1.json \) -print0 \
    | xargs -0 cp --parents -t /declared \
    && rm -rf /declared-src
COPY src/digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json /digital-marketing-agent/tests/fixtures/agent-admission/digital-marketing-local-service-v1.0.0.json
COPY src/business-platform/ .
COPY src/shared/InferenceWorkloadValidator.cs /shared/InferenceWorkloadValidator.cs
RUN dotnet publish --configuration Release --runtime linux-musl-x64 \
    --self-contained false --no-restore -p:DeclaredDataRoot=/declared/ --output /app/publish

FROM mcr.microsoft.com/dotnet/aspnet:9.0.23@sha256:22db800f670f4c21327f463df2a0bc8f0947b44f58c13e582ab4ed7e34310f3e
ARG SECURITY_REFRESH=local
RUN test -n "$SECURITY_REFRESH" \
    && apt-get update \
    && apt-get upgrade --yes \
    && apt-get install --yes --no-install-recommends curl postgresql-client \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system waooaw \
    && useradd --system --gid waooaw waooaw \
    && install -d -o waooaw -g waooaw -m 0700 /var/lib/waooaw/dataprotection-keys
WORKDIR /app
COPY --from=build --chown=waooaw:waooaw /app/publish .
COPY --chown=waooaw:waooaw infrastructure/postgres/init/ /app/postgres-init/
COPY --chown=waooaw:waooaw src/business-platform/docker-entrypoint.sh /app/docker-entrypoint.sh
RUN chmod 0555 /app/docker-entrypoint.sh
USER waooaw
EXPOSE 5001
ENTRYPOINT ["/app/docker-entrypoint.sh"]