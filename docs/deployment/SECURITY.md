# Production security configuration

Use the [production installation runbook](../operations/runbooks/production-installation-configuration.md) and its [environment template](../../deploy/production/production.env.example). Set unique credentials for Grafana, Keycloak, and its database, ClickHouse, and the Studio service client. Replace template values before activation and restrict access to the production environment file and backups.

## Network access

- Traefik routes the installation's public frontend, API, and authentication hosts. Use the approved browser origins and Keycloak redirect URIs for that installation.
- Prometheus, Grafana, Loki, the model services, Redis, and the internal databases use the production network. The production gateway has a loopback health-check binding. Any recording database binding for archive workers must follow the private path in the [recording retention runbook](../operations/runbooks/recording-retention-deployment.md).
- Use the installation's authorised operator access for dashboards. The production Compose definition keeps the Traefik dashboard off a direct host binding. [Production Compose](../../deploy/production/docker-compose.production.yml)

## Validate the deployment

Run the standard preflight from the production checkout before applying a reviewed release:

```bash
./scripts/deploy-production.sh --check
```

Check the published frontend, API, and authentication routes from the intended client network. Confirm monitoring and database interfaces are reachable only through their approved operator or internal paths. Run the production health check after the rollout. [Production recovery](../operations/production-recovery.md) · [Keycloak operations](../operations/runbooks/keycloak-operations.md)

If credentials have been exposed or were left at defaults, rotate them through the installation's credential and deployment workflow. For an existing Grafana installation, change the account credential in Grafana as well as updating the bootstrap configuration. Verify access with the rotated credential and review access logs for the exposure period.
