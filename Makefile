.PHONY: up down dev dev-backend dev-frontend test lint

# ── Docker ──────────────────────────────────────────────────
up:
	docker compose up --build -d
	@echo "Backend → http://localhost:8000/docs"
	@echo "Frontend → http://localhost:3000"

down:
	docker compose down

logs:
	docker compose logs -f

# ── Desenvolvimento local ────────────────────────────────────
dev-backend:
	cd backend && uvicorn api.main:app --reload --port 8000

dev-frontend:
	cd meu-projeto-pid && npm start

# Abre dois terminais em paralelo (requer gnu-parallel ou tmux)
dev:
	@echo "Inicie em terminais separados:"
	@echo "  make dev-backend"
	@echo "  make dev-frontend"

# ── Testes ──────────────────────────────────────────────────
install-test:
	cd backend && pip install -r api/requirements-test.txt

test:
	cd backend && python -m pytest tests/ -v

test-cov:
	cd backend && python -m pytest tests/ -v --cov=api --cov-report=term-missing

# ── Qualidade ────────────────────────────────────────────────
lint:
	cd meu-projeto-pid && npm run build 2>&1 | grep -E "Warning|Error" || true
