.PHONY: help install dev dev-backend dev-frontend db-update db-create db-clean clean

help:
	@echo "Brain Viewer Makefile"
	@echo ""
	@echo "Usage:"
	@echo "  make install       Install backend and frontend dependencies"
	@echo "  make dev           Run both backend and frontend servers concurrently"
	@echo "  make dev-backend   Run only the backend FastAPI server"
	@echo "  make dev-frontend  Run only the frontend Svelte server"
	@echo "  make db-update     Force ingest documents into the database"
	@echo "  make db-create     Alias for db-update"
	@echo "  make db-clean      Delete the database file"
	@echo "  make clean         Remove all generated files (DB, node_modules, etc.)"

install:
	@echo "Installing backend dependencies using uv..."
	uv sync
	@echo "Installing frontend dependencies using npm..."
	cd frontend && npm install

dev:
	@echo "Starting both backend and frontend servers..."
	# Run backend and frontend concurrently; kill both on Ctrl+C
	@trap 'kill 0' SIGINT; \
	uv run uvicorn brain_viewer.main:app --port 8000 & \
	cd frontend && npm run dev -- --port 5173 & \
	wait

dev-backend:
	uv run uvicorn brain_viewer.main:app --port 8000

dev-frontend:
	cd frontend && npm run dev -- --port 5173

db-update:
	@echo "Re-ingesting documents..."
	uv run python -m brain_viewer.ingest

db-create: db-update

db-clean:
	@echo "Deleting database..."
	rm -f brain.db

clean: db-clean
	@echo "Cleaning node_modules, dist, and virtual environment..."
	rm -rf frontend/node_modules
	rm -rf frontend/dist
	rm -rf .venv
