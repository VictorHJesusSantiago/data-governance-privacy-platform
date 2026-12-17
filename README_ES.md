<div align="center">

**🌐 Choose Language / Selecione o Idioma / Elija el Idioma**

[![🇺🇸 English](https://img.shields.io/badge/🇺🇸%20English-README.md-005CA5?style=for-the-badge)](README.md)&nbsp;&nbsp;&nbsp;[![🇧🇷 Português](https://img.shields.io/badge/🇧🇷%20Português-README__PT.md-009C3B?style=for-the-badge)](README_PT.md)&nbsp;&nbsp;&nbsp;[![🇪🇸 Español](https://img.shields.io/badge/🇪🇸%20Español-README__ES.md-C60B1E?style=for-the-badge)](README_ES.md)

</div>

---

<div align="center">

[![🇪🇸 Español-Actual](https://img.shields.io/badge/Espa%C3%B1ol-Actual-C60B1E?style=for-the-badge)](README_ES.md)&nbsp;&nbsp;&nbsp;[![🇺🇸 English](https://img.shields.io/badge/English-README.md-005CA5?style=for-the-badge)](README.md)&nbsp;&nbsp;&nbsp;[![🇧🇷 Português](https://img.shields.io/badge/Portugu%C3%AAs-README__PT.md-009C3B?style=for-the-badge)](README_PT.md)

```text
████████████████████████████████████████
██ DATA GOVERNANCE & PRIVACY PLATFORM ██
████████████████████████████████████████
```

**Data Governance & Privacy Platform**

Flujos locales para inventario, calidad y operaciones de privacidad con datos sintéticos.

---

<br/>

> **Un espacio local de operaciones para una gestión responsable de los datos.**
> Catalogue activos, revise la calidad y conserve evidencias para decisiones humanas.

<br/>

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](#technology-stack) [![SQLite](https://img.shields.io/badge/SQLite-local-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](#data-model) [![Dependencies](https://img.shields.io/badge/runtime_dependencies-0-2E7D32?style=for-the-badge)](#technology-stack) [![Pruebas](https://img.shields.io/badge/tests-146-6A1B9A?style=for-the-badge)](#automated-tests) [![Connector mode](https://img.shields.io/badge/connectors-simulated-BF360C?style=for-the-badge)](#system-modules) [![API](https://img.shields.io/badge/API-loopback_only-1565C0?style=for-the-badge)](#security)

![Primary package](https://img.shields.io/badge/packages-2-005CA5?style=flat-square) ![Audit files](https://img.shields.io/badge/audit_files-43-6A1B9A?style=flat-square) ![Files meeting 101 lines](https://img.shields.io/badge/files_%E2%89%A5101_lines-37-BF360C?style=flat-square) ![Scale target](https://img.shields.io/badge/scale_target-1001_not_met-C62828?style=flat-square) ![Connectors](https://img.shields.io/badge/simulated_connectors-2-2E7D32?style=flat-square)

</div>

---

## 📑 Tabla de Contenidos

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

| Columna izquierda | Columna derecha |
|---|---|
| **🏗️ Sistema** | **💼 Negocio** |
|---|---|
| [Visión General](#visión-general) · [Arquitectura del Sistema](#arquitectura-del-sistema) · [Stack Tecnológico](#stack-tecnológico) · [Estructura del Proyecto](#estructura-del-proyecto) | [Reglas de Negocio](#reglas-de-negocio) · [Requisitos Funcionales](#requisitos-funcionales) · [Requisitos No Funcionales](#requisitos-no-funcionales) |
| **📦 Módulos**<br/>[Módulos del Sistema](#módulos-del-sistema) · [Modelo de Datos](#modelo-de-datos) · [Flujos del Sistema](#flujos-del-sistema) | **📐 Diseño**<br/>[Patrones de Diseño Aplicados](#patrones-de-diseño-aplicados) · [Pruebas Automatizadas](#pruebas-automatizadas) · [Métricas & Monitoreo](#métricas-monitoreo) |
|  | **🔐 Seguridad & Operaciones**<br/>[Seguridad](#seguridad) · [Instalación & Ejecución](#instalación-ejecución) · [Limitaciones Conocidas](#limitaciones-conocidas) |

---

</details>

## 🌟 Visión General

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

Este proyecto es un espacio operativo local para catalogar activos de datos sintéticos, revisar su calidad y gestionar solicitudes de privacidad. La interfaz web utiliza una API HTTP en Python, mientras SQLite conserva metadatos aislados por organización y evidencias de auditoría.
Los conectores simulados se identifican claramente en la API y en la interfaz. Los ejemplos incluidos son deterministas y sintéticos; no se contacta ningún sistema de origen, servicio de red ni persona real. El producto respalda decisiones del equipo y no determina el cumplimiento legal automáticamente.
La distribución contiene dos paquetes Python: `dgpp` es la aplicación integrada principal y `govprivacy` es una segunda implementación local con su propia API e interfaz. Esta documentación y los comandos predeterminados se centran en `dgpp`; las pruebas cubren ambos paquetes.

### 🎯 Objetivos del Sistema

| Objetivo | Descripción |
|---|---|
| 🧭 Inventario | Mantener metadatos de fuentes, conjuntos, campos, responsables, glosario, linaje y contratos versionados. |
| 🧪 Calidad | Ejecutar reglas acotadas sobre filas sintéticas y guardar resultados agregados. |
| 🔏 Privacidad | Registrar solicitudes con referencias sintéticas, aprobaciones, consentimientos, evaluaciones y excepciones. |
| 🧰 Controles | Evaluar acceso por rol y clasificación, configurar retención y previsualizar el enmascaramiento. |
| 🧾 Evidencia | Conservar eventos de auditoría de solo anexado, resúmenes de evidencia y exportaciones por organización. |
| 🧱 Aislamiento | Vincular usuarios, registros y eventos de auditoría al límite de una organización. |
| 🖥️ Uso local | Ofrecer flujos en el navegador en loopback sin instalar dependencias de ejecución. |
| 🧑‍⚖️ Revisión humana | Mantener decisiones explícitas y vinculadas a una persona revisora autorizada. |

---

</details>

## 🏗️ Arquitectura del Sistema

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Diagrama de Módulos

```mermaid
flowchart TB
  subgraph UI["Interfaz del navegador"]
    Browser["Flujo HTML\ncliente JavaScript"]
  end
  subgraph HTTP["Límite HTTP"]
    API["dgpp.api\nrutas fijas y límites JSON"]
    Auth["dgpp.security\nsesiones bearer locales"]
  end
  subgraph Domain["Capa de servicio"]
    Service["GovernanceService\nvalidación y capacidades"]
    Connectors["SyntheticConnector\nfixtures locales deterministas"]
  end
  subgraph Persistencia["Persistencia local"]
    SQLite[("dgpp.storage\nregistros SQLite y cadena de auditoría")]
  end
  Browser --> API
  API --> Auth
  API --> Service
  Service --> Connectors
  Service --> SQLite
  style UI fill:#1e3a5f,color:#fff
  style HTTP fill:#1a3a1a,color:#fff
  style Domain fill:#3a1a1a,color:#fff
  style Persistencia fill:#3a2a1a,color:#fff
```

### Capas de la Arquitectura

```mermaid
flowchart LR
  L1["Formularios web"] --> L2["API HTTP y autenticación"] --> L3["Servicio de gobernanza"] --> L4[("Almacenamiento SQLite")]
  style L1 fill:#1565C0,color:#fff
  style L2 fill:#2E7D32,color:#fff
  style L3 fill:#6A1B9A,color:#fff
  style L4 fill:#BF360C,color:#fff
```

Los dos paquetes Python tienen interfaces web y servicios separados. `dgpp` es la interfaz principal documentada; `govprivacy` también permanece en el repositorio y en las pruebas.

---

</details>

## 🛠️ Stack Tecnológico

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

<table>
<thead><tr><th>Capa</th><th>Tecnología</th><th>Versión</th><th>Finalidad</th></tr></thead>
<tbody>
<tr><td rowspan="3">Aplicación</td><td>Python</td><td>3.11+</td><td>Servicio, API HTTP, validación, CLI y pruebas</td></tr>
<tr><td>Standard library</td><td>Integrado</td><td>Servidor HTTP, JSON, hashes, logs y unittest</td></tr>
<tr><td>Setuptools</td><td>&gt;=70 (build requirement)</td><td>Crear el wheel y ofrecer comandos CLI</td></tr>
<tr><td rowspan="2">Persistencia</td><td>SQLite via sqlite3</td><td>Módulo incluido en Python</td><td>Registros por organización y eventos de auditoría append-only</td></tr>
<tr><td>SQLite schema</td><td>user_version inicializado por el código</td><td>Estado local persistente sin servidor de base de datos</td></tr>
<tr><td rowspan="3">Interfaz de usuario</td><td>HTML</td><td>HTML5</td><td>Formularios, navegación, flujo demo y aviso sin JavaScript</td></tr>
<tr><td>CSS</td><td>Hoja de estilos simple</td><td>Diseño adaptable y mensajes de estado visibles</td></tr>
<tr><td>JavaScript</td><td>Nativo del navegador</td><td>Cliente API con fetch, sin paquete ni bundler</td></tr>
<tr><td>Verificación</td><td>unittest y herramienta de auditoría</td><td>92 pruebas; auditoría local del repositorio</td><td>Flujos, límites, escala del código e integridad</td></tr>
</tbody>
</table>

No se instala ninguna dependencia de ejecución desde un índice de paquetes. El backend de build solo hace falta para empaquetar; los módulos de ejecución provienen de la biblioteca estándar de Python.

---

</details>

## 🎨 Patrones de Diseño Aplicados

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

| Patrón | Dónde | Motivo |
|---|---|---|
| Límite por capas del servicio | `src/dgpp/api.py` → `src/dgpp/service.py` → `src/dgpp/storage.py` | El análisis HTTP, las operaciones de dominio y la persistencia se prueban por separado. |
| Repositorio | `src/dgpp/storage.py`, `Storage` | Las transacciones y operaciones CRUD por organización están centralizadas. |
| Mapa de políticas y capacidades | `src/dgpp/security.py`, `ROLE_CAPABILITIES` | Las operaciones comprueban capacidades con nombre. |
| Estrategia | `SyntheticConnector` providers in `src/dgpp/connectors.py` | Los proveedores comparten contrato de conector y marca de simulación visible. |
| Registro de eventos de solo anexado | `Storage.append_audit` and SQLite triggers | Los eventos enlazan hashes anteriores y rechazan actualización/borrado. |
| Punto de entrada de línea de comandos | `src/dgpp/cli.py`, `main` | Los diagnósticos y el servidor loopback usan modos explícitos. |
| Cliente web estático | `src/dgpp/web/app.js` | Un cliente sin dependencias llama rutas JSON y actualiza las vistas. |
| Fixtures de prueba | `tests/test_workflow.py`, `tests/test_workflows.py` | Las bases temporales aisladas mantienen escenarios reproducibles. |

---

</details>

## 📁 Estructura del Proyecto

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

```text
📦 data-governance-privacy-platform/
├── 📄 .gitignore               # exclusiones de estado local y build
├── 📄 PLAN.md                   # etapas de entrega y progreso verificado
├── 📄 pyproject.toml            # empaquetado y comandos de consola
├── 📁 src/
│   ├── 📁 dgpp/                 # paquete local principal de la plataforma
│   │   ├── 📄 __init__.py       # descripción pública del paquete y diagnósticos
│   │   ├── 📄 api.py            # rutas HTTP acotadas e interfaz estática
│   │   ├── 📄 cli.py            # punto de entrada del comando dgpp
│   │   ├── 📄 connectors.py     # dos fuentes simuladas deterministas
│   │   ├── 📄 models.py         # validación de dominio e identificadores
│   │   ├── 📄 security.py       # roles, contraseñas, sesiones y límites
│   │   ├── 📄 service.py        # flujos de inventario y privacidad
│   │   ├── 📄 storage.py        # persistencia SQLite y cadena de auditoría
│   │   └── 📁 web/              # recursos web incluidos en el paquete
│   │       ├── 📄 index.html  # página principal de la aplicación
│   │       ├── 📄 app.js      # cliente API del navegador
│   │       └── 📄 styles.css  # estilos de la aplicación principal
│   └── 📁 govprivacy/           # segunda implementación local
│       ├── 📄 api.py           # límite HTTP alternativo
│       ├── 📄 auth.py          # autenticación alternativa
│       ├── 📄 cli.py           # comando de consola alternativo
│       ├── 📄 config.py        # valores de configuración local
│       ├── 📄 connectors.py    # fixtures sintéticas locales
│       ├── 📄 db.py            # esquema SQLite alternativo
│       ├── 📄 errors.py        # tipos de error de dominio
│       ├── 📄 quality.py       # motor de calidad alternativo
│       ├── 📄 security.py      # recursos de seguridad alternativos
│       ├── 📄 service.py       # flujos de gobernanza alternativos
│       └── 📄 validation.py    # validación de entrada alternativa
├── 📁 web/                      # recursos web de govprivacy
│   ├── 📄 app.js                # cliente web de govprivacy
│   ├── 📄 index.html            # página de govprivacy
│   └── 📄 styles.css             # estilos de govprivacy
├── 📁 tests/                    # HTTP, políticas, seguridad, flujos y auditoría
│   ├── 📄 test_api.py          # límite HTTP de govprivacy
│   ├── 📄 test_http_api.py     # integración HTTP de dgpp
│   ├── 📄 test_policies.py     # flujos de políticas
│   ├── 📄 test_quality_security.py # controles de calidad y privacidad
│   ├── 📄 test_scale_audit.py  # reproducible line-count audit
│   ├── 📄 test_security.py     # aislamiento de roles y organizaciones
│   ├── 📄 test_workflow.py     # flujo principal
│   └── 📄 test_workflows.py    # flujos completos ampliados
├── 📁 tools/                    # herramientas de auditoría y documentación
│   ├── 📄 audit_scale.py        # herramienta de inventario de líneas efectivas
│   └── 📄 render_readmes.py     # guías multilingües sincronizadas
├── 📄 README.md                 # guía principal en inglés
├── 📄 README_PT.md              # guía en portugués brasileño
└── 📄 README_ES.md              # guía en español
```

La estructura muestra ambas implementaciones porque están incluidas en `pyproject.toml`. `dgpp` es la entrada principal documentada; cada paquete mantiene estado y recursos web independientes.

---

</details>

## 📦 Módulos del Sistema

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### API HTTP y navegador

`src/dgpp/api.py` implementa el límite HTTP y sirve el cliente estático de `src/dgpp/web/`. El servidor solo acepta hosts loopback. Las operaciones POST requieren JSON; las rutas protegidas requieren sesión bearer y capacidad del rol.

| Método | Ruta | Comportamiento |
|---|---|---|
| `GET` | `/api/health` | Estado de salud sin detalles de identidad |
| `GET` | `/api/demo-info` | Guía sintética para cuentas demo |
| `POST` | `/api/login` | Crear sesión bearer local al proceso |
| `POST` | `/api/logout` | Revocar la sesión actual |
| `GET` | `/api/me` | Principal y rol actuales |
| `GET` | `/api/dashboard` | Resumen del inventario de la organización |
| `GET` | `/api/collections` | Registros visibles por colección |
| `GET` | `/api/connectors` | Descriptores de conectores simulados |
| `GET` | `/api/reports/export` | Informe minimizado de la organización |
| `GET` | `/api/audit/export` | Eventos y evidencia de la cadena de auditoría |
| `POST` | `/api/sources` | Registrar fuente simulada |
| `POST` | `/api/datasets` | Registrar esquema del conjunto |
| `POST` | `/api/datasets/{id}/classify` | Definir clasificación de campos |
| `POST` | `/api/datasets/{id}/masking-preview` | Previsualizar enmascaramiento aprobado |
| `POST` | `/api/glossary` | Añadir término de negocio |
| `POST` | `/api/contracts` | Crear siguiente versión del contrato |
| `POST` | `/api/lineage` | Registrar relación upstream |
| `POST` | `/api/quality/rules` | Registrar regla acotada |
| `POST` | `/api/quality/run` | Ejecutar reglas sobre filas sintéticas |
| `POST` | `/api/access-policies` | Registrar política por rol y etiqueta |
| `POST` | `/api/access/evaluate` | Evaluar solicitud de acceso |
| `POST` | `/api/retention-policies` | Definir plazo de retención |
| `POST` | `/api/retention/{id}/prune` | Podar registros vencidos admisibles |
| `POST` | `/api/masking-policies` | Registrar estrategia segura de enmascaramiento |
| `POST` | `/api/consents` | Registrar consentimiento sintético |
| `POST` | `/api/consents/{id}/status` | Cambiar estado del consentimiento |
| `POST` | `/api/privacy-requests` | Registrar solicitud de acceso o eliminación |
| `POST` | `/api/privacy-requests/{id}/decide` | Aprobar o rechazar con código de motivo |
| `POST` | `/api/impact-assessments` | Registrar evaluación estructurada |
| `POST` | `/api/exceptions` | Solicitar excepción temporal |
| `POST` | `/api/exceptions/{id}/decide` | Registrar decisión autorizada de excepción |

---

### Dominio y validación

`src/dgpp/models.py` define colecciones, roles, clasificaciones, reglas de calidad, tipos de solicitud, UUID y límites de campos. Rechaza datos de contacto en texto protegido y acepta solo referencias sintéticas de titulares.

| Concepto | Valores admitidos |
|---|---|
| Roles | `admin`, `steward`, `privacy`, `approver`, `viewer` |
| Classifications | `public`, `internal`, `confidential`, `personal` |
| Quality | `not_null`, `unique`, `minimum_length`, `allowed_values` |
| Privacy request | `access`, `deletion`; decisions `approve`, `deny` |

---

### Servicio de gobernanza

`GovernanceService`, en `src/dgpp/service.py`, coordina catálogo, contratos, calidad, acceso, retención, enmascaramiento, consentimiento, impacto, excepciones, aprobaciones y exportaciones. Cada operación comprueba capacidades y organización, persiste el registro y añade evidencia de auditoría.

| Grupo de flujo | Operaciones representativas | Salida persistida |
|---|---|---|
| Inventory | source, dataset, glossary, lineage, contract | tenant-scoped records |
| Quality | create rule, run rule set | aggregate run record |
| Privacy | request, consent, assessment, exception, decision | state and approval evidence |
| Controls | access evaluation, masking preview, retention prune | policy result and audit event |
| Reporting | dashboard, report export, audit export | minimized response and export event |

---

### Autenticación y autorización

`Authenticator`, en `src/dgpp/security.py`, verifica hashes PBKDF2, limita intentos repetidos de acceso, guarda digests de tokens en memoria y asocia roles con capacidades. Las sesiones caducan y el cierre las revoca.

| Rol | Responsabilidad habitual |
|---|---|
| `admin` | configuración local y administración de retención |
| `steward` | mantenimiento de catálogo y políticas |
| `privacy` | revisión de solicitudes y consentimientos |
| `approver` | decisión cuando la capacidad lo permite |
| `viewer` | acceso al espacio en modo lectura |

---

### Persistencia y evidencia

`Storage`, en `src/dgpp/storage.py`, guarda organizaciones, usuarios, registros tipados y eventos de auditoría. La clave de los registros incluye `organization_id`; cada hash de auditoría encadena el hash anterior y el contenido canónico.

| Comportamiento | Implementación |
|---|---|
| Transacciones | SQLite connection context with foreign keys and bounded wait |
| Identidad del registro | `(organization_id, collection, id)` composite key |
| Integridad de auditoría | per-organization sequence and SHA-256 chain |
| Inmutabilidad de auditoría | SQLite triggers reject update and delete |
| Archivos | creates parent directory and restricts local permissions when supported |

---

### Catálogo de conectores sintéticos

`SyntheticConnector`, en `src/dgpp/connectors.py`, ofrece filas deterministas, una lista estable de campos, recuentos de muestra y validación. `synthetic_csv` y `synthetic_events` son ejemplos locales; no leen archivos ni contactan servicios.

| Conector | Filas | Esquema de ejemplo |
|---|---:|---|
| `synthetic_csv` | 5 | `record_key`, `region_code`, `account_tier`, `contact_tag` |
| `synthetic_events` | 4 | `event_key`, `channel`, `consent_state` |

---

### Interfaz del navegador

`src/dgpp/web/index.html`, `app.js` y `styles.css` ofrecen acceso, formularios de inventario, controles de política, revisión de privacidad y exportaciones sin proceso de build. La carpeta `web/` contiene la interfaz independiente de `govprivacy`.

---

### Herramienta de auditoría de escala

`tools/audit_scale.py` inventaría archivos propios Python, JavaScript, CSS, HTML y scripts. Elimina comentarios y docstrings, informa líneas efectivas por archivo y devuelve un código distinto de cero si no se alcanza la meta de escala.

`POST /api/lineage/impact` devuelve rutas de dependencia y grupos de ciclos en una muestra limitada de la organización. Una muestra parcial se señala y requiere revisión humana.

`GET /api/datasets/{id}/lineage-impact` resume el grafo registrado completo hasta 10.000 registros de linaje; los grafos mayores se rechazan sin truncamiento silencioso. Las nuevas relaciones se comprueban contra ciclos en la misma transacción de escritura.

---

</details>

## 💼 Reglas de Negocio

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Inventario y calidad

| # | Regla | Aplicación |
|---|---|---|
| RN-01 | Una fuente debe indicar un conector sintético registrado. | El catálogo valida identificador y marca de simulación antes del alta. |
| RN-02 | Los campos del conjunto deben coincidir con el esquema de la fuente. | El servicio valida nombres, tipos y cantidad antes de persistir. |
| RN-03 | Los cambios de clasificación solo pueden referirse a campos existentes. | La ruta valida el mapa completo de campos solicitado. |
| RN-04 | Las reglas aceptan tipos admitidos y campos del conjunto. | La entrada es acotada; el motor muestra recuentos, nunca valores fallidos. |
| RN-05 | Las versiones de contrato son crecientes y conservan el esquema capturado. | Cada escritura genera un nuevo registro versionado. |

### Privacidad y autorización

| # | Regla | Aplicación |
|---|---|---|
| RN-06 | Los titulares utilizan referencias sintéticas reservadas. | La validación rechaza correos, teléfonos e identificadores naturales. |
| RN-07 | Solo los roles con capacidad de privacidad deciden solicitudes. | La autorización se comprueba antes de confirmar el cambio. |
| RN-08 | Una decisión no se puede reemplazar después de aprobar o rechazar. | El ciclo de vida rechaza una segunda decisión y conserva evidencia previa. |

### Retención y evidencia

| # | Regla | Aplicación |
|---|---|---|
| RN-09 | La poda de retención solo afecta registros vencidos admisibles. | La operación respeta la política y registra su propio evento de auditoría. |
| RN-10 | Las exportaciones se limitan a la organización y son auditables. | La respuesta se minimiza y su generación se registra en la cadena. |

---

</details>

## ✅ Requisitos Funcionales

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

| ID | Requisito | Prioridad | Estado |
|---|---|---|---|
| RF-01 | Autenticar una cuenta local de demostración | 🔴 Alta | ✅ Implementado |
| RF-02 | Mostrar guía de cuentas sin identidades reales | 🟡 Media | ✅ Implementado |
| RF-03 | Crear y listar sistemas de origen simulados | 🔴 Alta | ✅ Implementado |
| RF-04 | Crear esquemas y responsables de conjuntos | 🔴 Alta | ✅ Implementado |
| RF-05 | Clasificar campos de conjuntos | 🔴 Alta | ✅ Implementado |
| RF-06 | Mantener términos del glosario | 🟡 Media | ✅ Implementado |
| RF-07 | Registrar relaciones de linaje | 🟡 Media | ✅ Implementado |
| RF-08 | Crear versiones inmutables de contratos | 🟡 Media | ✅ Implementado |
| RF-09 | Crear y ejecutar reglas de calidad | 🔴 Alta | ✅ Implementado |
| RF-10 | Guardar resultados agregados de calidad | 🔴 Alta | ✅ Implementado |
| RF-11 | Crear políticas de acceso y evaluar solicitudes | 🔴 Alta | ✅ Implementado |
| RF-12 | Previsualizar transformaciones deterministas de enmascaramiento | 🟡 Media | ✅ Implementado |
| RF-13 | Configurar retención y podar datos vencidos | 🟡 Media | ✅ Implementado |
| RF-14 | Registrar consentimiento y cambiar su estado | 🟡 Media | ✅ Implementado |
| RF-15 | Registrar solicitudes de acceso o eliminación | 🔴 Alta | ✅ Implementado |
| RF-16 | Exigir una decisión de persona revisora autorizada | 🔴 Alta | ✅ Implementado |
| RF-17 | Crear evaluaciones de impacto y excepciones | 🟡 Media | ✅ Implementado |
| RF-18 | Crear exportaciones JSON minimizadas y de auditoría | 🟡 Media | ✅ Implementado |
| RF-19 | Verificar la integridad de la cadena de hashes | 🔴 Alta | ✅ Implementado |
| RF-20 | Aislar registros y exportaciones por organización | 🔴 Alta | ✅ Implementado |

La prioridad refleja la importancia operativa de la demostración, no una clasificación legal.

---

</details>

## ⚡ Requisitos No Funcionales

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

| ID | Categoría | Requisito | Objetivo |
|---|---|---|---|
| RNF-01 | ⚡ Rendimiento | Mantener acotados los ejemplos | Máximo 500 filas por conector |
| RNF-02 | 🔐 Seguridad | Vincular el servidor HTTP a loopback | Solo 127.0.0.1 o localhost |
| RNF-03 | 🔐 Seguridad | Limitar el tamaño de solicitudes JSON | Rechazar cuerpos grandes antes de analizar |
| RNF-04 | 🔐 Seguridad | No registrar cuerpos ni valores sin procesar | Registrar método, ruta, estado y tipo de error |
| RNF-05 | 🔐 Seguridad | Derivar contraseñas y tokens | PBKDF2 para contraseñas; digest de token en memoria |
| RNF-06 | 🔐 Seguridad | Aplicar el límite de organización | Cada clave incluye organization_id |
| RNF-07 | 🔐 Seguridad | Conservar historial de auditoría | Triggers append-only y hashes por organización |
| RNF-08 | ♿ Accesibilidad | Usar controles nativos de formulario | Campos etiquetados y accesibles por teclado |
| RNF-09 | 🧩 Compatibilidad | Admitir instalaciones de Python | Python 3.11 o posterior |
| RNF-10 | 🧩 Compatibilidad | Evitar dependencias de ejecución | Solo biblioteca estándar de Python |
| RNF-11 | 💾 Persistencia | Guardar el estado operativo local | SQLite configurable por argumento o variable |
| RNF-12 | 🧪 Reproducibilidad | Mantener ejemplos deterministas | Las muestras incluidas tienen esquemas estables |
| RNF-13 | 🧹 Retención | Limitar plazos de retención | Límites validados y poda explícita |
| RNF-14 | 📦 Empaquetado | Incluir recursos web en el wheel | Configuración package-data de setuptools |
| RNF-15 | ⚖️ Gobernanza | Evitar conclusiones legales automáticas | La revisión y decisión son responsabilidades humanas |

Los objetivos son límites locales y propiedades implementadas, no garantías de nivel de servicio.

---

</details>

## 🗄️ Modelo de Datos

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Diagrama Entidad-Relación

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ USERS : contains
  ORGANIZATIONS ||--o{ RECORDS : scopes
  ORGANIZATIONS ||--o{ AUDIT_EVENTS : records
  USERS ||--o{ AUDIT_EVENTS : acts
  ORGANIZATIONS {
    TEXT id PK "Opaque identifier"
    TEXT name
    TEXT created_at
  }
  USERS {
    TEXT id PK "Opaque identifier"
    TEXT organization_id FK "Owning organization"
    TEXT username
    TEXT password_hash
    TEXT role
    INTEGER active
  }
  RECORDS {
    TEXT organization_id PK
    TEXT collection PK "Record type"
    TEXT id PK "Opaque identifier"
    TEXT payload "Canonical JSON record"
    TEXT created_at
    TEXT updated_at
  }
  AUDIT_EVENTS {
    TEXT organization_id PK
    INTEGER sequence PK "Tenant audit order"
    TEXT actor_id
    TEXT action
    TEXT metadata
    TEXT previous_hash
    TEXT event_hash "Digest of this event"
  }
```

### Esquema de almacenamiento y formato del registro

Las colecciones operativas usan un nombre tipado en `collection` y un payload JSON en la tabla genérica `records`. El ID de organización forma parte de la clave; las filas de auditoría tienen una secuencia propia por organización.

| Tabla | Clave | Finalidad |
|---|---|---|
| `organizations` | `id` | Organization boundary and display name |
| `users` | `id`; unique organization/name | Local demo identity, password hash, role and active state |
| `records` | organization, collection, record ID | Catalog, policy, privacy and quality records |
| `audit_events` | organization, sequence | Actor, action, resource, metadata, time and hash chain |

### Colecciones de registros

| Inventario | Calidad y controles | Privacidad y evidencia |
|---|---|---|
| `sources`, `datasets`, `glossary`, `lineage`, `contracts` | `quality_rules`, `quality_runs`, `access_policies`, `retention_policies`, `masking_policies` | `consents`, `privacy_requests`, `impact_assessments`, `exceptions`, `approvals` |

La evolución del esquema usa `user_version` de SQLite. JSON se codifica con orden estable antes del hash. Los metadatos de auditoría se depuran y las exportaciones omiten referencias de titulares.

---

</details>

## 🔄 Flujos del Sistema

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Alta de fuente, esquema y ejecución de calidad

```mermaid
sequenceDiagram
  autonumber
  actor User as 🧑 Steward
  participant UI as 🖥️ Browser
  participant API as 🔌 API
  participant Svc as 🧭 Service
  participant DB as 🗄️ SQLite
  User->>UI: choose simulated connector
  UI->>API: POST source and dataset schema
  API->>Svc: authenticate, validate role and fields
  Svc->>DB: save tenant-scoped records
  User->>UI: classify fields and create rule
  UI->>API: POST quality run
  API->>Svc: evaluate bounded fixture rows
  Svc->>DB: save aggregate result and audit event
  API-->>UI: counts, pass ratio, and run reference
```

La respuesta contiene recuentos agregados, nunca valores individuales que fallaron.

### Solicitud de privacidad, aprobación y evidencia

```mermaid
sequenceDiagram
  autonumber
  actor Requester as 🧑 Requester
  actor Reviewer as 🧑‍⚖️ Privacy reviewer
  participant API as 🔌 API
  participant Svc as 🧭 Service
  participant DB as 🗄️ SQLite
  Requester->>API: submit synthetic subject reference
  API->>Svc: validate request and capability
  Svc->>DB: save minimized request and audit event
  Reviewer->>API: decide with a reason code
  API->>Svc: verify privacy role and pending state
  Svc->>DB: save decision, digest, and approval evidence
  Reviewer->>API: fulfill an approved request (simulated)
  Svc->>DB: record fulfillment and append audit evidence
  API-->>Requester: show status and evidence reference
```

La eliminación se simula y requiere aprobación; no se contacta un sistema de producción.

### Solicitud de acceso y vista previa de enmascaramiento

```mermaid
flowchart TD
  A["Rol autenticado"] --> B{"¿La política admite el rol?"}
  B -- no --> C["Denegar y auditar el resultado"]
  B -- yes --> D{"¿Clasificación dentro del límite?"}
  D -- no --> C
  D -- yes --> E["Devolver resultado permitido minimizado"]
  E --> F["Vista previa opcional del enmascaramiento determinista"]
```

La decisión considera tanto la lista de roles como la clasificación máxima permitida.

### Ciclo de vida de la solicitud de privacidad

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> approved: authorized reason code
  pending --> denied: authorized reason code
  approved --> fulfilled: simulated action and evidence
  denied --> [*]
  fulfilled --> [*]
```

Solo una solicitud pendiente recibe la primera decisión; el registro conserva referencias de evidencia.

### Ciclo de retención y auditoría

```mermaid
flowchart TD
  A["Admin selecciona política de retención"] --> B["Validar plazo y objetivo"]
  B --> C["Identificar registros vencidos admisibles"]
  C --> D["Podar registros operativos permitidos"]
  D --> E["Conservar evidencia de auditoría"]
  E --> F["Añadir evento y verificar la cadena"]
```

La poda se limita a registros admisibles y conserva la evidencia para verificación.

---

</details>

## 🔐 Seguridad

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Controles implementados

| Control | Implementación | Efecto |
|---|---|---|
| Ámbito por organización | Las consultas de almacenamiento requieren organización y clave compuesta. | Evita que lecturas comunes de la API crucen organizaciones. |
| Capacidades por rol | El autenticador comprueba capacidades explícitas antes de llamar al servicio. | Bloquea cambios no autorizados en catálogo, políticas y aprobaciones. |
| Contraseñas | Las claves locales se derivan con sal mediante PBKDF2-HMAC-SHA256. | Evita guardar una contraseña reutilizable en texto plano. |
| Sesiones | Los tokens de corta duración guardan su digest en un mapa de sesiones en memoria. | Cerrar sesión revoca el token; reiniciar el proceso limpia las sesiones. |
| Integridad de auditoría | Triggers SQLite impiden cambiar o borrar eventos; hashes encadenan eventos por organización. | Permite detectar manipulación, pero no equivale a almacenamiento remoto inmutable. |
| Minimización | Las referencias de titulares usan un formato sintético y el texto libre rechaza datos de contacto. | Reduce la recopilación de valores identificables en esta demostración. |
| Registros | Los logs usan etiquetas fijas de ruta y omiten cuerpo, consulta, titular y notas. | Los errores operativos siguen siendo útiles sin registrar contenido sensible. |
| Exportaciones | Las exportaciones se limitan por organización y crean un evento de auditoría. | Aportan evidencia revisable de la generación del informe. |

### Limitaciones de seguridad conocidas

> [!WARNING]
> Esta es una demostración local. No exponga el servidor integrado a una red no confiable ni use datos personales reales.

| Limitación | Riesgo | Mitigación |
|---|---|---|
| Contraseñas demo locales | No es adecuado para autenticación de producción | Integrar un proveedor externo de identidad |
| Sesiones solo en memoria | Las sesiones terminan al reiniciar y no escalan entre procesos | Usar almacenamiento compartido protegido |
| Sin terminación TLS | La protección del tráfico depende del límite loopback | Desplegar detrás de un proxy HTTPS revisado |
| SQLite en reposo | La aplicación no cifra el archivo de base de datos | Usar almacenamiento y copias cifrados gestionados |
| Conectores solo sintéticos | Sin sincronización con fuentes reales | Añadir adaptadores revisados y gestión de secretos |
| Se requiere revisión humana | Sin interpretación o certificación legal automática | Exigir revisión cualificada de obligaciones aplicables |

---

</details>

## 🚀 Instalación & Ejecución

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Requisitos previos

- Python 3.11 o posterior.
- Navegador moderno con JavaScript habilitado para la interfaz interactiva.
- Sin servidor de base de datos ni instalación de dependencias de ejecución.

### Build

```powershell
# Desde la raíz del proyecto; setuptools solo se necesita para el empaquetado.
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
```

### Ejecución

```powershell
$env:PYTHONPATH = 'src'
# Inicie la aplicación principal en loopback con un archivo SQLite local.
python -m dgpp.cli --host 127.0.0.1 --port 8765
# Abra http://127.0.0.1:8765 en un navegador.
# Muestre la descripción legible por máquina de la implementación.
python -m dgpp.cli --describe
# Inicialice una base temporal y revise esquema, fixtures y cadena de auditoría.
python -m dgpp.cli --check
# Defina otra ruta de base de datos sin cambiar archivos de código.
$env:DGPP_DATABASE = '.state/demo.sqlite3'
python -m dgpp.cli
```

Las cuentas demo aparecen en `/api/demo-info`; son cuentas locales sintéticas. El servidor HTTP rechaza hosts que no sean loopback.

| Objetivo | Comando |
|---|---|
| Serve primary application | `python -m dgpp.cli` or installed `dgpp` |
| Runtime check | `python -m dgpp.cli --check` |
| Describe capabilities | `python -m dgpp.cli --describe` |
| Alternate package | `python -m govprivacy.cli` or installed `govprivacy-platform` |
| Run tests | `$env:PYTHONPATH='src'; python -m unittest discover -s tests -v` |
| Audit file scale | `python tools/audit_scale.py` |

| Ajuste de build | Valor |
|---|---|
| Backend de build | `setuptools.build_meta` |
| Raíz del código del paquete | `src/` |
| Dependencias de ejecución | none |
| Requisito de Python | `>=3.11` |
| Entrada principal | `dgpp = dgpp.cli:main` |
| Recursos de interfaz | bundled in `dgpp/web/`; alternate data files under `share/` |

---

</details>

## 🧪 Pruebas Automatizadas

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Arquitectura de pruebas

```mermaid
flowchart LR
  Models["Pruebas de dominio y validación"] --> Service["Pruebas de flujos del servicio"]
  API["Pruebas del límite HTTP"] --> Service
  Security["Pruebas de organización y roles"] --> Store[("SQLite temporal")]
  Audit["Pruebas de auditoría de escala"] --> Files["Árboles de código temporales"]
```

La suite usa `unittest`, bases temporales, instancias aisladas del servicio y un servidor HTTP loopback para probar límites de extremo a extremo.

| Archivo de prueba | Alcance |
|---|---|
| `tests/test_api.py` | Límite HTTP, headers, role limits, cross-origin requests, and log minimization |
| `tests/test_http_api.py` | Real loopback requests, static files, authentication, route limits, and workflow |
| `tests/test_policies.py` | Access, consent, exceptions, impact, masking, retention, and export policies |
| `tests/test_quality_security.py` | Input bounds, rule behavior, sanitization, hashes, and connector registry |
| `tests/test_security.py` | Sessions, password storage, tenant isolation, and role authorization |
| `tests/test_workflow.py` | Primary catalog, quality, approval, and evidence workflow |
| `tests/test_workflows.py` | Versióned contracts, privacy lifecycle, exports, lineage, and retention |
| `tests/test_scale_audit.py` | Effective-line counting, comment handling, paths, and unmet threshold status |

### Ejecución de pruebas

```powershell
# Ejecute todas las pruebas con los paquetes locales en la ruta de importación.
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
# Revise la sintaxis Python sin iniciar el servidor.
python -m compileall -q src tools tests
# Revise la sintaxis JavaScript si Node.js está disponible.
node --check src/dgpp/web/app.js
node --check web/app.js
```

### Lista de aceptación manual

| Paso | Resultado esperado |
|---|---|
| 1. Abra la URL raíz | Aparecen el formulario de acceso y el aviso de simulación. |
| 2. Acceda con un rol de demostración | El panel respeta el rol y la organización. |
| 3. Registre una fuente y un conjunto | Se muestran los campos del esquema y el conector sintético. |
| 4. Clasifique campos y ejecute calidad | Se muestran recuentos agregados de aprobaciones y fallos. |
| 5. Registre una solicitud con titular sintético | La solicitud queda pendiente y sin identificador natural. |
| 6. Acceda como revisor de privacidad | El revisor autorizado puede decidir con un código de motivo. |
| 7. Revise evidencia y exporte | La referencia de decisión y el evento de auditoría son visibles. |
| 8. Compruebe otra organización | Los registros de la primera organización permanecen ocultos. |

---

</details>

## 📊 Métricas & Monitoreo

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

### Métricas del código

| Métrica | Valor verificado | Método |
|---|---:|---|
| Archivos propios de código, prueba o script admisibles | 43 | `python tools/audit_scale.py` |
| Archivos con al menos 101 líneas efectivas | 37 | Comentarios y docstrings excluidos |
| Archivos con menos de 101 líneas efectivas | 6 | Enumerados individualmente por la herramienta |
| Archivos admisibles requeridos | 1,001 | User-requested scale threshold |
| Requisito de escala | Not met | La auditoría devuelve un código distinto de cero |
| Pruebas automatizadas | 146 | `unittest discover -s tests -v` |
| Conectores simulados | 2 | Validado en el catálogo de conectores |
| Dependencias de ejecución | 0 | `pyproject.toml` |

### Señales en ejecución

| Señal | Origen | Interpretación segura |
|---|---|---|
| Respuesta de salud | `GET /api/health` | El proceso HTTP está atendiendo. |
| Diagnóstico en ejecución | `python -m dgpp.cli --check` | Pasan las comprobaciones temporales de esquema, cadena y fixtures. |
| Cadena de auditoría | `Storage.verify_audit` | Detecta una secuencia, vínculo o digest incorrectos. |
| Ejecución de calidad | `quality_runs` collection | Resultados agregados de reglas para un conjunto. |
| Evaluación de acceso | `/api/access/evaluate` | Resultado de política de rol y clasificación. |
| Auditoría de exportación | audit event record | Se solicitó una exportación de informe o auditoría. |

### Comandos de diagnóstico

```powershell
python -m dgpp.cli --check
python -m dgpp.cli --describe
python tools/audit_scale.py
python tools/audit_scale.py --json
python tools/audit_scale.py --strict
python -m unittest discover -s tests -v
python -m compileall -q src tools tests
node --check src/dgpp/web/app.js
node --check web/app.js
```

### Códigos de retorno y estado

| Contexto | Código / estado | Significado |
|---|---|---|
| Cierre normal del CLI | `0` | El servidor se detuvo correctamente. |
| Argumentos o host de enlace no válidos | `2` | Configuración rechazada. |
| Verificación del CLI | `0` / `1` | Correcto / falló la verificación. |
| Auditoría de escala | `0` / `2` | Requisito cumplido / umbral no alcanzado. |
| Éxito de la API | `2xx` | Ruta completada. |
| Entrada no válida en la API | `400` | La solicitud no pasó la validación. |
| API no autenticada / prohibida | `401` / `403` | Falta la sesión o el rol no tiene acceso. |
| API ausente / conflicto | `404` / `409` | Recurso oculto/ausente o transición de estado no válida. |

---

</details>

## ⚠️ Limitaciones Conocidas

<details>
<summary>▶️ <strong>Haga clic para expandir / contraer esta sección</strong></summary>

> [!IMPORTANT]
> El proyecto apoya operaciones humanas. No certifica cumplimiento ni sustituye una revisión jurídica y de seguridad cualificada.

| Categoría | Problema | Estado |
|---|---|---|
| ⚠️ Identidad local | Las cuentas de demostración y sesiones en memoria no sustituyen un proveedor empresarial. | 🟠 Abierto |
| ⚠️ Transporte | El servidor integrado no termina TLS y solo escucha en loopback. | 🟠 Abierto |
| 💾 Base de datos | La aplicación no cifra SQLite en reposo. | 🟠 Abierto |
| 🗄️ Copias | No se incluye un servicio administrado de copia o recuperación. | 🟠 Abierto |
| 🔌 Conectores | Las dos fuentes incluidas son ejemplos, no conectores de producción. | ➕ Intencional |
| 🧾 Revisión legal | El producto no determina si una organización cumple la ley. | ➕ Intencional |
| 🧩 Paquetes duplicados | `dgpp` y `govprivacy` se solapan y ofrecen interfaces separadas. | 🟠 Abierto |
| 📈 Meta de escala | No se alcanzó la meta solicitada de 1.001 archivos calificables. | 🟠 Abierto |
| 🌐 Despliegue | No hay proxy inverso, sesiones compartidas entre hosts ni gestor de servicios. | 🟠 Abierto |
| 📡 Telemetría | No se incluye exportador de métricas ni alertas remotas. | ➕ Intencional |

> [!TIP]
> El siguiente paso de mayor valor es consolidar los paquetes solapados tras una interfaz de compatibilidad probada antes de ampliar las integraciones.

---

</details>

---

<div align="center">

---

### 🛡️ Data Governance & Privacy Platform

*La claridad operativa permite cuidar los datos con responsabilidad.*

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square) ![SQLite](https://img.shields.io/badge/SQLite-local-003B57?style=flat-square) ![Pruebas](https://img.shields.io/badge/tests-146-6A1B9A?style=flat-square) ![Scale](https://img.shields.io/badge/scale-37_of_1001-C62828?style=flat-square)

<br/>

```text
"La claridad operativa permite cuidar los datos con responsabilidad.
La buena evidencia ayuda a decidir con cuidado."
```

</div>
