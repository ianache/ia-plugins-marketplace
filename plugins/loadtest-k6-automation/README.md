# loadtest-k6-automation

Pruebas de carga y rendimiento con Grafana k6. Convierte los TC de carga aprobados de un microservicio en una suite bajo `codebase/<microservicio>/test/load/`.

- **Versión:** 0.1.0
- **Skills:** `loadtest-automation` (0.4.0). Criterio BASELINE o APROBADO con fuente; los umbrales no se inventan.
- **Límites:** los microservicios que solo consumen eventos (Kafka) no tienen cobertura de carga con k6 y se declaran como `GAP`.
