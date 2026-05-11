# PID — Plataforma Interativa de Descarbonização

MVP do Hackathon E+ Transição Energética 2026.

Sistema web que consolida dados públicos de infraestrutura energética,
indústrias eletrointensivas, biocombustíveis, hidrogênio verde e emissões de
CO₂ no Brasil, com camadas geoespaciais interativas e scores de potencial
para descarbonização industrial (P7) e equidade energética (P8).

## Arquitetura

```
hackathon-mvp/
├── backend/            # API FastAPI (Python 3.12)
├── meu-projeto-pid/    # SPA React + MapLibre GL
├── docker-compose.yml  # backend (8000) + frontend (3000) atrás de Nginx
└── Makefile            # atalhos de dev e CI
```

| Camada    | Stack                              | Porta |
| --------- | ---------------------------------- | ----- |
| Frontend  | React 19 + MapLibre GL + Zustand   | 3000  |
| Backend   | FastAPI + Pandas + GeoPandas       | 8000  |

## Subir tudo via Docker

```bash
make up
# backend  → http://localhost:8000/docs
# frontend → http://localhost:3000
```

Para derrubar: `make down`.

## Desenvolvimento local

Em terminais separados:

```bash
make dev-backend    # uvicorn em :8000
make dev-frontend   # react-scripts em :3000
```

Detalhes em [`backend/README.md`](backend/README.md) e
[`meu-projeto-pid/README.md`](meu-projeto-pid/README.md).

## Testes

```bash
make install-test
make test
```

## Fontes de dados

ANEEL SIGA, ONS Open Data, ANP (etanol/biodiesel/biometano), eMais
(indústrias eletrointensivas), SEEG 11.0 (CO₂e por município) e ArcGIS REST
da PID original (hidrogênio, biomassa, gasodutos).
