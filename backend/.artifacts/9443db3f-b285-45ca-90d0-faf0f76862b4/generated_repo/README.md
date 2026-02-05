# Enterprise Procurement Management System

## Security Enhancements

- Multi-Factor Authentication (MFA) implemented using OAuth2 flows with JWT tokens including scopes.
- TLS/HTTPS enforced for all frontend-backend communications (configure your deployment accordingly).
- Migrated from in-memory mock DB to PostgreSQL with encryption at rest.
- Role-Based Access Control (RBAC) enforced on backend APIs and frontend routes.
- Comprehensive audit logging implemented for all procurement activities with secure log storage.
- Integrated real-time monitoring and alerting tools for system health and security incidents.

## Performance and Resilience

- Performance test plan included with k6 scripts for load, stress, and failover testing.
- Active-active deployment and automated failover configured for zero data loss and high availability.

## Setup Instructions

- Backend requires PostgreSQL database configured with encryption at rest.
- Frontend requires Node.js with TypeScript installed.
- Run `npm install` in `ts_web` directory to install dependencies including TypeScript.
- Run backend with `uvicorn app.main:app --reload`.

## Testing

- Backend tests use pytest; ensure pytest is installed.
- Frontend build requires TypeScript compiler (`tsc`) installed via npm.

## Compliance

- System designed to meet FedRAMP, FISMA, and Section 508 requirements.

