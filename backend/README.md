# PID — Backend (FastAPI)

API REST que alimenta a **Plataforma Interativa de Descarbonização**. Expõe dados
geoespaciais de infraestrutura energética, indústrias eletrointensivas,
biocombustíveis, hidrogênio verde e emissões de CO₂ a partir de fontes públicas
(ANEEL, ANP, IBGE, SEEG e ArcGIS REST).

## Stack

| Componente   | Tecnologia              |
| ------------ | ----------------------- |
| Framework    | FastAPI + Uvicorn       |
| Dados        | Pandas + GeoPandas      |
| HTTP cliente | httpx                   |
| Runtime      | Python 3.12             |

## Estrutura

```
backend/
├── api/
│   ├── main.py              # bootstrap FastAPI + CORS + lifespan
│   ├── routers/             # endpoints por domínio
│   │   ├── infraestrutura.py
│   │   ├── kpis.py
│   │   ├── biocombustiveis.py
│   │   ├── industria.py
│   │   ├── pid.py
│   │   ├── hidrogenio.py
│   │   └── emissoes.py
│   ├── services/
│   │   ├── data_loader.py   # cache em memória dos CSV/GeoJSON
│   │   └── arcgis_client.py # cliente genérico ArcGIS REST + cache TTL
│   ├── models/              # schemas Pydantic
│   ├── requirements.txt
│   ├── requirements-test.txt
│   └── .env.example
├── data/
│   ├── processed/           # CSV/GeoJSON consumidos pela API
│   └── raw/                 # datasets brutos (biocombustíveis, indústrias)
├── tests/                   # pytest + FastAPI TestClient
└── Dockerfile
```

## Setup local

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r api/requirements.txt
cp api/.env.example api/.env
uvicorn api.main:app --reload --port 8000
```

Docs interativas: <http://localhost:8000/docs>.

## Variáveis de ambiente (`api/.env`)

| Var            | Default                    | Descrição                                          |
| -------------- | -------------------------- | -------------------------------------------------- |
| `DATA_DIR`     | `../data/processed`        | Caminho para CSV/GeoJSON processados               |
| `CORS_ORIGINS` | `http://localhost:3000`    | Lista CSV de origens permitidas pelo CORS          |
| `LOG_LEVEL`    | `info`                     | Nível de log (`debug`, `info`, `warning`, `error`) |

## Endpoints principais

| Método | Path                                  | Descrição                                          |
| ------ | ------------------------------------- | -------------------------------------------------- |
| GET    | `/`                                   | Health check                                       |
| GET    | `/infraestrutura/usinas`              | Usinas de geração (ANEEL SIGA)                     |
| GET    | `/infraestrutura/linhas-transmissao`  | Linhas de transmissão (ONS)                        |
| GET    | `/infraestrutura/estados`             | GeoJSON dos estados com scores P7/P8               |
| GET    | `/infraestrutura/biomassa`            | Plantas de biomassa (ArcGIS)                       |
| GET    | `/infraestrutura/gas`                 | Gasodutos de transporte e escoamento (ArcGIS)      |
| GET    | `/biocombustiveis/{etanol,biodiesel,biometano}` | Usinas/plantas por modalidade            |
| GET    | `/industria/pontos`                   | Indústrias eletrointensivas (eMais)                |
| GET    | `/pid/score`                          | Score PID (P7/P8) para um ponto                    |
| GET    | `/pid/ranking`                        | Ranking PID por estado                             |
| GET    | `/hidrogenio/{projetos,hubs,kpis}`    | Projetos e hubs de H₂ (ArcGIS)                     |
| GET    | `/emissoes/co2-municipios`            | CO₂e por município (SEEG 11.0 via ArcGIS)          |

## Testes

```bash
pip install -r api/requirements-test.txt
pytest tests/ -v
```

## Docker

A partir da raiz do monorepo:

```bash
docker compose up --build -d
```

A API fica disponível em `http://localhost:8000`.

## Fontes de dados

| Fonte             | Conteúdo                                  | Formato                  |
| ----------------- | ----------------------------------------- | ------------------------ |
| ANEEL SIGA        | Usinas em operação + Eixo Disponível      | CSV local (`data/`)      |
| ONS Open Data     | Linhas de transmissão                     | CSV local (`data/`)      |
| ANP               | Etanol, biodiesel e biometano             | CSV local (`data/raw/`)  |
| eMais             | Indústrias eletrointensivas               | CSV local (`data/raw/`)  |
| ArcGIS REST (PID) | Hidrogênio, biomassa, gasodutos, CO₂e SEEG | API REST (cache em memória) |
